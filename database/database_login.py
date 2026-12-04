import hashlib
import os
from pathlib import Path

import mssql_python
from dotenv import load_dotenv

from database.passwords import hash_password, verify_password

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def connect_to_database():
    settings = {
        "DB_SERVER": os.getenv("DB_SERVER"),
        "DB_NAME": os.getenv("DB_NAME"),
        "DB_USERNAME": os.getenv("DB_USERNAME"),
        "DB_PASSWORD": os.getenv("DB_PASSWORD"),
    }
    missing = [name for name, value in settings.items() if not value]
    if missing:
        raise RuntimeError(
            "Missing database configuration: " + ", ".join(missing)
        )

    connection_string = (
        f"Server={settings['DB_SERVER']};"
        f"Database={settings['DB_NAME']};"
        f"UID={settings['DB_USERNAME']};"
        f"PWD={settings['DB_PASSWORD']};"
        "Encrypt=yes;"
        "TrustServerCertificate=yes;"
    )
    return mssql_python.connect(connection_string)


def close_connection(conn):
    conn.close()


def cheack_connection(conn):
    if conn is not None:
        return {"status": "success", "message": "Connection established successfully"}
    return {"status": "error", "message": "Failed to establish connection"}


def login_user(email, password):
    conn = connect_to_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            SELECT account_id, email, accounts_password, teacher_name
            FROM dbo.accounts
            WHERE LOWER(email) = LOWER(?)
            """,
            (email,),
        )
        accounts = cursor.fetchall()
        if len(accounts) > 1:
            raise RuntimeError("Multiple accounts use the same email address")
        if not accounts:
            return {"status": "error", "message": "Invalid email or password"}

        account_id, account_email, stored_password, teacher_name = accounts[0]
        valid, needs_rehash = verify_password(password, stored_password)
        if not valid:
            return {"status": "error", "message": "Invalid email or password"}

        if needs_rehash:
            stored_password = hash_password(password)
            cursor.execute(
                "UPDATE dbo.accounts SET accounts_password=? WHERE account_id=?",
                (stored_password, account_id),
            )
            conn.commit()
        return {
            "status": "success",
            "user": {
                "email": account_email,
                "name": teacher_name or account_email,
                "session_version": hashlib.sha256(
                    str(stored_password).encode("utf-8")
                ).hexdigest(),
            },
        }
    finally:
        cursor.close()
        close_connection(conn)

