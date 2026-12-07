import os
from datetime import date

import pandas as pd
import mysql.connector
from dotenv import load_dotenv


# ========================================
# LOAD DATABASE SETTINGS
# ========================================

load_dotenv()

connection = mysql.connector.connect(
    host=os.getenv("MYSQL_HOST"),
    port=int(os.getenv("MYSQL_PORT")),
    user=os.getenv("MYSQL_USER"),
    password=os.getenv("MYSQL_PASSWORD"),
    database=os.getenv("MYSQL_DATABASE")
)

cursor = connection.cursor()


# ========================================
# LOAD STUDENT RECOMMENDATIONS
# ========================================

recommendations = pd.read_csv(
    "data/student_recommendations.csv"
)


# ========================================
# DISPLAY STUDENTS
# ========================================

print("\n========================================")
print("EDUGUARD 360 - RECORD INTERVENTION")
print("========================================")

student_id = input(
    "\nEnter Student ID (example: S0001): "
).strip()


# ========================================
# CHECK STUDENT
# ========================================

student = recommendations[
    recommendations["student_id"] == student_id
]

if student.empty:

    print("\nStudent ID not found.")

    cursor.close()
    connection.close()

    exit()


student = student.iloc[0]


# ========================================
# DISPLAY CURRENT RISK INFORMATION
# ========================================

print("\n----------------------------------------")
print("CURRENT STUDENT RISK INFORMATION")
print("----------------------------------------")

print(
    f"Student ID       : {student['student_id']}"
)

print(
    f"Risk Level       : {student['risk_level']}"
)

print(
    f"Primary Risk Area: {student['primary_risk_area']}"
)

print(
    f"Primary Factor   : {student['primary_factor']}"
)

print(
    f"Support Priority : {student['support_priority']}"
)

print(
    f"Recommendation   : {student['recommendation']}"
)


# ========================================
# FACULTY INPUT
# ========================================

print("\n----------------------------------------")
print("INTERVENTION DETAILS")
print("----------------------------------------")

intervention_type = input(
    "Intervention type: "
).strip()

notes = input(
    "Faculty notes: "
).strip()

faculty = input(
    "Faculty name: "
).strip()

status = input(
    "Status (Planned / In Progress / Completed): "
).strip()


# ========================================
# INSERT INTERVENTION
# ========================================

insert_query = """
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
VALUES
(
    %s,
    %s,
    %s,
    %s,
    %s,
    %s,
    %s
)
"""

data = (
    student_id,
    date.today(),
    student["primary_risk_area"],
    intervention_type,
    notes,
    faculty,
    status
)

cursor.execute(
    insert_query,
    data
)

connection.commit()


# ========================================
# GET NEW INTERVENTION ID
# ========================================

intervention_id = cursor.lastrowid


# ========================================
# SUCCESS MESSAGE
# ========================================

print("\n========================================")
print("INTERVENTION RECORDED SUCCESSFULLY")
print("========================================")

print(
    f"Intervention ID : {intervention_id}"
)

print(
    f"Student ID      : {student_id}"
)

print(
    f"Risk Area       : {student['primary_risk_area']}"
)

print(
    f"Date            : {date.today()}"
)

print(
    f"Status          : {status}"
)


# ========================================
# CLOSE CONNECTION
# ========================================

cursor.close()
connection.close()

print("\nDatabase connection closed.")