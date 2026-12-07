import os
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

cursor = connection.cursor(dictionary=True)


# ========================================
# LOAD ML DATASET
# ========================================

df = pd.read_csv(
    "data/ml_training_dataset.csv"
)


# ========================================
# SELECT STUDENT
# ========================================

print("\n========================================")
print("EDUGUARD 360 - PROGRESS MONITORING")
print("========================================")

student_id = input(
    "\nEnter Student ID (example: S0001): "
).strip()


# ========================================
# CHECK STUDENT
# ========================================

student_data = df[
    df["student_id"] == student_id
]

if student_data.empty:

    print("\nStudent ID not found.")

    cursor.close()
    connection.close()

    exit()


student = student_data.iloc[0]


# ========================================
# GET INTERVENTIONS
# ========================================

query = """
SELECT
    intervention_id,
    intervention_date,
    risk_area,
    intervention_type,
    notes,
    faculty,
    status
FROM interventions
WHERE student_id = %s
ORDER BY intervention_date DESC
"""

cursor.execute(
    query,
    (student_id,)
)

interventions = cursor.fetchall()


# ========================================
# DISPLAY STUDENT
# ========================================

print("\n----------------------------------------")
print("STUDENT INFORMATION")
print("----------------------------------------")

print(
    f"Student ID: {student_id}"
)

print(
    f"Attendance: "
    f"{student['attendance_percentage']:.2f}%"
)

print(
    f"Assignment Score: "
    f"{student['assignment_average_score']:.2f}"
)

print(
    f"Assignment Submission Rate: "
    f"{student['assignment_submission_rate']:.2f}%"
)

print(
    f"Mid-1 Performance: "
    f"{student['mid1_average_percentage']:.2f}%"
)

print(
    f"Previous Semester Percentage: "
    f"{student['previous_semester_percentage']:.2f}%"
)

print(
    f"Previous Semester CGPA: "
    f"{student['previous_semester_cgpa']:.2f}"
)


# ========================================
# DISPLAY INTERVENTIONS
# ========================================

print("\n----------------------------------------")
print("INTERVENTION HISTORY")
print("----------------------------------------")

if not interventions:

    print("No interventions recorded.")

else:

    for intervention in interventions:

        print(
            f"\nIntervention ID: "
            f"{intervention['intervention_id']}"
        )

        print(
            f"Date: "
            f"{intervention['intervention_date']}"
        )

        print(
            f"Risk Area: "
            f"{intervention['risk_area']}"
        )

        print(
            f"Type: "
            f"{intervention['intervention_type']}"
        )

        print(
            f"Faculty: "
            f"{intervention['faculty']}"
        )

        print(
            f"Status: "
            f"{intervention['status']}"
        )

        print(
            f"Notes: "
            f"{intervention['notes']}"
        )


# ========================================
# PROGRESS INDICATORS
# ========================================

print("\n----------------------------------------")
print("PROGRESS MONITORING")
print("----------------------------------------")

# For the current synthetic dataset,
# previous-semester values act as the
# baseline for academic comparison.

progress_scores = []

# Performance comparison
performance_change = (
    student["mid1_average_percentage"]
    - student["previous_semester_percentage"]
)

if performance_change > 5:

    performance_status = "Improved"

elif performance_change < -5:

    performance_status = "Declined"

else:

    performance_status = "Stable"


print(
    f"\nPerformance change: "
    f"{performance_change:+.2f}"
)

print(
    f"Performance status: "
    f"{performance_status}"
)


# ========================================
# ATTENDANCE STATUS
# ========================================

attendance = student[
    "attendance_percentage"
]

if attendance >= 75:

    attendance_status = "Satisfactory"

else:

    attendance_status = "Needs Attention"


print(
    f"\nAttendance status: "
    f"{attendance_status}"
)


# ========================================
# ASSIGNMENT STATUS
# ========================================

submission_rate = student[
    "assignment_submission_rate"
]

if submission_rate >= 75:

    assignment_status = "Satisfactory"

else:

    assignment_status = "Needs Attention"


print(
    f"Assignment submission status: "
    f"{assignment_status}"
)


# ========================================
# OVERALL PROGRESS
# ========================================

positive_indicators = 0
negative_indicators = 0


if performance_status == "Improved":
    positive_indicators += 1

elif performance_status == "Declined":
    negative_indicators += 1


if attendance_status == "Satisfactory":
    positive_indicators += 1

else:
    negative_indicators += 1


if assignment_status == "Satisfactory":
    positive_indicators += 1

else:
    negative_indicators += 1


if positive_indicators > negative_indicators:

    overall_status = "Improved"

elif negative_indicators > positive_indicators:

    overall_status = "Needs Attention"

else:

    overall_status = "Stable"


print(
    f"\nOverall Progress: "
    f"{overall_status}"
)


# ========================================
# FINAL SUMMARY
# ========================================

print("\n========================================")
print("PROGRESS MONITORING COMPLETED")
print("========================================")

print(
    f"Student: {student_id}"
)

print(
    f"Overall Status: {overall_status}"
)

print(
    f"Interventions Recorded: "
    f"{len(interventions)}"
)


# ========================================
# CLOSE DATABASE
# ========================================

cursor.close()
connection.close()

print("\nDatabase connection closed.")