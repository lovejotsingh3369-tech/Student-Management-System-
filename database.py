import os
import mysql.connector
from dotenv import load_dotenv

load_dotenv()

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
}

def get_connection():
    return mysql.connector.connect(
        **DB_CONFIG,
        database=os.getenv("DB_NAME", "student_management")
    )

def initialize_database():
    # Create the database if it does not already exist.
    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor()
    db_name = os.getenv("DB_NAME", "student_management")
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{db_name}`")
    cursor.close()
    conn.close()

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            student_id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            email VARCHAR(150) NOT NULL UNIQUE,
            phone VARCHAR(20),
            course VARCHAR(100),
            department VARCHAR(100),
            semester INT NOT NULL,
            marks DECIMAL(5,2) NOT NULL DEFAULT 0,
            attendance DECIMAL(5,2) NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    cursor.close()
    conn.close()
