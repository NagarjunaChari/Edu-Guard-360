import os
import joblib
import pandas as pd

from database.db import get_db_connection


MODEL_PATH = "models/random_forest.pkl"
FEATURE_PATH = "models/feature_columns.pkl"

DATASET_PATH = "data/ml_training_dataset.csv"
RECOMMENDATION_PATH = "data/student_recommendations.csv"


# Load trained model and feature columns
model = joblib.load(MODEL_PATH)
feature_columns = joblib.load(FEATURE_PATH)

def build_student_features(student_id):
    """
    Build the feature vector required by the trained Random Forest
    using the student's historical data stored in MySQL.
    """

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        # =====================================================
        # 1. STUDENT INFORMATION
        # =====================================================

        cursor.execute("""
            SELECT
                previous_semester_percentage,
                previous_semester_cgpa
            FROM students
            WHERE student_id = %s
        """, (student_id,))

        student = cursor.fetchone()

        if not student:
            raise ValueError(
                f"Student {student_id} was not found in students table."
            )


        # =====================================================
        # 2. ATTENDANCE
        # Use the latest available attendance record
        # =====================================================

        cursor.execute("""
            SELECT attendance_percentage
            FROM attendance_records
            WHERE student_id = %s
            ORDER BY record_date DESC
            LIMIT 1
        """, (student_id,))

        attendance = cursor.fetchone()

        attendance_percentage = (
            float(attendance["attendance_percentage"])
            if attendance and attendance["attendance_percentage"] is not None
            else 0.0
        )


        # =====================================================
        # 3. ASSIGNMENTS
        # =====================================================

        cursor.execute("""
            SELECT
                COUNT(*) AS assignments_given,

                SUM(
                    CASE
                        WHEN status IN ('Submitted', 'Late')
                        THEN 1
                        ELSE 0
                    END
                ) AS assignments_submitted,

                AVG(
                    CASE
                        WHEN score IS NOT NULL AND max_score > 0
                        THEN (score / max_score) * 100
                        ELSE NULL
                    END
                ) AS assignment_average_score

            FROM assignments

            WHERE student_id = %s
        """, (student_id,))

        assignments = cursor.fetchone()

        assignments_given = int(
            assignments["assignments_given"] or 0
        )

        assignments_submitted = int(
            assignments["assignments_submitted"] or 0
        )

        assignment_average_score = float(
            assignments["assignment_average_score"] or 0
        )

        if assignments_given > 0:

            assignment_submission_rate = (
                assignments_submitted
                / assignments_given
                * 100
            )

        else:

            assignment_submission_rate = 0.0


        # =====================================================
        # 4. MID 1 ASSESSMENT
        # =====================================================

        cursor.execute("""
            SELECT
                AVG(
                    CASE
                        WHEN max_score > 0
                        THEN (score / max_score) * 100
                        ELSE NULL
                    END
                ) AS mid1_average_percentage

            FROM assessments

            WHERE student_id = %s
              AND assessment_name = 'Mid 1'
        """, (student_id,))

        assessment = cursor.fetchone()

        mid1_average_percentage = float(
            assessment["mid1_average_percentage"] or 0
        )


        # =====================================================
        # 5. LMS ACTIVITY
        # These features use the average of available records
        # =====================================================

        cursor.execute("""
            SELECT
                AVG(login_count) AS avg_login_count,
                AVG(resource_views) AS avg_resource_views,
                AVG(forum_activity) AS avg_forum_activity,
                AVG(time_spent_minutes) AS avg_time_spent_minutes

            FROM lms_activity

            WHERE student_id = %s
        """, (student_id,))

        lms = cursor.fetchone()

        avg_login_count = float(
            lms["avg_login_count"] or 0
        )

        avg_resource_views = float(
            lms["avg_resource_views"] or 0
        )

        avg_forum_activity = float(
            lms["avg_forum_activity"] or 0
        )

        avg_time_spent_minutes = float(
            lms["avg_time_spent_minutes"] or 0
        )


        # =====================================================
        # 6. BUILD FINAL FEATURE DICTIONARY
        # =====================================================

        features = {

            "previous_semester_percentage":
                float(
                    student["previous_semester_percentage"] or 0
                ),

            "previous_semester_cgpa":
                float(
                    student["previous_semester_cgpa"] or 0
                ),

            "attendance_percentage":
                attendance_percentage,

            "assignment_average_score":
                assignment_average_score,

            "assignments_given":
                assignments_given,

            "assignments_submitted":
                assignments_submitted,

            "assignment_submission_rate":
                assignment_submission_rate,

            "mid1_average_percentage":
                mid1_average_percentage,

            "avg_login_count":
                avg_login_count,

            "avg_resource_views":
                avg_resource_views,

            "avg_forum_activity":
                avg_forum_activity,

            "avg_time_spent_minutes":
                avg_time_spent_minutes
        }


        # =====================================================
        # 7. VERIFY FEATURES MATCH TRAINING FEATURES
        # =====================================================

        missing_features = [
            feature
            for feature in feature_columns
            if feature not in features
        ]

        if missing_features:

            raise ValueError(
                f"Missing required features: {missing_features}"
            )


        # Return only the features expected by the model
        return {
            feature: features[feature]
            for feature in feature_columns
        }


    finally:

        cursor.close()
        connection.close()

def predict_student(student_data):
    """
    Predict academic risk for one student.
    """

    input_df = pd.DataFrame([student_data])

    # Keep exactly the features used during training
    input_df = input_df[feature_columns]

    prediction = model.predict(input_df)[0]

    probabilities = model.predict_proba(input_df)[0]

    class_index = list(model.classes_).index(prediction)

    probability = probabilities[class_index]

    return {
        "risk_level": prediction,
        "risk_probability": float(probability)
    }


def generate_and_save_all_predictions():
    """
    Generate predictions for all students and save them
    into the MySQL predictions table.
    """

    print("Loading student dataset...")

    df = pd.read_csv(DATASET_PATH)

    recommendations = pd.read_csv(RECOMMENDATION_PATH)

    print(f"Students found: {len(df)}")

    # Create lookup for recommendations
    recommendation_lookup = recommendations.set_index("student_id")

    # Make sure required features exist
    X = df[feature_columns]

    print("Generating predictions...")

    predictions = model.predict(X)
    probabilities = model.predict_proba(X)

    records = []

    for index, student_id in enumerate(df["student_id"]):

        risk_level = predictions[index]

        class_index = list(model.classes_).index(risk_level)

        risk_probability = float(probabilities[index][class_index])

        # Get recommendation information
        if student_id in recommendation_lookup.index:

            recommendation_row = recommendation_lookup.loc[student_id]

            primary_risk_area = recommendation_row["primary_risk_area"]
            recommendation = recommendation_row["recommendation"]

        else:

            primary_risk_area = "Performance"
            recommendation = "Continue routine academic monitoring."

        records.append(
            (
                student_id,
                risk_level,
                risk_probability,
                primary_risk_area,
                recommendation
            )
        )

    print(f"Predictions generated: {len(records)}")

    # Connect to MySQL
    connection = get_db_connection()
    cursor = connection.cursor()

    try:

        # predictions table represents the current prediction state.
        # Clear previous predictions before regenerating them.
        cursor.execute("DELETE FROM predictions")

        query = """
            INSERT INTO predictions
            (
                student_id,
                prediction_date,
                model_name,
                risk_level,
                risk_probability,
                primary_risk_area,
                recommendation
            )
            VALUES (%s, CURDATE(), %s, %s, %s, %s, %s)
        """

        data = [
            (
                student_id,
                "Random Forest",
                risk_level,
                risk_probability,
                primary_risk_area,
                recommendation
            )
            for (
                student_id,
                risk_level,
                risk_probability,
                primary_risk_area,
                recommendation
            ) in records
        ]

        cursor.executemany(query, data)

        connection.commit()

        print("Predictions saved successfully!")

    except Exception as error:

        connection.rollback()

        print("Error while saving predictions:")
        print(error)

        raise

    finally:

        cursor.close()
        connection.close()

    # Display summary
    summary = pd.Series(predictions).value_counts()

    print("\nRisk Prediction Summary")
    print("-----------------------")

    for risk_level in ["Low", "Medium", "High"]:

        count = int(summary.get(risk_level, 0))

        print(f"{risk_level}: {count}")

    print("\nTotal predictions:", len(records))

if __name__ == "__main__":

    student_id = "S0001"

    print("\nTesting database feature extraction...")
    print("------------------------------------")

    features = build_student_features(student_id)

    for feature, value in features.items():
        print(f"{feature}: {value}")


    print("\nTesting Random Forest prediction...")
    print("----------------------------------")

    result = predict_student(features)

    risk_level = result["risk_level"]
    risk_probability = result["risk_probability"]

    print("Risk Level:", risk_level)

    print(
        "Prediction Confidence:",
        f"{risk_probability * 100:.2f}%"
    )

    # ==========================================
    # CALCULATE PRIMARY RISK AREA
    # ==========================================

    def calculate_risk_area(features):

        area_scores = {
            "Attendance": 0,
            "Assignment": 0,
            "Performance": 0,
            "Engagement": 0
        }

        # Attendance
        if features["attendance_percentage"] < 75:
            area_scores["Attendance"] += (
                (75 - features["attendance_percentage"]) / 75
            )

        # Assignment
        if features["assignment_average_score"] < 60:
            area_scores["Assignment"] += (
                (60 - features["assignment_average_score"]) / 60
            )

        if features["assignment_submission_rate"] < 75:
            area_scores["Assignment"] += (
                (75 - features["assignment_submission_rate"]) / 75
            )

        # Performance
        if features["mid1_average_percentage"] < 60:
            area_scores["Performance"] += (
                (60 - features["mid1_average_percentage"]) / 60
            )

        if features["previous_semester_percentage"] < 60:
            area_scores["Performance"] += (
                (60 - features["previous_semester_percentage"]) / 60
            )

        if features["previous_semester_cgpa"] < 6.0:
            area_scores["Performance"] += (
                (6.0 - features["previous_semester_cgpa"]) / 6.0
            )

        # Engagement
        if features["avg_login_count"] < 2:
            area_scores["Engagement"] += 0.5

        if features["avg_resource_views"] < 8:
            area_scores["Engagement"] += 0.5

        if features["avg_forum_activity"] < 1:
            area_scores["Engagement"] += 0.5

        if features["avg_time_spent_minutes"] < 40:
            area_scores["Engagement"] += 0.5

        max_score = max(area_scores.values())

        if max_score == 0:
            return "Performance"

        return max(area_scores, key=area_scores.get)


    primary_risk_area = calculate_risk_area(features)

    print("Primary Risk Area:", primary_risk_area)
        # ==========================================
    # DETERMINE PRIMARY RISK FACTOR
    # ==========================================

    def get_primary_factor(features, risk_area):

        factors = {}

        if risk_area == "Attendance":
            if features["attendance_percentage"] < 75:
                factors["Attendance Percentage"] = (
                    features["attendance_percentage"]
                )

        elif risk_area == "Assignment":

            if features["assignment_average_score"] < 60:
                factors["Assignment Average Score"] = (
                    features["assignment_average_score"]
                )

            if features["assignment_submission_rate"] < 75:
                factors["Assignment Submission Rate"] = (
                    features["assignment_submission_rate"]
                )

        elif risk_area == "Performance":

            if features["mid1_average_percentage"] < 60:
                factors["Mid 1 Performance"] = (
                    features["mid1_average_percentage"]
                )

            if features["previous_semester_percentage"] < 60:
                factors["Previous Semester Percentage"] = (
                    features["previous_semester_percentage"]
                )

            if features["previous_semester_cgpa"] < 6.0:
                factors["Previous Semester CGPA"] = (
                    features["previous_semester_cgpa"]
                )

        elif risk_area == "Engagement":

            if features["avg_login_count"] < 2:
                factors["LMS Login Count"] = (
                    features["avg_login_count"]
                )

            if features["avg_resource_views"] < 8:
                factors["LMS Resource Views"] = (
                    features["avg_resource_views"]
                )

            if features["avg_forum_activity"] < 1:
                factors["Forum Activity"] = (
                    features["avg_forum_activity"]
                )

            if features["avg_time_spent_minutes"] < 40:
                factors["LMS Time Spent"] = (
                    features["avg_time_spent_minutes"]
                )

        if not factors:
            return "No significant factor", 0

        # Select the factor with the largest relative deviation
        if risk_area == "Attendance":
            primary_factor = min(
                factors,
                key=lambda x: factors[x]
            )

        elif risk_area == "Assignment":
            primary_factor = min(
                factors,
                key=lambda x: factors[x]
            )

        elif risk_area == "Performance":
            primary_factor = min(
                factors,
                key=lambda x: factors[x]
            )

        else:
            primary_factor = min(
                factors,
                key=lambda x: factors[x]
            )

        return primary_factor, factors[primary_factor]


    primary_factor, factor_value = get_primary_factor(
        features,
        primary_risk_area
    )

    print("Primary Factor:", primary_factor)
    print("Factor Value:", factor_value)
    # ==========================================
    # GENERATE RECOMMENDATION
    # ==========================================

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


    recommendation = generate_recommendation(
        risk_level,
        primary_risk_area
    )

    print("Recommendation:", recommendation)
        # ==========================================
    # SUPPORT PRIORITY
    # ==========================================

    if risk_level == "High":
        support_priority = "Immediate"
    elif risk_level == "Medium":
        support_priority = "Monitor"
    else:
        support_priority = "Routine"

    print("Support Priority:", support_priority)
    print("\nSaving prediction to MySQL...")
    print("--------------------------------")

    connection = get_db_connection()
    cursor = connection.cursor()

    try:

        # Remove the existing current prediction
        # for this student only.
        cursor.execute(
            """
            DELETE FROM predictions
            WHERE student_id = %s
            """,
            (student_id,)
        )


        # Save the new prediction
        cursor.execute(
            """
            INSERT INTO predictions
            (
                student_id,
                prediction_date,
                model_name,
                risk_level,
                risk_probability,
                primary_risk_area,
                recommendation
            )
            VALUES
            (
                %s,
                CURDATE(),
                %s,
                %s,
                %s,
                %s,
                %s
            )
            """,
            (
                student_id,
                "Random Forest",
                risk_level,
                risk_probability,
                primary_risk_area,
                recommendation
            )
        )


        connection.commit()

        print("Prediction saved successfully!")


    except Exception as error:

        connection.rollback()

        print("Error while saving prediction:")
        print(error)

        raise


    finally:

        cursor.close()
        connection.close()