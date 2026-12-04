from database.database_login import close_connection, connect_to_database


def create_student(name: str, class_id: int, ssin: int | None, image_url: str | None):
    conn = connect_to_database()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT 1 FROM dbo.class WHERE class_id=%s", (class_id,))
        if cursor.fetchone() is None:
            return {"status": "error", "message": "Class not found"}

        cursor.execute(
            "SELECT ISNULL(MAX(student_id), 0) + 1 FROM dbo.student WITH (TABLOCKX, HOLDLOCK)"
        )
        student_id = cursor.fetchone()[0]
        cursor.execute(
            """
            INSERT INTO dbo.student (student_id, name, ssin, image_, class_id)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (student_id, name, ssin, image_url, class_id),
        )
        conn.commit()
        return {"status": "success", "student_id": student_id}
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        close_connection(conn)


def update_student(
    student_id: int,
    name: str,
    class_id: int,
    ssin: int | None,
    image_url: str | None,
):
    conn = connect_to_database()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT 1 FROM dbo.class WHERE class_id=%s", (class_id,))
        if cursor.fetchone() is None:
            return {"status": "error", "message": "Class not found"}

        cursor.execute(
            """
            UPDATE dbo.student
            SET name=%s, class_id=%s, ssin=%s, image_=%s
            WHERE student_id=%s
            """,
            (name, class_id, ssin, image_url, student_id),
        )
        updated = cursor.rowcount
        conn.commit()
        if not updated:
            return {"status": "error", "message": "Student not found"}
        return {"status": "success", "student_id": student_id}
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        close_connection(conn)


def delete_student(student_id: int):
    conn = connect_to_database()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM dbo.violations WHERE student_id=%s", (student_id,))
        cursor.execute("DELETE FROM dbo.student WHERE student_id=%s", (student_id,))
        deleted = cursor.rowcount
        conn.commit()
        return deleted > 0
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        close_connection(conn)


def delete_student_violation(student_id: int, violation_id: int):
    conn = connect_to_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "DELETE FROM dbo.violations WHERE student_id=%s AND violation_id=%s",
            (student_id, violation_id),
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
