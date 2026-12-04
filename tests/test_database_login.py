import os
import unittest
from unittest.mock import patch

from database.database_login import connect_to_database


class DatabaseConnectionTests(unittest.TestCase):
    @patch("database.database_login.pytds.connect")
    @patch("database.database_login.certifi.where", return_value="ca-bundle.pem")
    def test_connects_with_tls_and_configured_sql_credentials(
        self, certifi_where, pytds_connect
    ):
        settings = {
            "DB_SERVER": "sql.example.test",
            "DB_NAME": "school",
            "DB_USERNAME": "app",
            "DB_PASSWORD": "test-password",
        }
        with patch.dict(os.environ, settings):
            connection = connect_to_database()

        self.assertIs(connection, pytds_connect.return_value)
        certifi_where.assert_called_once_with()
        pytds_connect.assert_called_once_with(
            dsn=settings["DB_SERVER"],
            database=settings["DB_NAME"],
            user=settings["DB_USERNAME"],
            password=settings["DB_PASSWORD"],
            port=1433,
            cafile="ca-bundle.pem",
            validate_host=True,
        )

    @patch("database.database_login.pytds.connect")
    def test_missing_database_settings_raise_without_connecting(self, pytds_connect):
        settings = {
            "DB_SERVER": "",
            "DB_NAME": "",
            "DB_USERNAME": "",
            "DB_PASSWORD": "",
        }
        with patch.dict(os.environ, settings):
            with self.assertRaisesRegex(
                RuntimeError, "Missing database configuration:"
            ):
                connect_to_database()

        pytds_connect.assert_not_called()


if __name__ == "__main__":
    unittest.main()
