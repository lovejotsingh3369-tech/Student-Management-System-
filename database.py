import os
import certifi
import mysql.connector
from dotenv import load_dotenv

# Render environment variables should not be overwritten
load_dotenv(override=False)

print("DB_HOST loaded:", bool(os.getenv("DB_HOST")))
print("DB_PORT loaded:", os.getenv("DB_PORT"))


DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "database": os.getenv("DB_NAME", "student_management"),
    "port": int(os.getenv("DB_PORT", "4000")),
    "connection_timeout": 20,
    "ssl_ca": certifi.where(),
    "ssl_verify_cert": True,
    "ssl_verify_identity": True,

}

def get_connection():
    if not DB_CONFIG["host"]:
        raise ValueError("DB_HOST is missing in environment variables")

    return mysql.connector.connect(**DB_CONFIG)

def initialize_database():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            student_id INT NOT NULL AUTO_INCREMENT,
            name VARCHAR(100) NOT NULL,
            email VARCHAR(150) NOT NULL,
            phone VARCHAR(20) DEFAULT NULL,
            course VARCHAR(100) DEFAULT NULL,
            department VARCHAR(100) DEFAULT NULL,
            semester INT NOT NULL,
            marks DECIMAL(5,2) NOT NULL DEFAULT 0.00,
            attendance DECIMAL(5,2) NOT NULL DEFAULT 0.00,
            created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (student_id),
            UNIQUE KEY email (email)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INT NOT NULL AUTO_INCREMENT,
            name VARCHAR(100) NOT NULL,
            email VARCHAR(150) NOT NULL,
            password VARCHAR(255) NOT NULL,
            role VARCHAR(20) DEFAULT 'user',
            created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (id),
            UNIQUE KEY email (email)
        )
    """)

    conn.commit()
    cursor.close()
    conn.close()



