import mssql_python 


connection_string = (
    "Server=db82976.public.databaseasp.net;"
    "Database=db82976;"
    "UID=db82976;"
    "PWD=q+6P=7FiL#k2;"
    "Encrypt=yes;"
    "TrustServerCertificate=yes;"
)

def connect_to_database():
    conn=mssql_python.connect(connection_string)
    return conn

def close_connection(conn): 
    conn.close()

def cheack_connection(conn):
    if conn is not None:
        return{"status": "success", "message": "Connection established successfully"}
    else:
        return{"status": "error", "message": "Failed to establish connection"}

def  login_user(email, password):

    conn=connect_to_database()
    m=cheack_connection(conn)
    if m["status"]=="error":
        return m
    
    cursor=conn.cursor()
    
    cursor.execute("SELECT * FROM accounts WHERE email=? AND accounts_password=? ", (email, password))

    user=cursor.fetchone()
    close_connection(conn)
    cursor.close()

    if user:
        return {"status": "success", "message": "Login successful"}
    else:
        return {"status": "error", "message": "Invalid email or password"}

