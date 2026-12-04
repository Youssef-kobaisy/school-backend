import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

import main
from auth import require_login


class StudentPermissionTests(unittest.TestCase):
    def setUp(self):
        main.app.dependency_overrides.clear()
        self.client = TestClient(main.app)

    def tearDown(self):
        main.app.dependency_overrides.clear()
        self.client.close()

    @staticmethod
    def authenticate(role):
        main.app.dependency_overrides[require_login] = lambda: {
            "email": f"{role}@example.com",
            "role": role,
        }

    @staticmethod
    def student_payload():
        return {
            "name": "Student Example",
            "class_id": 3,
            "ssin": None,
            "image_url": None,
        }

    @patch(
        "router.violations.create_student",
        return_value={"status": "success", "student_id": 24},
    )
    def test_specialist_can_add_student(self, create_student):
        self.authenticate("specialist")

        response = self.client.post("/students/", json=self.student_payload())

        self.assertEqual(response.status_code, 201)
        create_student.assert_called_once_with(
            name="Student Example",
            class_id=3,
            ssin=None,
            image_url=None,
        )

    @patch(
        "router.violations.update_student",
        return_value={"status": "success", "student_id": 24},
    )
    def test_principal_can_edit_student(self, update_student):
        self.authenticate("principal")

        response = self.client.put("/students/24", json=self.student_payload())

        self.assertEqual(response.status_code, 200)
        update_student.assert_called_once_with(
            student_id=24,
            name="Student Example",
            class_id=3,
            ssin=None,
            image_url=None,
        )

    def test_adding_student_still_requires_login(self):
        response = self.client.post("/students/", json=self.student_payload())

        self.assertEqual(response.status_code, 401)

    @patch("router.violations.delete_student")
    def test_specialist_still_cannot_delete_student(self, delete_student):
        self.authenticate("specialist")

        response = self.client.delete("/students/24")

        self.assertEqual(response.status_code, 403)
        delete_student.assert_not_called()


if __name__ == "__main__":
    unittest.main()
