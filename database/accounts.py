import hashlib

from auth import role_for_email
from database.database_login import close_connection, connect_to_database
from database.passwords import hash_password, verify_password


def account_exists(email: str) -> bool:
    conn = connect_to_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT COUNT(*) FROM dbo.accounts WHERE LOWER(email)=LOWER(%s)",
            (email,),
        )
        return cursor.fetchone()[0] == 1
    finally:
        cursor.close()
        close_connection(conn)


def account_session_version(email: str) -> str | None:
    conn = connect_to_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT accounts_password FROM dbo.accounts WHERE LOWER(email)=LOWER(%s)",
            (email,),
        )
        account = cursor.fetchone()
        if account is None or account[0] is None:
            return None
        return hashlib.sha256(str(account[0]).encode("utf-8")).hexdigest()
    finally:
        cursor.close()
        close_connection(conn)


def list_accounts():
    conn = connect_to_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT email, teacher_name FROM dbo.accounts ORDER BY teacher_name, email"
        )
        return [
            {
                "email": email,
                "name": teacher_name or email,
                "role": role_for_email(email),
            }
            for email, teacher_name in cursor.fetchall()
        ]
    finally:
        cursor.close()
        close_connection(conn)


def create_account(email: str, password: str, teacher_name: str):
    conn = connect_to_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            SELECT account_id
            FROM dbo.accounts WITH (TABLOCKX, HOLDLOCK)
            WHERE LOWER(email) = LOWER(%s)
            """,
            (email,),
        )
        if cursor.fetchone() is not None:
            conn.rollback()
            return {"status": "error", "message": "An account with this email already exists"}

        cursor.execute(
            "SELECT ISNULL(MAX(account_id), 0) + 1 FROM dbo.accounts"
        )
        account_id = cursor.fetchone()[0]
        cursor.execute(
            """
            INSERT INTO dbo.accounts (account_id, email, accounts_password, teacher_name)
            VALUES (%s, %s, %s, %s)
            """,
            (account_id, email, hash_password(password), teacher_name),
        )
        conn.commit()
        return {
            "status": "success",
            "account": {
                "email": email,
                "name": teacher_name,
                "role": role_for_email(email),
            },
        }
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        close_connection(conn)


def delete_account(email: str):
    conn = connect_to_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "DELETE FROM dbo.accounts WHERE LOWER(email) = LOWER(%s)",
            (email,),
        )
        deleted = cursor.rowcount
        conn.commit()
        return deleted > 0
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        close_connection(conn)


def update_account_password(email: str, new_password: str, current_password: str | None = None) -> bool:
    conn = connect_to_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            SELECT account_id, accounts_password
            FROM dbo.accounts
            WHERE LOWER(email) = LOWER(%s)
            """,
            (email,),
        )
        account = cursor.fetchone()
        if account is None:
            conn.rollback()
            return False

        account_id, stored_password = account
        if current_password is not None:
            valid, _ = verify_password(current_password, stored_password)
            if not valid:
                conn.rollback()
                return False

        cursor.execute(
            "UPDATE dbo.accounts SET accounts_password=%s WHERE account_id=%s",
            (hash_password(new_password), account_id),
        )
        updated = cursor.rowcount
        if updated == 0:
            conn.rollback()
            return False
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        close_connection(conn)
