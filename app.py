
import streamlit as st

st.set_page_config(
    page_title="Student Management System",
    page_icon="🎓",
    layout="wide"
)

import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import matplotlib.pyplot as plt

from database import get_connection, initialize_database
from auth import init_auth, render_auth_page


# DATABASE INITIALIZATION
@st.cache_resource
def setup_database():
    initialize_database()
    return True


try:
    setup_database()
except Exception as e:
    st.error("Database connection failed!")
    st.error(str(e))
    st.stop()


# AUTHENTICATION
init_auth()

if not st.session_state.get("authenticated", False):
    render_auth_page()
    st.stop()


# MAIN APPLICATION
st.title("🎓 Student Management System")

st.caption(
    "Manage student records, track academic performance, "
    "and explore insights."
)

def load_students():
    conn = get_connection()
    df = pd.read_sql(
        "SELECT student_id, name, email, phone, course, department, semester, marks, attendance, created_at FROM students ORDER BY student_id DESC",
        conn
    )
    conn.close()
    return df

def run_query(query, values=()):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(query, values)
    conn.commit()
    cursor.close()
    conn.close()



# ---------------------------------
# ROLE-BASED ACCESS CONTROL
# ---------------------------------

current_role = st.session_state.get("user_role")
current_email = st.session_state.get("user_email", "")

with st.sidebar:
    st.markdown("### 👤 Account")
    st.write(st.session_state.get("user_name", "User"))
    st.caption(str(current_role or "unknown").upper())

    if st.button("🚪 Logout", width="stretch"):
        for key in [
            "authenticated",
            "user_id",
            "user_name",
            "user_email",
            "user_role"
        ]:
            st.session_state.pop(key, None)
        st.rerun()

# STUDENT PORTAL: students can only retrieve their own email record.
if current_role == "student":
    st.title("🎓 Student Portal")
    st.caption("Your personal academic dashboard")

    conn = get_connection()
    try:
        student_df = pd.read_sql(
            """
            SELECT student_id, name, email, phone, course,
                   department, semester, marks, attendance, created_at
            FROM students
            WHERE LOWER(email) = LOWER(%s)
            LIMIT 1
            """,
            conn,
            params=(current_email,)
        )
    finally:
        conn.close()

    if student_df.empty:
        st.error(
            "Your student record could not be found. "
            "Please contact the administrator."
        )
    else:
        student = student_df.iloc[0]

        st.markdown(f"### Welcome, {student['name']}!")

        c1, c2, c3 = st.columns(3)
        c1.metric("My Marks", f"{float(student['marks']):.1f}%")
        c2.metric("My Attendance", f"{float(student['attendance']):.1f}%")
        c3.metric("My Semester", int(student["semester"]))

        st.subheader("📘 My Academic Details")
        left, right = st.columns(2)
        with left:
            st.write(f"**Student ID:** {int(student['student_id'])}")
            st.write(f"**Email:** {student['email']}")
            st.write(f"**Phone:** {student['phone'] or 'Not provided'}")
        with right:
            st.write(f"**Course:** {student['course'] or 'Not provided'}")
            st.write(f"**Department:** {student['department'] or 'Not provided'}")
            st.write(f"**Semester:** {int(student['semester'])}")

        st.subheader("📊 My Performance")
        performance_col, attendance_col = st.columns(2)
        with performance_col:
            st.progress(
                max(0.0, min(float(student["marks"]) / 100.0, 1.0)),
                text=f"Marks: {float(student['marks']):.1f}%"
            )
        with attendance_col:
            st.progress(
                max(0.0, min(float(student["attendance"]) / 100.0, 1.0)),
                text=f"Attendance: {float(student['attendance']):.1f}%"
            )

        st.caption(
            "This page only displays the student record linked to your login email."
        )

    st.stop()

# Only explicitly assigned admin accounts may access the management dashboard.
if current_role != "admin":
    st.error("Access denied. Your account does not have an authorized role.")
    st.stop()

menu = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Add Student",
        "Bulk Upload",
        "View / Search",
        "Update Student",
        "Delete Student",
        "Analytics"
    ]
)

if menu == "Dashboard":
    df = load_students()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total students", len(df))
    c2.metric("Average marks", f"{df['marks'].mean():.1f}" if not df.empty else "—")
    c3.metric("Average attendance", f"{df['attendance'].mean():.1f}%" if not df.empty else "—")
    c4.metric("Courses", df["course"].nunique() if not df.empty else 0)
    st.subheader("Recently added students")
    st.dataframe(df.head(10), width="stretch", hide_index=True)
    if df.empty:
        st.info("No records yet. Use Add Student to create your first record.")

elif menu == "Add Student":
    st.subheader("Add a new student")
    with st.form("add_student_form", clear_on_submit=True):
        name = st.text_input("Full name")
        email = st.text_input("Email")
        phone = st.text_input("Phone")
        course = st.text_input("Course", placeholder="B.Com")
        department = st.text_input("Department", placeholder="Commerce")
        semester = st.number_input("Semester", min_value=1, max_value=12, value=1)
        marks = st.number_input("Marks (%)", min_value=0.0, max_value=100.0, value=0.0, step=0.5)
        attendance = st.number_input("Attendance (%)", min_value=0.0, max_value=100.0, value=0.0, step=0.5)
        submitted = st.form_submit_button("Save student", type="primary")
    if submitted:
        if not name.strip() or not email.strip():
            st.error("Name and email are required.")
        else:
            try:
                run_query(
                    """INSERT INTO students (name,email,phone,course,department,semester,marks,attendance)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (name.strip(), email.strip(), phone.strip(), course.strip(), department.strip(),
                     int(semester), float(marks), float(attendance))
                )
                st.success("Student added successfully.")
            except Exception as e:
                st.error(f"Could not save student: {e}")

elif menu == "Bulk Upload":
    st.subheader("📤 Bulk Student Upload")

    uploaded_file = st.file_uploader(
        "Choose your CSV file",
        type=["csv"]
    )

    if uploaded_file is not None:
        try:
            df_upload = pd.read_csv(uploaded_file)

            required_columns = [
                "name", "email", "phone", "course",
                "department", "semester", "marks", "attendance"
            ]

            if not all(col in df_upload.columns for col in required_columns):
                st.error("CSV columns are missing or incorrect!")

            else:
                st.success(f"{len(df_upload)} students found!")
                st.dataframe(df_upload, width="stretch")

                if st.button("Import All Students"):
                    conn = get_connection()
                    cursor = conn.cursor()

                    try:
                        query = """
                            INSERT INTO students
                            (name, email, phone, course, department,
                             semester, marks, attendance)
                            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
                        """

                        data = [
                            tuple(row[col] for col in required_columns)
                            for _, row in df_upload.iterrows()
                        ]

                        cursor.executemany(query, data)
                        conn.commit()
                        st.success(f"{len(data)} students uploaded successfully!")

                    except Exception as e:
                        conn.rollback()
                        st.error(f"Upload failed: {e}")

                    finally:
                        cursor.close()
                        conn.close()

        except Exception as e:
            st.error(f"CSV reading error: {e}")
elif menu == "View / Search":
    st.subheader("Student records")
    df = load_students()
    search = st.text_input("Search by name, email, course, or department")
    if search:
        mask = df.astype(str).apply(lambda col: col.str.contains(search, case=False, na=False)).any(axis=1)
        df = df[mask]
    st.dataframe(df, width="stretch", hide_index=True)
    st.caption(f"{len(df)} record(s) shown")

elif menu == "Update Student":
    st.subheader("Update student details")
    df = load_students()
    if df.empty:
        st.info("No students available to update.")
    else:
        ids = df["student_id"].tolist()
        selected_id = st.selectbox("Select Student ID", ids)
        record = df[df.student_id == selected_id].iloc[0]
        with st.form("update_form"):
            name = st.text_input("Full name", str(record["name"]))
            email = st.text_input("Email", str(record["email"]))
            phone = st.text_input("Phone", str(record["phone"] or ""))
            course = st.text_input("Course", str(record["course"] or ""))
            department = st.text_input("Department", str(record["department"] or ""))
            semester = st.number_input("Semester", 1, 12, int(record["semester"]))
            marks = st.number_input("Marks (%)", 0.0, 100.0, float(record["marks"]), step=0.5)
            attendance = st.number_input("Attendance (%)", 0.0, 100.0, float(record["attendance"]), step=0.5)
            save = st.form_submit_button("Update record", type="primary")
        if save:
            run_query(
                """UPDATE students SET name=%s,email=%s,phone=%s,course=%s,department=%s,
                   semester=%s,marks=%s,attendance=%s WHERE student_id=%s""",
                (name.strip(), email.strip(), phone.strip(), course.strip(), department.strip(),
                 int(semester), float(marks), float(attendance), int(selected_id))
            )
            st.success("Student record updated.")

elif menu == "Delete Student":
    st.subheader("Delete a student")
    df = load_students()
    if df.empty:
        st.info("No students available to delete.")
    else:
        selected_id = st.selectbox("Select Student ID to delete", df["student_id"].tolist())
        selected = df[df.student_id == selected_id].iloc[0]
        st.warning(f"You are about to delete: {selected['name']} ({selected['email']})")
        confirm = st.checkbox("I understand this action cannot be undone.")
        if st.button("Delete student", type="primary", disabled=not confirm):
            run_query("DELETE FROM students WHERE student_id=%s", (int(selected_id),))
            st.success("Student deleted. Refresh the page to see the updated list.")

   
elif menu == "Analytics":
    st.title("📊 Student Analytics")
    st.caption("Interactive academic performance and student insights")

    df = load_students().copy()

    if df.empty:
        st.info("Add student records to view analytics.")

    else:
        # Prepare data
        df["marks"] = pd.to_numeric(df["marks"], errors="coerce")
        df["attendance"] = pd.to_numeric(df["attendance"], errors="coerce")
        df["course"] = df["course"].fillna("Not specified")
        df["department"] = df["department"].fillna("Not specified")
        df = df.dropna(subset=["marks", "attendance"]).reset_index(drop=True)

        # Dark theme styling
        st.markdown("""
        <style>
        .stApp {
            background-color: #0B1120;
        }
        [data-testid="stMetric"] {
            background-color: #172033;
            padding: 18px;
            border-radius: 12px;
            border: 1px solid #26344D;
        }
        [data-testid="stMetricLabel"] {
            color: #A7B4C9;
        }
        [data-testid="stMetricValue"] {
            color: #F8FAFC;
        }
        </style>
        """, unsafe_allow_html=True)

        # KPI cards
        total_students = len(df)
        avg_marks = df["marks"].mean()
        avg_attendance = df["attendance"].mean()
        total_courses = df["course"].nunique()

        c1, c2, c3, c4 = st.columns(4)

        c1.metric("Total Students", total_students)
        c2.metric("Average Marks", f"{avg_marks:.1f}%")
        c3.metric("Average Attendance", f"{avg_attendance:.1f}%")
        c4.metric("Total Courses", total_courses)

        # Shared chart styling
        chart_template = "plotly_dark"

        # COURSE PERFORMANCE
        st.subheader("📚 Course-wise Performance")

        course_data = (
            df.groupby("course", as_index=False)
            .agg(
                Average_Marks=("marks", "mean"),
                Students=("student_id", "count")
            )
            .sort_values("Average_Marks", ascending=True)
        )

        fig1 = px.bar(
            course_data,
            x="Average_Marks",
            y="course",
            orientation="h",
            text="Average_Marks",
            color="Average_Marks",
            color_continuous_scale="Blues",
            hover_data={
                "course": True,
                "Average_Marks": ":.2f",
                "Students": True
            },
            template=chart_template,
            title="Average Marks by Course"
        )

        fig1.update_traces(
            texttemplate="%{text:.1f}%",
            textposition="outside"
        )

        fig1.update_layout(
            height=380,
            xaxis_title="Average Marks (%)",
            yaxis_title="Course",
            coloraxis_showscale=False,
            margin=dict(l=20, r=40, t=65, b=30)
        )

        st.plotly_chart(fig1, width="stretch")

        # TWO COLUMN CHARTS
        col1, col2 = st.columns(2)

        # DEPARTMENT DONUT
        with col1:
            st.subheader("🏢 Department Distribution")

            department_data = (
                df.groupby("department")
                .size()
                .reset_index(name="Students")
            )

            fig2 = px.pie(
                department_data,
                names="department",
                values="Students",
                hole=0.62,
                template=chart_template,
                color_discrete_sequence=px.colors.qualitative.Set2,
                title="Students by Department"
            )

            fig2.update_traces(
                textinfo="percent",
                hovertemplate=(
                    "<b>%{label}</b><br>"
                    "Students: %{value}<br>"
                    "Share: %{percent}<extra></extra>"
                )
            )

            fig2.update_layout(height=380)
            st.plotly_chart(fig2, width="stretch")

        # MARKS DISTRIBUTION
        with col2:
            st.subheader("📈 Marks Distribution")

            fig3 = px.histogram(
                df,
                x="marks",
                nbins=10,
                template=chart_template,
                color_discrete_sequence=["#38BDF8"],
                title="Student Marks Distribution",
                hover_data=["name", "course"]
            )

            fig3.update_layout(
                height=380,
                xaxis_title="Marks (%)",
                yaxis_title="Number of Students",
                bargap=0.12
            )

            st.plotly_chart(fig3, width="stretch")

        # STUDENT PERFORMANCE SCATTER
        st.subheader("🎯 Interactive Student Performance")
        st.caption(
            "Har dot ek student ko represent karta hai. "
            "Student select karne ke liye dot par click karo."
        )

        plot_df = df.sort_values("student_id").reset_index(drop=True)

        fig4 = px.scatter(
            plot_df,
            x="attendance",
            y="marks",
            color="course",
            hover_name="name",
            hover_data={
                "student_id": True,
                "department": True,
                "attendance": ":.1f",
                "marks": ":.1f"
            },
            template=chart_template,
            title="Attendance vs Academic Marks",
            labels={
                "attendance": "Attendance (%)",
                "marks": "Marks (%)"
            }
        )

        fig4.update_traces(
         marker=dict(size=12, opacity=0.85),
         selected=dict(marker=dict(size=17, color="#FFD700"))
)
    
        fig4.update_layout(
            height=520,
            hovermode="closest",
            margin=dict(l=20, r=20, t=65, b=30)
        )

        chart_event = st.plotly_chart(
            fig4,
            width="stretch",
            on_select="rerun",
            selection_mode="points",
            key="student_performance_scatter"
        )

        # DISPLAY SELECTED STUDENT
        selected_points = chart_event.selection.points

        if selected_points:
            point_index = selected_points[0].get("point_index")

            if point_index is not None and point_index < len(plot_df):
                student = plot_df.iloc[point_index]

                st.markdown("### 👤 Selected Student Details")

                d1, d2, d3, d4 = st.columns(4)

                d1.metric("Student ID", int(student["student_id"]))
                d2.metric("Name", str(student["name"]))
                d3.metric("Marks", f"{student['marks']:.1f}%")
                d4.metric("Attendance", f"{student['attendance']:.1f}%")

                st.write(
                    f"**Course:** {student['course']}  |  "
                    f"**Department:** {student['department']}  |  "
                    f"**Semester:** {student['semester']}"
                )
        else:
            st.info("Click a point in the scatter chart to see student details.")

        # MARKS BY COURSE - BOX PLOT
        st.subheader("📦 Marks Comparison by Course")

        fig5 = px.box(
            df,
            x="course",
            y="marks",
            color="course",
            points="all",
            hover_data=["name", "student_id", "attendance"],
            template=chart_template,
            title="Marks Spread Across Courses"
        )

        fig5.update_layout(
            height=450,
            showlegend=False,
            xaxis_title="Course",
            yaxis_title="Marks (%)"
        )

        st.plotly_chart(fig5, width="stretch")

        # FULL STUDENT DATA
        with st.expander("View Complete Student Analytics Table"):
            st.dataframe(
                df[
                    [
                        "student_id", "name", "course",
                        "department", "semester", "marks", "attendance"
                    ]
                ],
                width="stretch",
                hide_index=True
            )
