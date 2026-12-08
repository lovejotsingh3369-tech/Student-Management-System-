
import os
import re
import bcrypt
import mysql.connector
import streamlit as st
from dotenv import load_dotenv

load_dotenv()


# ---------------------------------
# DATABASE CONNECTION
# ---------------------------------

def get_auth_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "student_management")
    )


# ---------------------------------
# CREATE USERS TABLE
# ---------------------------------

def init_auth():

    conn = get_auth_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            email VARCHAR(150) NOT NULL UNIQUE,
            password VARCHAR(255) NOT NULL,
            role VARCHAR(20) DEFAULT 'user',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Create initial admin account if it does not exist
    admin_email = os.getenv("ADMIN_EMAIL")
    admin_password = os.getenv("ADMIN_PASSWORD")

    if admin_email and admin_password:

        admin_email = admin_email.strip().lower()

        hashed_password = bcrypt.hashpw(
            admin_password.encode("utf-8"),
            bcrypt.gensalt()
        ).decode("utf-8")

        cursor.execute("""
            INSERT IGNORE INTO users
            (name, email, password, role)
            VALUES (%s, %s, %s, 'admin')
        """, ("Administrator", admin_email, hashed_password))

    conn.commit()
    cursor.close()
    conn.close()


# ---------------------------------
# PASSWORD HASHING
# ---------------------------------

def hash_password(password):

    return bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")


def verify_password(password, hashed_password):

    return bcrypt.checkpw(
        password.encode("utf-8"),
        hashed_password.encode("utf-8")
    )


# ---------------------------------
# LOGIN PAGE
# ---------------------------------

def render_auth_page():

    st.markdown("""
        <style>
        .stApp {
            background: linear-gradient(
                135deg, #0b1120, #151c32, #101827
            );
        }

        .login-heading {
            text-align: center;
            font-size: 34px;
            font-weight: 800;
            color: #ffffff;
        }

        .login-subtitle {
            text-align: center;
            color: #a0aec0;
            margin-bottom: 25px;
        }

        div[data-testid="stForm"] {
            background: #1b263b;
            padding: 25px;
            border: 1px solid #34445f;
            border-radius: 15px;
        }

        div[data-testid="stForm"] label {
            color: #e2e8f0;
        }
        </style>
    """, unsafe_allow_html=True)

    left, center, right = st.columns([1, 1.5, 1])

    with center:

        st.markdown(
            '<div class="login-heading">🎓 Student Portal</div>',
            unsafe_allow_html=True
        )

        st.markdown(
            '<div class="login-subtitle">'
            'Student Management System | Secure Access'
            '</div>',
            unsafe_allow_html=True
        )

        login_tab, register_tab = st.tabs(
            ["🔐 Login", "📝 Register"]
        )

        # -------------------------
        # LOGIN
        # -------------------------

        with login_tab:

            with st.form("login_form"):

                email = st.text_input(
                    "Email Address",
                    placeholder="Enter your email"
                )

                password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Enter your password"
                )

                submitted = st.form_submit_button(
                    "Login",
                    width="stretch"
                )

                if submitted:

                    if not email.strip() or not password:
                        st.error("Please enter email and password.")

                    else:
                        conn = get_auth_connection()
                        cursor = conn.cursor(dictionary=True)

                        cursor.execute(
                            "SELECT * FROM users WHERE email = %s",
                            (email.strip().lower(),)
                        )

                        user = cursor.fetchone()

                        cursor.close()
                        conn.close()

                        if user and verify_password(
                            password, user["password"]
                        ):

                            st.session_state.authenticated = True
                            st.session_state.user_id = user["id"]
                            st.session_state.user_name = user["name"]
                            st.session_state.user_email = user["email"]
                            st.session_state.user_role = user["role"]

                            st.success("Login successful!")
                            st.rerun()

                        else:
                            st.error("Invalid email or password.")

        # -------------------------
        # REGISTRATION
        # -------------------------

        with register_tab:

            with st.form("register_form"):

                name = st.text_input(
                    "Full Name",
                    placeholder="Enter your full name"
                )

                email = st.text_input(
                    "Email Address",
                    placeholder="Enter your email"
                )

                password = st.text_input(
                    "Create Password",
                    type="password"
                )

                confirm_password = st.text_input(
                    "Confirm Password",
                    type="password"
                )

                registered = st.form_submit_button(
                    "Create Account",
                    width="stretch"
                )

                if registered:

                    if not all([
                        name.strip(),
                        email.strip(),
                        password,
                        confirm_password
                    ]):
                        st.error("Please fill all fields.")

                    elif not re.fullmatch(
                        r"[^@\s]+@[^@\s]+\.[^@\s]+",
                        email.strip()
                    ):
                        st.error("Please enter a valid email.")

                    elif len(password) < 8:
                        st.error(
                            "Password must contain at least 8 characters."
                        )

                    elif password != confirm_password:
                        st.error("Passwords do not match.")

                    else:

                        conn = get_auth_connection()
                        cursor = conn.cursor()

                        try:
                            cursor.execute("""
                                INSERT INTO users
                                (name, email, password, role)
                                VALUES (%s, %s, %s, 'student')
                            """, (
                                name.strip(),
                                email.strip().lower(),
                                hash_password(password)
                            ))

                            conn.commit()

                            st.success(
                                "Account created successfully! "
                                "Please login."
                            )

                        except mysql.connector.IntegrityError:
                            st.error(
                                "This email is already registered."
                            )

                        except mysql.connector.Error as error:
                            st.error(f"Database error: {error}")

                        finally:
                            cursor.close()
                            conn.close()
