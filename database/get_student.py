import mssql_python 
from database.database_login import connect_to_database, close_connection, cheack_connection

def get_all_students():
    conn=connect_to_database()
    m=cheack_connection(conn)
    if m["status"]=="error":
        return m
    
    cursor=conn.cursor()
    
    cursor.execute("SELECT * FROM students")

    students=cursor.fetchall()
    close_connection(conn)
    cursor.close()

    if students:
        return {"status": "success", "students": students}
    else:
        return {"status": "error", "message": "No students found"}

    