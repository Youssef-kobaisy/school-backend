import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

import main
from auth import require_admin, require_login


class PasswordRouteTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(main.app)
        main.app.dependency_overrides.clear()

    def tearDown(self):
        main.app.dependency_overrides.clear()
        self.client.close()

    def test_password_change_requires_login(self):
        response = self.client.post(
            "/profile/password",
            json={
                "current_password": "current-password",
                "new_password": "a-strong-new-password",
            },
        )

        self.assertEqual(response.status_code, 401)

    @patch(
        "main.login_user",
        return_value={
            "status": "success",
            "user": {
                "email": "staff@example.com",
                "name": "Staff",
                "session_version": "test-version",
            },
        },
    )
    def test_login_cookie_has_no_fixed_expiration(self, login_user):
        response = self.client.post(
            "/login",
            json={"email": "staff@example.com", "password": "test-password"},
        )

        self.assertEqual(response.status_code, 200)
        cookie = response.headers["set-cookie"].lower()
        self.assertIn("httponly", cookie)
        self.assertNotIn("max-age=", cookie)
        self.assertNotIn("expires=", cookie)
        login_user.assert_called_once()

    def test_password_change_requires_a_twelve_character_new_password(self):
        main.app.dependency_overrides[require_login] = lambda: {
            "email": "staff@example.com",
            "role": "specialist",
        }

        response = self.client.post(
            "/profile/password",
            json={"current_password": "current-password", "new_password": "short"},
        )

        self.assertEqual(response.status_code, 422)

    @patch("main.update_account_password", return_value=True)
    def test_password_change_updates_current_user(self, update_password):
        main.app.dependency_overrides[require_login] = lambda: {
            "email": "staff@example.com",
            "role": "specialist",
        }

        response = self.client.post(
            "/profile/password",
            json={
                "current_password": "current-password",
                "new_password": "a-strong-new-password",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["reauthenticate"])
        update_password.assert_called_once_with(
            "staff@example.com",
            "a-strong-new-password",
            current_password="current-password",
        )

    @patch("router.accounts.update_account_password", return_value=True)
    def test_admin_can_reset_another_account_password(self, update_password):
        main.app.dependency_overrides[require_admin] = lambda: {
            "email": "owner@example.com",
            "role": "admin",
        }

        response = self.client.put(
            "/accounts/staff%40example.com/password",
            json={"password": "a-strong-new-password"},
        )

        self.assertEqual(response.status_code, 200)
        update_password.assert_called_once_with(
            "staff@example.com", "a-strong-new-password"
        )

    def test_admin_password_reset_requires_admin(self):
        response = self.client.put(
            "/accounts/staff%40example.com/password",
            json={"password": "a-strong-new-password"},
        )

        self.assertEqual(response.status_code, 401)

    @patch("router.accounts.update_account_password")
    def test_admin_cannot_reset_own_password_from_account_list(self, update_password):
        main.app.dependency_overrides[require_admin] = lambda: {
            "email": "owner@example.com",
            "role": "admin",
        }

        response = self.client.put(
            "/accounts/owner%40example.com/password",
            json={"password": "a-strong-new-password"},
        )

        self.assertEqual(response.status_code, 400)
        update_password.assert_not_called()

    def test_homepage_serves_new_settings_without_external_chart_script(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn('id="settingsPanel"', response.text)
        self.assertNotIn("chart.umd.min.js", response.text)


if __name__ == "__main__":
    unittest.main()
