import os
import pandas as pd
import mysql.connector
from dotenv import load_dotenv

# ============================================================
# LOAD DATABASE SETTINGS
# ============================================================

load_dotenv()

connection = mysql.connector.connect(
    host=os.getenv("MYSQL_HOST"),
    port=int(os.getenv("MYSQL_PORT")),
    user=os.getenv("MYSQL_USER"),
    password=os.getenv("MYSQL_PASSWORD"),
    database=os.getenv("MYSQL_DATABASE")
)

print("Connected to EduGuard 360 database!")


# ============================================================
# LOAD DATA FROM MYSQL
# ============================================================

students = pd.read_sql(
    "SELECT * FROM students",
    connection
)

attendance = pd.read_sql(
    "SELECT * FROM attendance_records",
    connection
)

assignments = pd.read_sql(
    "SELECT * FROM assignments",
    connection
)

assessments = pd.read_sql(
    "SELECT * FROM assessments",
    connection
)

lms = pd.read_sql(
    "SELECT * FROM lms_activity",
    connection
)


# ============================================================
# CONVERT DATES
# ============================================================

attendance["record_date"] = pd.to_datetime(
    attendance["record_date"]
)

assignments["assigned_date"] = pd.to_datetime(
    assignments["assigned_date"]
)

assessments["assessment_date"] = pd.to_datetime(
    assessments["assessment_date"]
)

lms["activity_date"] = pd.to_datetime(
    lms["activity_date"]
)


# ============================================================
# IMPORTANT DATES
# ============================================================

mid1_date = assessments[
    assessments["assessment_name"] == "Mid 1"
]["assessment_date"].min()

mid2_date = assessments[
    assessments["assessment_name"] == "Mid 2"
]["assessment_date"].min()

print(f"Mid 1 date: {mid1_date.date()}")
print(f"Mid 2 date: {mid2_date.date()}")


# ============================================================
# 1. PREVIOUS SEMESTER PERFORMANCE
# ============================================================

features = students[
    [
        "student_id",
        "previous_semester_percentage",
        "previous_semester_cgpa"
    ]
].copy()


# ============================================================
# 2. ATTENDANCE BEFORE MID 1
# ============================================================

attendance_before_mid1 = attendance[
    attendance["record_date"] <= mid1_date
]

attendance_features = (
    attendance_before_mid1
    .groupby("student_id")["attendance_percentage"]
    .mean()
    .reset_index()
)

attendance_features.rename(
    columns={
        "attendance_percentage": "attendance_percentage"
    },
    inplace=True
)

features = features.merge(
    attendance_features,
    on="student_id",
    how="left"
)


# ============================================================
# 3. ASSIGNMENT PERFORMANCE BEFORE MID 1
# ============================================================

assignments_before_mid1 = assignments[
    assignments["assigned_date"] <= mid1_date
].copy()

assignment_features = (
    assignments_before_mid1
    .groupby("student_id")
    .agg(
        assignment_average_score=("score", "mean"),
        assignments_given=("assignment_name", "count"),
        assignments_submitted=(
            "status",
            lambda x: (x != "Not Submitted").sum()
        )
    )
    .reset_index()
)

assignment_features["assignment_submission_rate"] = (
    assignment_features["assignments_submitted"]
    / assignment_features["assignments_given"]
    * 100
)

features = features.merge(
    assignment_features,
    on="student_id",
    how="left"
)


# ============================================================
# 4. MID 1 PERFORMANCE
# ============================================================

mid1 = assessments[
    assessments["assessment_name"] == "Mid 1"
].copy()

mid1["score_percentage"] = (
    mid1["score"] / mid1["max_score"] * 100
)

mid1_features = (
    mid1
    .groupby("student_id")["score_percentage"]
    .mean()
    .reset_index()
)

mid1_features.rename(
    columns={
        "score_percentage": "mid1_average_percentage"
    },
    inplace=True
)

features = features.merge(
    mid1_features,
    on="student_id",
    how="left"
)


# ============================================================
# 5. LMS ENGAGEMENT BEFORE MID 1
# ============================================================

lms_before_mid1 = lms[
    lms["activity_date"] <= mid1_date
].copy()

lms_features = (
    lms_before_mid1
    .groupby("student_id")
    .agg(
        avg_login_count=("login_count", "mean"),
        avg_resource_views=("resource_views", "mean"),
        avg_forum_activity=("forum_activity", "mean"),
        avg_time_spent_minutes=("time_spent_minutes", "mean")
    )
    .reset_index()
)

features = features.merge(
    lms_features,
    on="student_id",
    how="left"
)


# ============================================================
# 6. MID 2 PERFORMANCE = FUTURE OUTCOME
# ============================================================

mid2 = assessments[
    assessments["assessment_name"] == "Mid 2"
].copy()

mid2["score_percentage"] = (
    mid2["score"] / mid2["max_score"] * 100
)

outcome = (
    mid2
    .groupby("student_id")["score_percentage"]
    .mean()
    .reset_index()
)

outcome.rename(
    columns={
        "score_percentage": "mid2_average_percentage"
    },
    inplace=True
)


# ============================================================
# 7. CREATE SYNTHETIC TRAINING TARGET
# ============================================================

def assign_risk(score):

    if score >= 70:
        return "Low"

    elif score >= 50:
        return "Medium"

    else:
        return "High"


outcome["risk_level"] = outcome[
    "mid2_average_percentage"
].apply(assign_risk)


# ============================================================
# 8. COMBINE FEATURES + TARGET
# ============================================================

ml_dataset = features.merge(
    outcome,
    on="student_id",
    how="inner"
)


# ============================================================
# 9. HANDLE MISSING VALUES
# ============================================================

numeric_columns = ml_dataset.select_dtypes(
    include=["number"]
).columns

ml_dataset[numeric_columns] = (
    ml_dataset[numeric_columns]
    .fillna(ml_dataset[numeric_columns].median())
)


# ============================================================
# 10. ROUND NUMERIC VALUES
# ============================================================

for column in numeric_columns:
    ml_dataset[column] = ml_dataset[column].round(2)


# ============================================================
# 11. SAVE ML DATASET
# ============================================================

output_path = os.path.join(
    "data",
    "ml_training_dataset.csv"
)

ml_dataset.to_csv(
    output_path,
    index=False
)


# ============================================================
# 12. DISPLAY SUMMARY
# ============================================================

print("\n========================================")
print("ML Dataset Created Successfully")
print("========================================")

print(f"Students in dataset: {len(ml_dataset)}")

print("\nColumns:")
for column in ml_dataset.columns:
    print("-", column)

print("\nRisk distribution:")
print(
    ml_dataset["risk_level"]
    .value_counts()
)

print("\nDataset preview:")
print(
    ml_dataset.head()
)

connection.close()

print("\nSaved to:")
print(output_path)