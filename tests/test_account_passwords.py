import hashlib
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from auth import require_login
from database.accounts import update_account_password
from database.database_login import login_user
from fastapi import HTTPException


class UpdateAccountPasswordTests(unittest.TestCase):
    def setUp(self):
        self.connection = MagicMock()
        self.cursor = self.connection.cursor.return_value
        self.cursor.fetchone.return_value = (7, "stored-hash")
        self.cursor.rowcount = 1

    @patch("database.accounts.hash_password", return_value="new-hash")
    @patch("database.accounts.verify_password", return_value=(True, False))
    @patch("database.accounts.connect_to_database")
    def test_self_change_verifies_current_password(
        self, connect, verify, hash_password
    ):
        connect.return_value = self.connection

        updated = update_account_password(
            "staff@example.com", "a-strong-new-password", "current-password"
        )

        self.assertTrue(updated)
        verify.assert_called_once_with("current-password", "stored-hash")
        hash_password.assert_called_once_with("a-strong-new-password")
        self.cursor.execute.assert_any_call(
            "UPDATE dbo.accounts SET accounts_password=%s WHERE account_id=%s",
            ("new-hash", 7),
        )
        self.connection.commit.assert_called_once()

    @patch("database.accounts.hash_password")
    @patch("database.accounts.verify_password", return_value=(False, False))
    @patch("database.accounts.connect_to_database")
    def test_wrong_current_password_does_not_update(
        self, connect, verify, hash_password
    ):
        connect.return_value = self.connection

        updated = update_account_password(
            "staff@example.com", "a-strong-new-password", "wrong-password"
        )

        self.assertFalse(updated)
        verify.assert_called_once_with("wrong-password", "stored-hash")
        hash_password.assert_not_called()
        self.assertEqual(self.cursor.execute.call_count, 1)
        self.connection.rollback.assert_called_once()
        self.connection.commit.assert_not_called()

    @patch("database.accounts.hash_password", return_value="new-hash")
    @patch("database.accounts.connect_to_database")
    def test_admin_reset_does_not_require_old_password(self, connect, hash_password):
        connect.return_value = self.connection

        updated = update_account_password("staff@example.com", "a-strong-new-password")

        self.assertTrue(updated)
        hash_password.assert_called_once_with("a-strong-new-password")
        self.connection.commit.assert_called_once()

    @patch("database.accounts.hash_password", return_value="new-hash")
    @patch("database.accounts.connect_to_database")
    def test_unknown_update_row_count_still_reports_success(self, connect, hash_password):
        connect.return_value = self.connection
        self.cursor.rowcount = -1

        updated = update_account_password("staff@example.com", "x")

        self.assertTrue(updated)
        hash_password.assert_called_once_with("x")
        self.connection.commit.assert_called_once()
        self.connection.rollback.assert_not_called()

    @patch("database.accounts.hash_password", return_value="new-hash")
    @patch("database.accounts.connect_to_database")
    def test_zero_update_row_count_rolls_back(self, connect, hash_password):
        connect.return_value = self.connection
        self.cursor.rowcount = 0

        updated = update_account_password("staff@example.com", "x")

        self.assertFalse(updated)
        hash_password.assert_called_once_with("x")
        self.connection.rollback.assert_called_once()
        self.connection.commit.assert_not_called()

    @patch("database.accounts.connect_to_database")
    def test_missing_account_returns_false(self, connect):
        connect.return_value = self.connection
        self.cursor.fetchone.return_value = None

        updated = update_account_password("missing@example.com", "a-strong-new-password")

        self.assertFalse(updated)
        self.connection.rollback.assert_called_once()
        self.connection.commit.assert_not_called()


class SessionPasswordVersionTests(unittest.TestCase):
    @patch("database.accounts.account_session_version", return_value="new-version")
    def test_password_change_invalidates_existing_session(self, session_version):
        request = SimpleNamespace(
            session={"user": "staff@example.com", "session_version": "old-version"}
        )

        with self.assertRaises(HTTPException) as raised:
            require_login(request)

        self.assertEqual(raised.exception.status_code, 401)
        self.assertEqual(request.session, {})
        session_version.assert_called_once_with("staff@example.com")

    @patch("database.accounts.account_session_version", return_value="same-version")
    def test_current_password_version_keeps_session_valid(self, session_version):
        request = SimpleNamespace(
            session={"user": "staff@example.com", "session_version": "same-version"}
        )

        user = require_login(request)

        self.assertEqual(user["email"], "staff@example.com")
        self.assertEqual(user["role"], "specialist")
        session_version.assert_called_once_with("staff@example.com")

    @patch("database.database_login.hash_password", return_value="upgraded-hash")
    @patch("database.database_login.verify_password", return_value=(True, True))
    @patch("database.database_login.connect_to_database")
    def test_login_session_version_uses_rehashed_credential(
        self, connect, verify, hash_password
    ):
        connection = MagicMock()
        cursor = connection.cursor.return_value
        cursor.fetchall.return_value = [
            (7, "staff@example.com", "legacy-password", "Staff")
        ]
        connect.return_value = connection

        result = login_user("staff@example.com", "current-password")

        self.assertEqual(
            result["user"]["session_version"],
            hashlib.sha256(b"upgraded-hash").hexdigest(),
        )
        self.assertIn(
            ("upgraded-hash", 7),
            [call.args[1] for call in cursor.execute.call_args_list if len(call.args) > 1],
        )
        connection.commit.assert_called_once()


if __name__ == "__main__":
    unittest.main()
