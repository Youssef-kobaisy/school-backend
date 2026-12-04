import argparse
import secrets
from datetime import datetime, timedelta

from auth import PRINCIPAL_EMAIL, SUPERADMIN_EMAIL
from database.database_login import close_connection, connect_to_database
from database.passwords import hash_password
from database.rubric import CLASSES, VIOLATION_TYPES


_REQUIRED_COLUMNS = {
    "accounts": {"account_id", "email", "accounts_password", "teacher_name"},
    "class": {"class_id", "class_name"},
    "student": {"student_id", "name", "ssin", "image_", "class_id"},
    "violations_types": {"violation_id", "v_name", "violation_level"},
    "violations": {
        "violation_id",
        "student_id",
        "violations_id",
        "violation_description",
        "penalty",
        "teacher_name",
        "violation_date",
    },
}


def _validate_schema(cursor):
    for table, required in _REQUIRED_COLUMNS.items():
        cursor.execute(
            """
            SELECT COLUMN_NAME
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = 'dbo' AND TABLE_NAME = %s
            """,
            (table,),
        )
        found = {row[0].lower() for row in cursor.fetchall()}
        missing = required - found
        if missing:
            raise RuntimeError(
                f"Schema check failed for dbo.{table}; missing columns: "
                + ", ".join(sorted(missing))
            )

    cursor.execute(
        "SELECT COUNT(*) FROM dbo.accounts WHERE LOWER(email)=LOWER(%s)",
        (SUPERADMIN_EMAIL,),
    )
    if cursor.fetchone()[0] != 1:
        raise RuntimeError(
            "The configured system-owner account must exist exactly once; no data was changed"
        )


def _insert_many(cursor, table, columns, rows):
    if not rows:
        return
    names = ", ".join(f"[{column}]" for column in columns)
    row_placeholder = "(" + ", ".join("%s" for _ in columns) + ")"
    values_placeholder = ", ".join(row_placeholder for _ in rows)
    parameters = tuple(value for row in rows for value in row)
    cursor.execute(
        f"INSERT INTO dbo.[{table}] ({names}) VALUES {values_placeholder}",
        parameters,
    )


def replace_demo_data():
    conn = connect_to_database()
    cursor = conn.cursor()
    try:
        _validate_schema(cursor)
        class_rows = [(index, name) for index, name in enumerate(CLASSES, start=1)]
        type_rows = [
            (index, name, level)
            for index, (level, name) in enumerate(VIOLATION_TYPES, start=1)
        ]
        student_rows = [
            (1000 + index, f"طالب تجريبي {index:03d}", None, None, (index - 1) % 9 + 1)
            for index in range(1, 101)
        ]
        now = datetime.now().replace(microsecond=0)
        violation_rows = [
            (
                index,
                1000 + index,
                (index - 1) % len(type_rows) + 1,
                "سجل تجريبي آلي، لا يمثل واقعة حقيقية.",
                "إجراء تجريبي",
                "بيانات تجريبية",
                now - timedelta(days=(index - 1) % 30),
            )
            for index in range(1, 101)
        ]

        initial_credentials = []
        for email, name in (
            (PRINCIPAL_EMAIL, "مدير المدرسة"),
            ("rasha@sewedy.com.eg", "أخصائي شؤون الطلاب"),
        ):
            cursor.execute(
                """
                SELECT account_id
                FROM dbo.accounts WITH (TABLOCKX, HOLDLOCK)
                WHERE LOWER(email)=LOWER(%s)
                """,
                (email,),
            )
            if cursor.fetchone() is not None:
                continue
            cursor.execute(
                "SELECT ISNULL(MAX(account_id), 0) + 1 FROM dbo.accounts WITH (TABLOCKX, HOLDLOCK)"
            )
            account_id = cursor.fetchone()[0]
            password = secrets.token_urlsafe(24)
            cursor.execute(
                """
                INSERT INTO dbo.accounts (account_id, email, accounts_password, teacher_name)
                VALUES (%s, %s, %s, %s)
                """,
                (account_id, email, hash_password(password), name),
            )
            initial_credentials.append((email, password))

        cursor.execute("DELETE FROM dbo.violations")
        cursor.execute("DELETE FROM dbo.student")
        cursor.execute("DELETE FROM dbo.violations_types")
        cursor.execute("DELETE FROM dbo.[class]")
        _insert_many(cursor, "class", ("class_id", "class_name"), class_rows)
        _insert_many(
            cursor,
            "violations_types",
            ("violation_id", "v_name", "violation_level"),
            type_rows,
        )
        _insert_many(
            cursor,
            "student",
            ("student_id", "name", "ssin", "image_", "class_id"),
            student_rows,
        )
        _insert_many(
            cursor,
            "violations",
            (
                "violation_id",
                "student_id",
                "violations_id",
                "violation_description",
                "penalty",
                "teacher_name",
                "violation_date",
            ),
            violation_rows,
        )
        conn.commit()
        return {
            "counts": {
                "classes": len(class_rows),
                "violation_types": len(type_rows),
                "students": len(student_rows),
                "violations": len(violation_rows),
            },
            "initial_credentials": initial_credentials,
        }
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        close_connection(conn)


def main():
    parser = argparse.ArgumentParser(
        description="Replace school sample data without dropping tables or deleting accounts."
    )
    parser.add_argument("--apply", action="store_true", help="Apply the replacement transaction")
    parser.add_argument("--confirm", help="Must be exactly REPLACE-DEMO-DATA")
    args = parser.parse_args()
    if not args.apply or args.confirm != "REPLACE-DEMO-DATA":
        parser.error(
            "No data was changed. To apply, pass --apply --confirm REPLACE-DEMO-DATA"
        )
    result = replace_demo_data()
    print(
        "Sample data replaced successfully: "
        + ", ".join(f"{name}={count}" for name, count in result["counts"].items())
    )
    if result["initial_credentials"]:
        print("Initial passwords are shown once; store them securely:")
        for email, password in result["initial_credentials"]:
            print(f"{email}: {password}")


if __name__ == "__main__":
    main()
