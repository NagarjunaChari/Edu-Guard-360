import os
import random
from datetime import date, timedelta

import numpy as np
import pandas as pd


# ============================================================
# SETTINGS
# ============================================================

NUM_STUDENTS = 500
NUM_SUBJECTS = 6

SEMESTER_START = date(2026, 7, 1)
SEMESTER_END = date(2026, 12, 20)

OUTPUT_DIR = "data"

random.seed(42)
np.random.seed(42)

os.makedirs(OUTPUT_DIR, exist_ok=True)


# ============================================================
# BASIC INFORMATION
# ============================================================

departments = [
    "CSE",
    "ECE",
    "EEE",
    "IT",
]

subjects = [
    "DBMS",
    "Operating Systems",
    "Python Programming",
    "Computer Networks",
    "Data Structures",
    "Software Engineering",
]


# ============================================================
# 1. STUDENTS
# ============================================================

students = []

for i in range(1, NUM_STUDENTS + 1):
   
    ability = np.clip(
            np.random.normal(65, 18),
            35,
            90
        )
    student_id = f"S{i:04d}"

    name = f"Student {i:04d}"

    department = random.choice(departments)

    semester = random.choice([5, 6, 7, 8])

    previous_percentage = round(
        np.clip(ability+np.random.normal(0, 5), 35, 95),
        2
    )

    previous_cgpa = round(
        np.clip(previous_percentage / 10 + np.random.normal(0, 0.25), 4.0, 9.8),
        2
    )

    students.append({
        "student_id": student_id,
        "name": name,
        "department": department,
        "semester": semester,
        "previous_semester_percentage": previous_percentage,
        "previous_semester_cgpa": previous_cgpa,
        "ability":ability
    })

students_df = pd.DataFrame(students)
students_df = students_df.drop(columns=["ability"])
students_df.to_csv(
    os.path.join(OUTPUT_DIR, "students.csv"),
    index=False
)


# ============================================================
# 2. ATTENDANCE
# ============================================================

attendance_records = []

current_date = SEMESTER_START

while current_date <= SEMESTER_END:

    # Attendance is recorded approximately once per week
    if current_date.weekday() == 0:

        for student in students:

            classes_held = random.randint(4, 7)

            # Student attendance tendency
            ability = student["ability"]

            attendance_base = np.clip(
                ability + 15 + np.random.normal(0, 8),
                40,
                100
            )

            attendance_percentage = np.clip(
                attendance_base,
                40,
                100
            )

            classes_attended = round(
                classes_held * attendance_percentage / 100
            )

            actual_percentage = round(
                classes_attended / classes_held * 100,
                2
            )

            attendance_records.append({
                "student_id": student["student_id"],
                "record_date": current_date,
                "classes_held": classes_held,
                "classes_attended": classes_attended,
                "attendance_percentage": actual_percentage
            })

    current_date += timedelta(days=1)


attendance_df = pd.DataFrame(attendance_records)

attendance_df.to_csv(
    os.path.join(OUTPUT_DIR, "attendance_records.csv"),
    index=False
)


# ============================================================
# 3. ASSIGNMENTS
# ============================================================

assignments = []

assignment_counter = 1

for student in students:

    for subject in subjects:

        # 2–4 assignments per subject
        number_of_assignments = random.randint(2, 4)

        for j in range(1, number_of_assignments + 1):

            assigned_date = SEMESTER_START + timedelta(
                days=random.randint(10, 140)
            )

            due_date = assigned_date + timedelta(
                days=random.randint(5, 14)
            )

            # Some students submit late or do not submit
            submission_probability = random.random()

            if submission_probability < 0.08:

                submission_date = None
                status = "Not Submitted"
                score = None

            else:

                late = random.random() < 0.15

                if late:
                    submission_date = due_date + timedelta(
                        days=random.randint(1, 5)
                    )
                    status = "Late"
                else:
                    submission_date = due_date - timedelta(
                        days=random.randint(0, 5)
                    )
                    status = "Submitted"

                    ability = student["ability"]

                    score = round(
                    np.clip(
                        ability + 10 + np.random.normal(0, 12),
                        20,
                        100
                    ),
                    2
                )

            assignments.append({
                "student_id": student["student_id"],
                "subject_name": subject,
                "assignment_name": f"Assignment {j}",
                "assigned_date": assigned_date,
                "due_date": due_date,
                "submission_date": submission_date,
                "max_score": 100,
                "score": score,
                "status": status
            })

            assignment_counter += 1


assignments_df = pd.DataFrame(assignments)

assignments_df.to_csv(
    os.path.join(OUTPUT_DIR, "assignments.csv"),
    index=False
)


# ============================================================
# 4. ASSESSMENTS
# ============================================================

assessments = []

for student in students:

    for subject in subjects:

        # -------------------------
        # Mid 1
        # -------------------------

        mid1_date = SEMESTER_START + timedelta(days=45)

        ability = student["ability"]

        mid1_percentage = np.clip(
            ability + np.random.normal(0, 8),
            20,
            95
        )

        mid1_score = round(
            mid1_percentage / 100 * 50,
            2
        )

        assessments.append({
            "student_id": student["student_id"],
            "subject_name": subject,
            "assessment_name": "Mid 1",
            "assessment_type": "Mid",
            "assessment_date": mid1_date,
            "max_score": 50,
            "score": mid1_score
        })

        # -------------------------
        # Mid 2
        # -------------------------

        mid2_date = SEMESTER_START + timedelta(days=105)

        # Allow improvement or decline
        change = np.random.normal(0, 5)

        mid2_percentage = np.clip(
            mid1_percentage + change,
            15,
            98
        )

        mid2_score = round(
            mid2_percentage / 100 * 50,
            2
        )
        assessments.append({
            "student_id": student["student_id"],
            "subject_name": subject,
            "assessment_name": "Mid 2",
            "assessment_type": "Mid",
            "assessment_date": mid2_date,
            "max_score": 50,
            "score": mid2_score
        })


assessments_df = pd.DataFrame(assessments)

assessments_df.to_csv(
    os.path.join(OUTPUT_DIR, "assessments.csv"),
    index=False
)


# ============================================================
# 5. LMS ACTIVITY
# ============================================================

lms_activity = []

current_date = SEMESTER_START

while current_date <= SEMESTER_END:

    # Record LMS activity twice per week
    if current_date.weekday() in [1, 4]:

        for student in students:
            ability = student["ability"]
            login_count = max(
                0,
                int(np.random.normal(
                    1 + ability / 25,
                    1
                ))
            )

            resource_views = max(
                0,
                int(np.random.normal(
                    ability / 6,
                    3
                ))
            )

            forum_activity = max(
                0,
                int(np.random.normal(
                    ability / 40,
                    1
                ))
            )

            time_spent = max(
                0,
                int(np.random.normal(
                    ability,
                    25
                ))
            )
            lms_activity.append({
                "student_id": student["student_id"],
                "activity_date": current_date,
                "login_count": login_count,
                "resource_views": resource_views,
                "forum_activity": forum_activity,
                "time_spent_minutes": time_spent
            })

    current_date += timedelta(days=1)


lms_df = pd.DataFrame(lms_activity)

lms_df.to_csv(
    os.path.join(OUTPUT_DIR, "lms_activity.csv"),
    index=False
)


# ============================================================
# 6. INTERVENTIONS
# ============================================================

interventions = []

intervention_types = [
    "Academic Counseling",
    "Attendance Counseling",
    "Faculty Mentoring",
    "Extra Assignment",
    "Parent Meeting",
]

risk_areas = [
    "Attendance",
    "Assignment",
    "Performance",
    "Engagement",
    "Combined",
]

# Only some students receive interventions
for student in students:

    if random.random() < 0.25:

        intervention_date = SEMESTER_START + timedelta(
            days=random.randint(70, 150)
        )

        interventions.append({
            "student_id": student["student_id"],
            "intervention_date": intervention_date,
            "risk_area": random.choice(risk_areas),
            "intervention_type": random.choice(intervention_types),
            "notes": "Faculty intervention recorded for student support.",
            "faculty": "Faculty Mentor",
            "status": random.choice([
                "Planned",
                "In Progress",
                "Completed"
            ])
        })


interventions_df = pd.DataFrame(interventions)

interventions_df.to_csv(
    os.path.join(OUTPUT_DIR, "interventions.csv"),
    index=False
)


# ============================================================
# SUMMARY
# ============================================================

print("\n========================================")
print("EduGuard 360 Demo Data Generated")
print("========================================")

print(f"Students:              {len(students_df):,}")
print(f"Attendance records:    {len(attendance_df):,}")
print(f"Assignment records:    {len(assignments_df):,}")
print(f"Assessment records:    {len(assessments_df):,}")
print(f"LMS activity records:  {len(lms_df):,}")
print(f"Interventions:         {len(interventions_df):,}")

print("\nFiles saved inside the 'data' folder.")

print("\nData generation completed successfully.")