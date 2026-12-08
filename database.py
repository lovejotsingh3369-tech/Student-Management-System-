
import os
import mysql.connector
from dotenv import load_dotenv
import certifi

load_dotenv(
    dotenv_path=os.path.join(os.path.dirname(__file__), ".env"),
    override=False
)

DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "port": int(os.getenv("DB_PORT", "4000")),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "database": os.getenv("DB_NAME", "student_management"),
    "use_pure": True,
    "ssl_ca": certifi.where(),
    "ssl_verify_cert": True,
    "ssl_verify_identity": True
}

def get_connection():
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



