import os
import pandas as pd
import mysql.connector
from dotenv import load_dotenv

# Load database credentials from .env
load_dotenv()

# --------------------------------------------------
# MySQL connection
# --------------------------------------------------

connection = mysql.connector.connect(
    host=os.getenv("MYSQL_HOST"),
    port=int(os.getenv("MYSQL_PORT")),
    user=os.getenv("MYSQL_USER"),
    password=os.getenv("MYSQL_PASSWORD"),
    database=os.getenv("MYSQL_DATABASE")
)

cursor = connection.cursor()

print("Connected to EduGuard 360 database!")


# --------------------------------------------------
# Helper function
# --------------------------------------------------

def insert_data(query, data):
    cursor.executemany(query, data)
    connection.commit()


# --------------------------------------------------
# 1. Students
# --------------------------------------------------

students_df = pd.read_csv("data/students.csv")

students_data = [
    (
        row["student_id"],
        row["name"],
        row["department"],
        int(row["semester"]),
        row["previous_semester_percentage"],
        row["previous_semester_cgpa"]
    )
    for _, row in students_df.iterrows()
]

insert_data(
    """
    INSERT INTO students
    (
        student_id,
        name,
        department,
        semester,
        previous_semester_percentage,
        previous_semester_cgpa
    )
    VALUES (%s, %s, %s, %s, %s, %s)
    """,
    students_data
)

print(f"Students inserted: {len(students_data)}")


# --------------------------------------------------
# 2. Attendance
# --------------------------------------------------

attendance_df = pd.read_csv("data/attendance_records.csv")

attendance_data = [
    (
        row["student_id"],
        row["record_date"],
        int(row["classes_held"]),
        int(row["classes_attended"]),
        row["attendance_percentage"]
    )
    for _, row in attendance_df.iterrows()
]

insert_data(
    """
    INSERT INTO attendance_records
    (
        student_id,
        record_date,
        classes_held,
        classes_attended,
        attendance_percentage
    )
    VALUES (%s, %s, %s, %s, %s)
    """,
    attendance_data
)

print(f"Attendance records inserted: {len(attendance_data)}")


# --------------------------------------------------
# 3. Assignments
# --------------------------------------------------

assignments_df = pd.read_csv(
    "data/assignments.csv",
    keep_default_na=False
)

assignments_data = []

for _, row in assignments_df.iterrows():

    submission_date = (
        None
        if row["submission_date"] == ""
        else row["submission_date"]
    )

    score = (
        None
        if row["score"] == ""
        else float(row["score"])
    )

    assignments_data.append(
        (
            row["student_id"],
            row["subject_name"],
            row["assignment_name"],
            row["assigned_date"],
            row["due_date"],
            submission_date,
            float(row["max_score"]),
            score,
            row["status"]
        )
    )

insert_data(
    """
    INSERT INTO assignments
    (
        student_id,
        subject_name,
        assignment_name,
        assigned_date,
        due_date,
        submission_date,
        max_score,
        score,
        status
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """,
    assignments_data
)

print(f"Assignment records inserted: {len(assignments_data)}")


# --------------------------------------------------
# 4. Assessments
# --------------------------------------------------

assessments_df = pd.read_csv("data/assessments.csv")

assessments_data = [
    (
        row["student_id"],
        row["subject_name"],
        row["assessment_name"],
        row["assessment_type"],
        row["assessment_date"],
        row["max_score"],
        row["score"]
    )
    for _, row in assessments_df.iterrows()
]

insert_data(
    """
    INSERT INTO assessments
    (
        student_id,
        subject_name,
        assessment_name,
        assessment_type,
        assessment_date,
        max_score,
        score
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s)
    """,
    assessments_data
)

print(f"Assessment records inserted: {len(assessments_data)}")


# --------------------------------------------------
# 5. LMS Activity
# --------------------------------------------------

lms_df = pd.read_csv("data/lms_activity.csv")

lms_data = [
    (
        row["student_id"],
        row["activity_date"],
        int(row["login_count"]),
        int(row["resource_views"]),
        int(row["forum_activity"]),
        int(row["time_spent_minutes"])
    )
    for _, row in lms_df.iterrows()
]

insert_data(
    """
    INSERT INTO lms_activity
    (
        student_id,
        activity_date,
        login_count,
        resource_views,
        forum_activity,
        time_spent_minutes
    )
    VALUES (%s, %s, %s, %s, %s, %s)
    """,
    lms_data
)

print(f"LMS activity records inserted: {len(lms_data)}")


# --------------------------------------------------
# 6. Interventions
# --------------------------------------------------

interventions_df = pd.read_csv("data/interventions.csv")

interventions_data = [
    (
        row["student_id"],
        row["intervention_date"],
        row["risk_area"],
        row["intervention_type"],
        row["notes"],
        row["faculty"],
        row["status"]
    )
    for _, row in interventions_df.iterrows()
]

insert_data(
    """
    INSERT INTO interventions
    (
        student_id,
        intervention_date,
        risk_area,
        intervention_type,
        notes,
        faculty,
        status
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s)
    """,
    interventions_data
)

print(f"Intervention records inserted: {len(interventions_data)}")


# --------------------------------------------------
# Finish
# --------------------------------------------------

cursor.close()
connection.close()

print("\n========================================")
print("All CSV data loaded into MySQL successfully!")
print("========================================")