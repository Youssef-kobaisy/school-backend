from database.database_login import (
    cheack_connection,
    close_connection,
    connect_to_database,
)


def _read_rows(query):
    conn = connect_to_database()
    status_check = cheack_connection(conn)
    if status_check["status"] != "success":
        return status_check

    cursor = conn.cursor()
    try:
        cursor.execute(query)
        columns = [column[0] for column in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]
    finally:
        cursor.close()
        close_connection(conn)


def get_classes():
    return {
        "status": "success",
        "classes": _read_rows(
            "SELECT class_id, class_name FROM class ORDER BY class_name"
        ),
    }


def get_violation_types():
    return {
        "status": "success",
        "violation_types": _read_rows(
            """
            SELECT violation_id, v_name, violation_level
            FROM violations_types
            ORDER BY violation_level, v_name
            """
        ),
    }
