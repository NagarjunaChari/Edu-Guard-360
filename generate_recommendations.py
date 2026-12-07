import pandas as pd
import os

# ========================================
# LOAD SHAP RESULTS
# ========================================

shap_file = "data/shap_explanations_all_students.csv"
risk_area_file = "data/risk_area_summary_all_students.csv"

shap_df = pd.read_csv(shap_file)
risk_area_df = pd.read_csv(risk_area_file)


# ========================================
# DETERMINE PRIMARY RISK AREA
# ========================================

ml_df = pd.read_csv("data/ml_training_dataset.csv")
def calculate_risk_area(row):

    area_scores = {
        "Attendance": 0,
        "Assignment": 0,
        "Performance": 0,
        "Engagement": 0
    }

    # ------------------------------------
    # ATTENDANCE
    # ------------------------------------

    if row["attendance_percentage"] < 75:
        area_scores["Attendance"] += (
            (75 - row["attendance_percentage"]) / 75
        )

    # ------------------------------------
    # ASSIGNMENT
    # ------------------------------------

    if row["assignment_average_score"] < 60:
        area_scores["Assignment"] += (
            (60 - row["assignment_average_score"]) / 60
        )

    if row["assignment_submission_rate"] < 75:
        area_scores["Assignment"] += (
            (75 - row["assignment_submission_rate"]) / 75
        )

    # ------------------------------------
    # PERFORMANCE
    # ------------------------------------

    if row["mid1_average_percentage"] < 60:
        area_scores["Performance"] += (
            (60 - row["mid1_average_percentage"]) / 60
        )

    if row["previous_semester_percentage"] < 60:
        area_scores["Performance"] += (
            (60 - row["previous_semester_percentage"]) / 60
        )

    if row["previous_semester_cgpa"] < 6.0:
        area_scores["Performance"] += (
            (6.0 - row["previous_semester_cgpa"]) / 6.0
        )

    # ------------------------------------
    # ENGAGEMENT
    # ------------------------------------

    if row["avg_login_count"] < 2:
        area_scores["Engagement"] += 0.5

    if row["avg_resource_views"] < 8:
        area_scores["Engagement"] += 0.5

    if row["avg_forum_activity"] < 1:
        area_scores["Engagement"] += 0.5

    if row["avg_time_spent_minutes"] < 40:
        area_scores["Engagement"] += 0.5

    # ------------------------------------
    # PRIMARY AREA
    # ------------------------------------

    max_score = max(area_scores.values())

    if max_score == 0:
        return "Performance"

    return max(
        area_scores,
        key=area_scores.get
    )


ml_df["primary_risk_area"] = (
    ml_df.apply(
        calculate_risk_area,
        axis=1
    )
)


primary_risk_area_df = ml_df[
    [
        "student_id",
        "primary_risk_area"
    ]
].copy()


# ========================================
# ADD RISK LEVEL
# ========================================

risk_levels = (
    shap_df[
        [
            "student_id",
            "risk_level",
            "risk_probability"
        ]
    ]
    .drop_duplicates("student_id")
)

primary_risk_area_df = primary_risk_area_df.merge(
    risk_levels,
    on="student_id",
    how="left"
)
# ========================================
# GET TOP CONTRIBUTING FEATURE
# FROM PRIMARY RISK AREA
# ========================================

# Connect SHAP factors with the selected
# primary risk area for each student

shap_with_area = shap_df.merge(
    primary_risk_area_df[
        [
            "student_id",
            "primary_risk_area"
        ]
    ],
    on="student_id",
    how="left"
)

# Keep only SHAP factors that belong to
# the student's primary risk area

matching_factors = shap_with_area[
    shap_with_area["risk_area"]
    == shap_with_area["primary_risk_area"]
].copy()

# Select the strongest factor within
# that particular risk area

top_factor_df = (
    matching_factors
    .sort_values(
        ["student_id", "absolute_shap"],
        ascending=[True, False]
    )
    .groupby("student_id")
    .first()
    .reset_index()
)

top_factor_df = top_factor_df[
    [
        "student_id",
        "feature",
        "feature_value",
        "shap_value"
    ]
]

top_factor_df = top_factor_df.rename(
    columns={
        "feature": "primary_factor",
        "feature_value": "factor_value"
    }
)

# ========================================
# COMBINE RESULTS
# ========================================

recommendation_df = primary_risk_area_df.merge(
    top_factor_df,
    on="student_id",
    how="left"
)

# ========================================
# RECOMMENDATION FUNCTION
# ========================================

def generate_recommendation(risk_level, risk_area):

    if risk_level == "High":

        if risk_area == "Attendance":
            return (
                "Immediate attendance intervention recommended. "
                "Meet the student, identify attendance barriers, "
                "and monitor attendance regularly."
            )

        elif risk_area == "Assignment":
            return (
                "Immediate academic support recommended. "
                "Review pending assignments, provide guidance, "
                "and monitor submission progress."
            )

        elif risk_area == "Performance":
            return (
                "Immediate academic intervention recommended. "
                "Identify weak subjects or assessment areas, "
                "provide additional academic support, "
                "and monitor performance closely."
            )

        elif risk_area == "Engagement":
            return (
                "Immediate engagement support recommended. "
                "Encourage regular learning activity, "
                "resource usage, and faculty interaction."
            )

    elif risk_level == "Medium":

        if risk_area == "Attendance":
            return (
                "Monitor attendance closely and discuss "
                "possible attendance issues with the student."
            )

        elif risk_area == "Assignment":
            return (
                "Monitor assignment completion and provide "
                "support for pending or difficult assignments."
            )

        elif risk_area == "Performance":
            return (
                "Provide targeted academic support and review "
                "areas where the student's performance can improve."
            )

        elif risk_area == "Engagement":
            return (
                "Encourage more consistent learning engagement "
                "through regular LMS activity and faculty interaction."
            )

    else:

        if risk_area == "Attendance":
            return (
                "Continue monitoring attendance and encourage "
                "consistent class participation."
            )

        elif risk_area == "Assignment":
            return (
                "Continue monitoring assignment completion "
                "and maintain consistent submission habits."
            )

        elif risk_area == "Performance":
            return (
                "Continue monitoring academic performance "
                "and maintain current learning progress."
            )

        elif risk_area == "Engagement":
            return (
                "Maintain regular learning engagement and "
                "continued participation in academic activities."
            )

    return "Continue regular academic monitoring."


# ========================================
# CREATE RECOMMENDATIONS
# ========================================

recommendation_df["recommendation"] = (
    recommendation_df.apply(
        lambda row: generate_recommendation(
            row["risk_level"],
            row["primary_risk_area"]
        ),
        axis=1
    )
)


# ========================================
# CREATE SUPPORT PRIORITY
# ========================================

def support_priority(risk_level):

    if risk_level == "High":
        return "Immediate"

    elif risk_level == "Medium":
        return "Monitor"

    else:
        return "Routine"


recommendation_df["support_priority"] = (
    recommendation_df["risk_level"]
    .apply(support_priority)
)


# ========================================
# SELECT FINAL COLUMNS
# ========================================

final_df = recommendation_df[
    [
        "student_id",
        "risk_level",
        "primary_risk_area",
        "primary_factor",
        "factor_value",
        "shap_value",
        "support_priority",
        "recommendation"
    ]
]


# ========================================
# SAVE RESULTS
# ========================================

os.makedirs("data", exist_ok=True)

output_file = (
    "data/student_recommendations.csv"
)

final_df.to_csv(
    output_file,
    index=False
)


# ========================================
# DISPLAY RESULTS
# ========================================

print("\n========================================")
print("RECOMMENDATION MODULE")
print("========================================")

print(
    f"\nTotal students: {len(final_df)}"
)

print("\nRisk level distribution:")

print(
    final_df["risk_level"]
    .value_counts()
)


print("\nPrimary risk area distribution:")

print(
    final_df["primary_risk_area"]
    .value_counts()
)


print("\nSupport priority distribution:")

print(
    final_df["support_priority"]
    .value_counts()
)


print("\nSample recommendations:")

print(
    final_df.head(10).to_string(
        index=False
    )
)


print("\n========================================")
print("RECOMMENDATION GENERATION COMPLETED")
print("========================================")

print("\nFile created:")

print(
    "- data/student_recommendations.csv"
)

print("\n========================================")