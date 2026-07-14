import mysql.connector
def get_connection():
    conn = mysql.connector.connect(
        host='localhost',
        user='root',          
        password='Swathi@2215',          
        database='order_tracking4_db'
    )
    return conn