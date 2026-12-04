from database.database_login import connect_to_database, close_connection, cheack_connection
from database.images import serialize_student_image

def rows_to_dicts(cursor):
    if cursor.description is None:
        return []
    columns = [col[0] for col in cursor.description]
    rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
    for row in rows:
        if "image_" in row:
            row["image_"] = serialize_student_image(row["image_"])
    return rows


def get_all_students():
    conn = connect_to_database()
    status_check = cheack_connection(conn)
    if status_check["status"] != "success":
        return status_check

    cursor = conn.cursor()
    try:
        query = """
            SELECT
                s.student_id,
                s.name,
                s.ssin,
                s.image_,
                s.class_id,
                c.class_name,
                SUM(CASE WHEN vt.violation_level = 1 THEN 1 ELSE 0 END) AS level_1_count,
                SUM(CASE WHEN vt.violation_level = 2 THEN 1 ELSE 0 END) AS level_2_count,
                SUM(CASE WHEN vt.violation_level = 3 THEN 1 ELSE 0 END) AS level_3_count,
                SUM(CASE WHEN vt.violation_level = 4 THEN 1 ELSE 0 END) AS level_4_count
            FROM student s
            LEFT JOIN class c ON s.class_id = c.class_id
            LEFT JOIN violations v ON s.student_id = v.student_id
            LEFT JOIN violations_types vt ON v.violations_id = vt.violation_id
            GROUP BY s.student_id, s.name, s.ssin, s.image_, s.class_id, c.class_name
            ORDER BY s.student_id ASC
        """
        cursor.execute(query)
        students = rows_to_dicts(cursor)
        if students:
            return {"status": "success", "students": students}
        return {"status": "error", "message": "No students found"}
    finally:
        cursor.close()
        close_connection(conn)


def get_student_by_name(name: str):
    conn = connect_to_database()
    status_check = cheack_connection(conn)
    if status_check["status"] != "success":
        return status_check

    cursor = conn.cursor()
    try:
        query = """
            SELECT
                s.student_id,
                s.name,
                s.ssin,
                s.image_,
                s.class_id,
                c.class_name,
                SUM(CASE WHEN vt.violation_level = 1 THEN 1 ELSE 0 END) AS level_1_count,
                SUM(CASE WHEN vt.violation_level = 2 THEN 1 ELSE 0 END) AS level_2_count,
                SUM(CASE WHEN vt.violation_level = 3 THEN 1 ELSE 0 END) AS level_3_count,
                SUM(CASE WHEN vt.violation_level = 4 THEN 1 ELSE 0 END) AS level_4_count
            FROM student s
            LEFT JOIN class c ON s.class_id = c.class_id
            LEFT JOIN violations v ON s.student_id = v.student_id
            LEFT JOIN violations_types vt ON v.violations_id = vt.violation_id
            WHERE s.name LIKE %s
            GROUP BY s.student_id, s.name, s.ssin, s.image_, s.class_id, c.class_name
            ORDER BY s.student_id ASC
        """
        cursor.execute(query, (f"%{name}%",))
        students = rows_to_dicts(cursor)
        if students:
            return {"status": "success", "students": students}
        return {"status": "error", "message": "No matching students found"}
    finally:
        cursor.close()
        close_connection(conn)


def get_student_by_id(student_id: int):
    conn = connect_to_database()
    status_check = cheack_connection(conn)
    if status_check["status"] != "success":
        return status_check

    cursor = conn.cursor()
    try:
        student_query = """
            SELECT
                s.student_id,
                s.name,
                s.ssin,
                s.image_,
                s.class_id,
                c.class_name,
                SUM(CASE WHEN vt.violation_level = 1 THEN 1 ELSE 0 END) AS level_1_count,
                SUM(CASE WHEN vt.violation_level = 2 THEN 1 ELSE 0 END) AS level_2_count,
                SUM(CASE WHEN vt.violation_level = 3 THEN 1 ELSE 0 END) AS level_3_count,
                SUM(CASE WHEN vt.violation_level = 4 THEN 1 ELSE 0 END) AS level_4_count
            FROM student s
            LEFT JOIN class c ON s.class_id = c.class_id
            LEFT JOIN violations v ON s.student_id = v.student_id
            LEFT JOIN violations_types vt ON v.violations_id = vt.violation_id
            WHERE s.student_id = %s
            GROUP BY s.student_id, s.name, s.ssin, s.image_, s.class_id, c.class_name
        """
        cursor.execute(student_query, (student_id,))
        students = rows_to_dicts(cursor)

        if not students:
            return {"status": "error", "message": "Student not found"}

        student = students[0]

        violations_query = """
            SELECT
                v.violation_id,
                vt.v_name AS violation_name,
                vt.violation_level,
                v.violation_description,
                v.penalty,
                v.teacher_name,
                v.violation_date
            FROM violations v
            INNER JOIN violations_types vt ON v.violations_id = vt.violation_id
            WHERE v.student_id = %s
            ORDER BY v.violation_date DESC
        """
        cursor.execute(violations_query, (student_id,))
        violations = rows_to_dicts(cursor)

        for item in violations:
            if item.get("violation_date") is not None and hasattr(item["violation_date"], "isoformat"):
                item["violation_date"] = item["violation_date"].isoformat()

        student["violations"] = violations
        return {"status": "success", "student": student}
    finally:
        cursor.close()
        close_connection(conn)