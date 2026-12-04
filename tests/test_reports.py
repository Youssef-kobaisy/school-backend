import unittest
from datetime import datetime, timezone
from io import BytesIO
from unittest.mock import patch

from fastapi.testclient import TestClient
from openpyxl import load_workbook

import main
from auth import require_login
from database.reports import get_violation_report


class ViolationReportTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(main.app)
        main.app.dependency_overrides.clear()
        main.app.dependency_overrides[require_login] = lambda: {
            "email": "staff@example.com",
            "role": "specialist",
        }

    def tearDown(self):
        main.app.dependency_overrides.clear()
        self.client.close()

    @patch("database.reports.close_connection")
    @patch("database.reports.connect_to_database")
    def test_student_id_is_applied_as_a_parameterized_database_filter(
        self, connect, close_connection
    ):
        connection = connect.return_value
        cursor = connection.cursor.return_value
        cursor.description = []
        cursor.fetchall.return_value = []

        get_violation_report(student_id=1001)

        query, parameters = cursor.execute.call_args.args
        self.assertIn("s.student_id = %s", query)
        self.assertEqual(parameters, (1001,))
        close_connection.assert_called_once_with(connection)

    @patch(
        "router.reports.get_violation_report",
        return_value=[
            {
                "violation_id": 25,
                "student_id": 1001,
                "student_name": "=1+1",
                "class_name": "J1",
                "violation_level": 2,
                "violation_name": "تأخر تجريبي",
                "violation_description": "ملاحظة",
                "penalty": "تنبيه",
                "teacher_name": "أخصائي",
                "violation_date": datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc),
            }
        ],
    )
    def test_student_export_has_student_code_and_readable_workbook(self, get_report):
        response = self.client.get("/reports/violations.xlsx?student_id=1001")

        self.assertEqual(response.status_code, 200)
        self.assertIn("student-1001-violations.xlsx", response.headers["content-disposition"])
        get_report.assert_called_once_with(None, None, None, None, 1001)

        workbook = load_workbook(BytesIO(response.content), read_only=False)
        sheet = workbook["مخالفات الطالب"]
        headers = [sheet.cell(row=5, column=column).value for column in range(1, 11)]

        self.assertTrue(sheet.sheet_view.rightToLeft)
        self.assertEqual(sheet.freeze_panes, "C6")
        self.assertEqual(sheet["A1"].value, "سجل مخالفات الطالب رقم 1001")
        self.assertIn("رقم الطالب", headers)
        self.assertEqual(sheet["B6"].value, "1001")
        self.assertEqual(sheet["C6"].value, "'=1+1")
        self.assertNotEqual(sheet["C6"].data_type, "f")

    @patch("router.reports.get_violation_report")
    def test_student_export_rejects_nonpositive_student_id(self, get_report):
        response = self.client.get("/reports/violations.xlsx?student_id=0")

        self.assertEqual(response.status_code, 400)
        get_report.assert_not_called()


if __name__ == "__main__":
    unittest.main()
