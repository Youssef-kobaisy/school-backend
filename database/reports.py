from datetime import date

from database.database_login import close_connection, connect_to_database


def get_violation_report(
    start_date: date | None = None,
    end_date: date | None = None,
    violation_level: int | None = None,
    class_id: int | None = None,
    student_id: int | None = None,
):
    filters = []
    parameters = []
    if start_date is not None:
        filters.append("v.violation_date >= %s")
        parameters.append(start_date)
    if end_date is not None:
        filters.append("v.violation_date < DATEADD(day, 1, %s)")
        parameters.append(end_date)
    if violation_level is not None:
        filters.append("vt.violation_level = %s")
        parameters.append(violation_level)
    if class_id is not None:
        filters.append("s.class_id = %s")
        parameters.append(class_id)
    if student_id is not None:
        filters.append("s.student_id = %s")
        parameters.append(student_id)

    where_clause = f"WHERE {' AND '.join(filters)}" if filters else ""
    conn = connect_to_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            f"""
            SELECT
                v.violation_id,
                s.student_id,
                s.name AS student_name,
                c.class_name,
                vt.violation_level,
                vt.v_name AS violation_name,
                v.violation_description,
                v.penalty,
                v.teacher_name,
                v.violation_date
            FROM dbo.violations v
            INNER JOIN dbo.student s ON s.student_id = v.student_id
            INNER JOIN dbo.class c ON c.class_id = s.class_id
            INNER JOIN dbo.violations_types vt ON vt.violation_id = v.violations_id
            {where_clause}
            ORDER BY v.violation_date DESC, s.name
            """,
            tuple(parameters),
        )
        columns = [column[0] for column in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]
    finally:
        cursor.close()
        close_connection(conn)
