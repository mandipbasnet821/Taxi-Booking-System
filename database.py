import mysql.connector
from mysql.connector import Error

def connect_db():
    try:
        connection = mysql.connector.connect(
            host = "localhost",
            user = "root",
            password = "9847660775",
            database = "Taxi_Booking_System"
        )
        if connection.is_connected():
            print("MySQL is Connected!")
            return connection
    except Error as e:
        print("Database connection Error:",e)
        return None