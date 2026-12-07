import os
import joblib
import pandas as pd
import shap

# ========================================
# LOAD DATA AND MODEL
# ========================================

df = pd.read_csv("data/ml_training_dataset.csv")

model = joblib.load("models/random_forest.pkl")
feature_columns = joblib.load("models/feature_columns.pkl")

X = df[feature_columns].copy()

# ========================================
# SHAP EXPLAINER
# ========================================

explainer = shap.TreeExplainer(model)
shap_values = explainer.shap_values(X)

classes = model.classes_

print("\n========================================")
print("SHAP EXPLAINABILITY - ALL STUDENTS")
print("========================================")

print(f"\nTotal students: {len(df)}")
print(f"Total features: {len(feature_columns)}")
print(f"Risk classes: {list(classes)}")

# ========================================
# HANDLE SHAP OUTPUT
# ========================================

if isinstance(shap_values, list):

    # Older SHAP format:
    # [class][student][feature]

    shap_array = shap_values

else:

    # Newer SHAP format:
    # [student][feature][class]

    shap_array = shap_values


# ========================================
# RISK AREA MAPPING
# ========================================

risk_area_mapping = {

    "attendance_percentage": "Attendance",

    "assignment_average_score": "Assignment",
    "assignments_given": "Assignment",
    "assignments_submitted": "Assignment",
    "assignment_submission_rate": "Assignment",

    "mid1_average_percentage": "Performance",
    "previous_semester_percentage": "Performance",
    "previous_semester_cgpa": "Performance",

    "avg_login_count": "Engagement",
    "avg_resource_views": "Engagement",
    "avg_forum_activity": "Engagement",
    "avg_time_spent_minutes": "Engagement"
}


# ========================================
# STORE RESULTS
# ========================================

all_shap_results = []
all_risk_area_results = []


# ========================================
# PROCESS EACH STUDENT
# ========================================

for student_index in range(len(df)):

    student_id = df.iloc[student_index]["student_id"]

    student_features = X.iloc[student_index]

    # ------------------------------------
    # Prediction
    # ------------------------------------

    prediction = model.predict(
        student_features.to_frame().T
    )[0]

    probabilities = model.predict_proba(
        student_features.to_frame().T
    )[0]

    class_index = list(classes).index(prediction)

    risk_probability = probabilities[class_index] * 100

    # ------------------------------------
    # Get SHAP values for predicted class
    # ------------------------------------

    if isinstance(shap_values, list):

        student_shap_values = (
            shap_values[class_index][student_index]
        )

    elif len(shap_values.shape) == 3:

        student_shap_values = (
            shap_values[
                student_index,
                :,
                class_index
            ]
        )

    else:

        student_shap_values = (
            shap_values[student_index]
        )

    # ------------------------------------
    # Create student SHAP dataframe
    # ------------------------------------

    shap_summary = pd.DataFrame({

        "student_id": student_id,

        "feature": feature_columns,

        "feature_value": student_features.values,

        "shap_value": student_shap_values

    })

    shap_summary["absolute_shap"] = (
        shap_summary["shap_value"].abs()
    )

    shap_summary["risk_area"] = (
        shap_summary["feature"]
        .map(risk_area_mapping)
    )

    # ------------------------------------
    # Sort by importance
    # ------------------------------------

    shap_summary = shap_summary.sort_values(
        "absolute_shap",
        ascending=False
    )

    # ------------------------------------
    # Top 5 contributing factors
    # ------------------------------------

    top_factors = shap_summary.head(5)

    for _, row in top_factors.iterrows():

        contribution = (
            "toward predicted class"
            if row["shap_value"] > 0
            else "away from predicted class"
        )

        all_shap_results.append({

            "student_id": student_id,

            "risk_level": prediction,

            "risk_probability": round(
                risk_probability,
                2
            ),

            "feature": row["feature"],

            "feature_value": round(
                row["feature_value"],
                2
            ),

            "shap_value": round(
                row["shap_value"],
                6
            ),

            "absolute_shap": round(
                row["absolute_shap"],
                6
            ),

            "contribution": contribution,

            "risk_area": row["risk_area"]

        })

    # ------------------------------------
    # Risk area contribution
    # ------------------------------------

    risk_area_summary = (
        shap_summary
        .groupby("risk_area")["absolute_shap"]
        .sum()
        .sort_values(
            ascending=False
        )
    )

    primary_risk_area = (
        risk_area_summary.index[0]
    )

    # ------------------------------------
    # Save risk-area results
    # ------------------------------------

    for area, value in risk_area_summary.items():

        all_risk_area_results.append({

            "student_id": student_id,

            "risk_level": prediction,

            "risk_area": area,

            "shap_contribution": round(
                value,
                6
            )

        })


# ========================================
# SAVE FILES
# ========================================

os.makedirs("data", exist_ok=True)

shap_results_df = pd.DataFrame(
    all_shap_results
)

risk_area_results_df = pd.DataFrame(
    all_risk_area_results
)

shap_results_df.to_csv(
    "data/shap_explanations_all_students.csv",
    index=False
)

risk_area_results_df.to_csv(
    "data/risk_area_summary_all_students.csv",
    index=False
)


# ========================================
# DISPLAY SAMPLE RESULTS
# ========================================

print("\n========================================")
print("SHAP ANALYSIS COMPLETED")
print("========================================")

print(
    f"\nStudents processed: {len(df)}"
)

print(
    f"SHAP explanation rows: "
    f"{len(shap_results_df)}"
)

print(
    f"Risk area rows: "
    f"{len(risk_area_results_df)}"
)

print("\nSample results:")

print(
    shap_results_df.head(10).to_string(
        index=False
    )
)

print("\nFiles created:")

print(
    "- data/shap_explanations_all_students.csv"
)

print(
    "- data/risk_area_summary_all_students.csv"
)

print("\n========================================")