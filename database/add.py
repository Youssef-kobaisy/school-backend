from datetime import datetime
from database.database_login import connect_to_database, close_connection, cheack_connection


def add_violation(
    student_id: int,
    violations_id: int,
    violation_id: int | None = None,
    violation_description: str | None = None,
    penalty: str | None = None,
    teacher_name: str | None = None,
    violation_date: datetime | str | None = None,
):
    conn = connect_to_database()
    status_check = cheack_connection(conn)
    if status_check["status"] != "success":
        return status_check

    # لو التاريخ مش مبعوت، خليه وقت التسجيل الحالي
    if violation_date is None:
        violation_date = datetime.now()

    cursor = conn.cursor()
    try:
        # 1. التأكد إن الطالب موجود
        cursor.execute("SELECT 1 FROM student WHERE student_id = %s", (student_id,))
        if cursor.fetchone() is None:
            return {"status": "error", "message": "Student not found"}

        # 2. التأكد إن نوع/درجة المخالفة موجود في violations_types
        cursor.execute(
            "SELECT 1 FROM violations_types WHERE violation_id = %s",
            (violations_id,),
        )
        if cursor.fetchone() is None:
            return {"status": "error", "message": "Violation type not found"}

        if violation_id is None:
            cursor.execute(
                """
                SELECT COALESCE(MAX(violation_id), 0) + 1
                FROM violations WITH (TABLOCKX, HOLDLOCK)
                """
            )
            violation_id = cursor.fetchone()[0]

        insert_query = """
            INSERT INTO violations (
                violation_id,
                student_id,
                violations_id,
                violation_description,
                penalty,
                teacher_name,
                violation_date
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        cursor.execute(
            insert_query,
            (
                violation_id,
                student_id,
                violations_id,
                violation_description,
                penalty,
                teacher_name,
                violation_date,
            ),
        )
        conn.commit()

        return {
            "status": "success",
            "message": "Violation added successfully",
            "violation_id": violation_id,
            "student_id": student_id,
        }

    except Exception as e:
        conn.rollback()
        return {"status": "error", "message": str(e)}

    finally:
        cursor.close()
        close_connection(conn)