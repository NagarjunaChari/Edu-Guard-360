from flask import Flask, render_template, request, redirect, url_for, session

from database.db import get_db_connection

import pandas as pd

from datetime import date

import os


app = Flask(__name__)


# Secret key for Flask sessions
app.secret_key = os.environ.get("FLASK_SECRET_KEY")


@app.route("/", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        # Demo faculty credentials
        if username == "admin" and password == "admin123":

            session["faculty_logged_in"] = True
            session["faculty_username"] = username

            return redirect(url_for("dashboard"))

        else:

            return render_template(
                "login.html",
                error="Invalid username or password"
            )

    return render_template("login.html")


@app.route("/dashboard")
def dashboard():

    if not session.get("faculty_logged_in"):
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    # Total students
    cursor.execute("SELECT COUNT(*) AS total FROM students")
    total_students = cursor.fetchone()["total"]

    # Risk distribution
    cursor.execute("""
        SELECT risk_level, COUNT(*) AS count
        FROM predictions
        GROUP BY risk_level
    """)

    risk_rows = cursor.fetchall()

    risk_counts = {
        "Low": 0,
        "Medium": 0,
        "High": 0
    }

    total_risk = (
        risk_counts["Low"]
        + risk_counts["Medium"]
        + risk_counts["High"]
    )

    for row in risk_rows:
        if row["risk_level"] in risk_counts:
            risk_counts[row["risk_level"]] = row["count"]

    total_risk = (
        risk_counts["Low"]
        + risk_counts["Medium"]
        + risk_counts["High"]
    )

    if total_risk > 0:

        low_percentage = (
            risk_counts["Low"] / total_risk
        ) * 100

        medium_percentage = (
            risk_counts["Medium"] / total_risk
        ) * 100

        high_percentage = (
            risk_counts["High"] / total_risk
        ) * 100

    else:

        low_percentage = 0
        medium_percentage = 0
        high_percentage = 0

    # Risk area counts
    cursor.execute("""
        SELECT primary_risk_area, COUNT(*) AS count
        FROM predictions
        GROUP BY primary_risk_area
    """)

    risk_area_rows = cursor.fetchall()

    risk_area_counts = {
        "Performance": 0,
        "Engagement": 0,
        "Assignment": 0,
        "Attendance": 0
    }

    for row in risk_area_rows:

        if row["primary_risk_area"] in risk_area_counts:

            risk_area_counts[row["primary_risk_area"]] = row["count"]

    # Get high-risk students
    cursor.execute("""
        SELECT
            student_id,
            risk_level,
            primary_risk_area,
            recommendation
        FROM predictions
        WHERE risk_level = 'High'
        ORDER BY risk_probability DESC
        LIMIT 5
    """)

    high_risk_students = cursor.fetchall()

    # Load primary factor information
    recommendations_df = pd.read_csv(
        "data/student_recommendations.csv"
    )

    factor_lookup = recommendations_df.set_index("student_id")

    for student in high_risk_students:

        student_id = student["student_id"]

        if student_id in factor_lookup.index:

            recommendation_row = factor_lookup.loc[student_id]

            student["primary_factor"] = recommendation_row[
                "primary_factor"
            ]

            student["support_priority"] = recommendation_row[
                "support_priority"
            ]

        else:

            student["primary_factor"] = "Academic Performance"
            student["support_priority"] = "Immediate"

    cursor.close()
    connection.close()

    return render_template(
        "dashboard.html",

        total_students=total_students,

        low_risk=risk_counts["Low"],
        medium_risk=risk_counts["Medium"],
        high_risk=risk_counts["High"],

        performance_count=risk_area_counts["Performance"],
        engagement_count=risk_area_counts["Engagement"],
        assignment_count=risk_area_counts["Assignment"],
        attendance_count=risk_area_counts["Attendance"],

        low_percentage=low_percentage,
        medium_percentage=medium_percentage,
        high_percentage=high_percentage,

        high_risk_students=high_risk_students
    )
@app.route("/upload-data")
def upload_data():

    if not session.get("faculty_logged_in"):
        return redirect(url_for("login"))

    return render_template("upload_data.html")
# =========================================
# ADD ATTENDANCE DATA
# =========================================

@app.route("/upload-data/attendance", methods=["GET", "POST"])
def add_attendance():

    if not session.get("faculty_logged_in"):
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    # Get students for the dropdown
    cursor.execute("""
        SELECT student_id, name
        FROM students
        ORDER BY student_id
    """)

    students_list = cursor.fetchall()

    # -----------------------------------------
    # SAVE ATTENDANCE
    # -----------------------------------------

    if request.method == "POST":

        student_id = request.form["student_id"]
        record_date = request.form["record_date"]
        classes_held = int(request.form["classes_held"])
        classes_attended = int(request.form["classes_attended"])

        # Calculate attendance percentage
        if classes_held > 0:
            attendance_percentage = (
                classes_attended / classes_held
            ) * 100
        else:
            attendance_percentage = 0

        cursor.execute("""
            INSERT INTO attendance_records
            (
                student_id,
                record_date,
                classes_held,
                classes_attended,
                attendance_percentage
            )
            VALUES (%s, %s, %s, %s, %s)
        """, (
            student_id,
            record_date,
            classes_held,
            classes_attended,
            attendance_percentage
        ))

        connection.commit()

        cursor.close()
        connection.close()

        return redirect(
            url_for("add_attendance", success="1")
        )

    cursor.close()
    connection.close()

    success = request.args.get("success")

    return render_template(
        "add_attendance.html",
        students=students_list,
        success=success
    )
# =========================================
# ADD ASSIGNMENT DATA
# =========================================

@app.route("/upload-data/assignments", methods=["GET", "POST"])
def add_assignment():

    if not session.get("faculty_logged_in"):
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    # Get students for dropdown
    cursor.execute("""
        SELECT student_id, name
        FROM students
        ORDER BY student_id
    """)

    students_list = cursor.fetchall()

    # -----------------------------------------
    # SAVE ASSIGNMENT
    # -----------------------------------------

    if request.method == "POST":

        student_id = request.form["student_id"]
        subject_name = request.form["subject_name"]
        assignment_name = request.form["assignment_name"]
        assigned_date = request.form["assigned_date"]
        due_date = request.form["due_date"]

        submission_date = request.form.get("submission_date") or None

        max_score = float(request.form["max_score"])
        score_value=request.form.get("score")
        score = float(request.form["score"]) if score_value else None

        status = request.form["status"]

        cursor.execute("""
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
        """, (
            student_id,
            subject_name,
            assignment_name,
            assigned_date,
            due_date,
            submission_date,
            max_score,
            score,
            status
        ))

        connection.commit()

        cursor.close()
        connection.close()

        return redirect(
            url_for("add_assignment", success="1")
        )

    cursor.close()
    connection.close()

    success = request.args.get("success")

    return render_template(
        "add_assignment.html",
        students=students_list,
        success=success
    )
# =========================================
# ADD ASSESSMENT DATA
# =========================================

@app.route("/upload-data/assessments", methods=["GET", "POST"])
def add_assessment():

    if not session.get("faculty_logged_in"):
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    # Get students for dropdown
    cursor.execute("""
        SELECT student_id, name
        FROM students
        ORDER BY student_id
    """)

    students_list = cursor.fetchall()

    # -----------------------------------------
    # SAVE ASSESSMENT
    # -----------------------------------------

    if request.method == "POST":

        student_id = request.form["student_id"]
        subject_name = request.form["subject_name"]
        assessment_name = request.form["assessment_name"]
        assessment_type = request.form["assessment_type"]
        assessment_date = request.form["assessment_date"]

        max_score = float(request.form["max_score"])

        score_value = request.form.get("score")
        score = float(score_value) if score_value else None

        cursor.execute("""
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
        """, (
            student_id,
            subject_name,
            assessment_name,
            assessment_type,
            assessment_date,
            max_score,
            score
        ))

        connection.commit()

        cursor.close()
        connection.close()

        return redirect(
            url_for("add_assessment", success="1")
        )

    cursor.close()
    connection.close()

    success = request.args.get("success")

    return render_template(
        "add_assessment.html",
        students=students_list,
        success=success
    )
# =========================================
# ADD LMS ACTIVITY DATA
# =========================================

@app.route("/upload-data/lms", methods=["GET", "POST"])
def add_lms_activity():

    if not session.get("faculty_logged_in"):
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    # Get students for dropdown
    cursor.execute("""
        SELECT student_id, name
        FROM students
        ORDER BY student_id
    """)

    students_list = cursor.fetchall()

    # -----------------------------------------
    # SAVE LMS ACTIVITY
    # -----------------------------------------

    if request.method == "POST":

        student_id = request.form["student_id"]
        activity_date = request.form["activity_date"]

        login_count = int(request.form["login_count"])
        resource_views = int(request.form["resource_views"])
        forum_activity = int(request.form["forum_activity"])
        time_spent_minutes = int(request.form["time_spent_minutes"])

        cursor.execute("""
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
        """, (
            student_id,
            activity_date,
            login_count,
            resource_views,
            forum_activity,
            time_spent_minutes
        ))

        connection.commit()

        cursor.close()
        connection.close()

        return redirect(
            url_for("add_lms_activity", success="1")
        )

    cursor.close()
    connection.close()

    success = request.args.get("success")

    return render_template(
        "add_lms_activity.html",
        students=students_list,
        success=success
    )
@app.route("/students")
def students():

    if not session.get("faculty_logged_in"):
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            student_id,
            name,
            department,
            semester,
            previous_semester_percentage,
            previous_semester_cgpa
        FROM students
        ORDER BY student_id
    """)

    students_list = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "students.html",
        students=students_list
    )


@app.route("/students/<student_id>")
def student_profile(student_id):

    if not session.get("faculty_logged_in"):
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    # =========================================
    # 1. BASIC STUDENT INFORMATION
    # =========================================

    cursor.execute("""
        SELECT
            student_id,
            name,
            department,
            semester,
            previous_semester_percentage,
            previous_semester_cgpa
        FROM students
        WHERE student_id = %s
    """, (student_id,))

    student = cursor.fetchone()

    if not student:

        cursor.close()
        connection.close()

        return "Student not found", 404


    # =========================================
    # 2. ATTENDANCE
    # =========================================

    cursor.execute("""
        SELECT
            COALESCE(SUM(classes_held), 0) AS classes_held,
            COALESCE(SUM(classes_attended), 0) AS classes_attended,
            COALESCE(AVG(attendance_percentage), 0) AS attendance_percentage
        FROM attendance_records
        WHERE student_id = %s
    """, (student_id,))

    attendance = cursor.fetchone()


    # =========================================
    # 3. ASSIGNMENTS
    # =========================================

    cursor.execute("""
        SELECT
            COUNT(*) AS assignments_given,
            COALESCE(AVG(score), 0) AS average_score,
            COALESCE(
                SUM(
                    CASE
                        WHEN submission_date IS NOT NULL
                        THEN 1
                        ELSE 0
                    END
                ) * 100.0 / NULLIF(COUNT(*), 0),
                0
            ) AS submission_rate
        FROM assignments
        WHERE student_id = %s
    """, (student_id,))

    assignments = cursor.fetchone()


    # =========================================
    # 4. ASSESSMENTS
    # =========================================

    cursor.execute("""
        SELECT
            COUNT(*) AS assessment_count,
            COALESCE(
                AVG(
                    CASE
                        WHEN max_score > 0
                        THEN (score / max_score) * 100
                        ELSE NULL
                    END
                ),
                0
            ) AS assessment_percentage
        FROM assessments
        WHERE student_id = %s
    """, (student_id,))

    assessments = cursor.fetchone()


    # =========================================
    # 5. LMS ENGAGEMENT
    # =========================================

    cursor.execute("""
        SELECT
            COALESCE(AVG(login_count), 0) AS avg_login_count,
            COALESCE(AVG(resource_views), 0) AS avg_resource_views,
            COALESCE(AVG(forum_activity), 0) AS avg_forum_activity,
            COALESCE(AVG(time_spent_minutes), 0) AS avg_time_spent_minutes
        FROM lms_activity
        WHERE student_id = %s
    """, (student_id,))

    lms = cursor.fetchone()


    # =========================================
    # 6. LATEST AI PREDICTION
    # =========================================

    cursor.execute("""
        SELECT
            prediction_date,
            model_name,
            risk_level,
            risk_probability,
            primary_risk_area,
            recommendation
        FROM predictions
        WHERE student_id = %s
        ORDER BY prediction_date DESC, prediction_id DESC
        LIMIT 1
    """, (student_id,))

    prediction = cursor.fetchone()


    # =========================================
    # 7. INTERVENTION HISTORY
    # =========================================

    cursor.execute("""
        SELECT
            intervention_date,
            risk_area,
            intervention_type,
            notes,
            faculty,
            status
        FROM interventions
        WHERE student_id = %s
        ORDER BY intervention_date DESC, intervention_id DESC
    """, (student_id,))

    interventions = cursor.fetchall()


    cursor.close()
    connection.close()


    # =========================================
    # 8. PRIMARY FACTOR
    # =========================================

    primary_factor = "Not available"

    try:

        recommendations_df = pd.read_csv(
            "data/student_recommendations.csv"
        )

        student_recommendation = recommendations_df[
            recommendations_df["student_id"] == student_id
        ]

        if not student_recommendation.empty:

            primary_factor = str(
                student_recommendation.iloc[0]["primary_factor"]
            )

            # Convert technical ML feature names
            # into faculty-friendly display names.
            factor_names = {

                "mid1_average_percentage":
                    "Mid-1 Average Percentage",

                "previous_semester_percentage":
                    "Previous Semester Percentage",

                "previous_semester_cgpa":
                    "Previous Semester CGPA",

                "attendance_percentage":
                    "Attendance Percentage",

                "assignment_average_score":
                    "Assignment Average Score",

                "assignments_given":
                    "Assignments Given",

                "assignments_submitted":
                    "Assignments Submitted",

                "assignment_submission_rate":
                    "Assignment Submission Rate",

                "avg_login_count":
                    "Average Login Count",

                "avg_resource_views":
                    "Resource Views",

                "avg_forum_activity":
                    "Forum Activity",

                "avg_time_spent_minutes":
                    "Average Time Spent"
            }

            primary_factor = factor_names.get(
                primary_factor,
                primary_factor
            )

    except Exception:

        primary_factor = "Not available"


    # =========================================
    # 9. SEND DATA TO PROFILE PAGE
    # =========================================

    return render_template(
        "student_profile.html",

        student=student,

        attendance=attendance,

        assignments=assignments,

        assessments=assessments,

        lms=lms,

        prediction=prediction,

        interventions=interventions,

        primary_factor=primary_factor,

        current_date=date.today().isoformat()
    )
@app.route("/risk-analysis")
def risk_analysis():

    if not session.get("faculty_logged_in"):
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    # =========================================
    # RISK SUMMARY
    # =========================================

    cursor.execute("""
        SELECT
            risk_level,
            COUNT(*) AS count
        FROM predictions
        GROUP BY risk_level
    """)

    risk_rows = cursor.fetchall()

    risk_counts = {
        "Low": 0,
        "Medium": 0,
        "High": 0
    }

    for row in risk_rows:

        if row["risk_level"] in risk_counts:
            risk_counts[row["risk_level"]] = row["count"]


    # =========================================
    # STUDENT RISK DATA
    # =========================================

    cursor.execute("""
        SELECT
            p.student_id,
            s.name,
            s.department,
            s.semester,
            p.risk_level,
            p.risk_probability,
            p.primary_risk_area,
            p.recommendation
        FROM predictions p
        INNER JOIN students s
            ON p.student_id = s.student_id
        ORDER BY
            CASE p.risk_level
                WHEN 'High' THEN 1
                WHEN 'Medium' THEN 2
                WHEN 'Low' THEN 3
                ELSE 4
            END,
            p.risk_probability DESC
    """)

    students_risk = cursor.fetchall()


    # =========================================
    # PRIMARY FACTOR
    # =========================================

    recommendations_df = pd.read_csv(
        "data/student_recommendations.csv"
    )

    factor_lookup = recommendations_df.set_index("student_id")


    factor_names = {

        "mid1_average_percentage":
            "Mid-1 Average Percentage",

        "previous_semester_percentage":
            "Previous Semester Percentage",

        "previous_semester_cgpa":
            "Previous Semester CGPA",

        "attendance_percentage":
            "Attendance Percentage",

        "assignment_average_score":
            "Assignment Average Score",

        "assignments_given":
            "Assignments Given",

        "assignments_submitted":
            "Assignments Submitted",

        "assignment_submission_rate":
            "Assignment Submission Rate",

        "avg_login_count":
            "Average Login Count",

        "avg_resource_views":
            "Resource Views",

        "avg_forum_activity":
            "Forum Activity",

        "avg_time_spent_minutes":
            "Average Time Spent"
    }


    for student in students_risk:

        student_id = student["student_id"]

        if student_id in factor_lookup.index:

            primary_factor = str(
                factor_lookup.loc[
                    student_id,
                    "primary_factor"
                ]
            )

            student["primary_factor"] = factor_names.get(
                primary_factor,
                primary_factor
            )

        else:

            student["primary_factor"] = "Not available"


    cursor.close()
    connection.close()


    return render_template(
        "risk_analysis.html",

        risk_counts=risk_counts,

        students_risk=students_risk
    )
@app.route("/interventions")
def interventions():

    if not session.get("faculty_logged_in"):
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    # =========================================
    # MEDIUM + HIGH RISK STUDENTS
    # =========================================

    cursor.execute("""
        SELECT
            p.student_id,
            s.name,
            s.department,
            s.semester,
            p.risk_level,
            p.risk_probability,
            p.primary_risk_area,
            p.recommendation
        FROM predictions p
        INNER JOIN students s
            ON p.student_id = s.student_id
        WHERE p.risk_level IN ('Medium', 'High')
        ORDER BY
            CASE p.risk_level
                WHEN 'High' THEN 1
                WHEN 'Medium' THEN 2
                ELSE 3
            END,
            p.risk_probability DESC
    """)

    intervention_students = cursor.fetchall()

    # =========================================
    # PRIMARY FACTOR / SHAP INFORMATION
    # =========================================

    recommendations_df = pd.read_csv(
        "data/student_recommendations.csv"
    )

    factor_lookup = recommendations_df.set_index("student_id")

    factor_names = {

        "mid1_average_percentage":
            "Mid-1 Average Percentage",

        "previous_semester_percentage":
            "Previous Semester Percentage",

        "previous_semester_cgpa":
            "Previous Semester CGPA",

        "attendance_percentage":
            "Attendance Percentage",

        "assignment_average_score":
            "Assignment Average Score",

        "assignments_given":
            "Assignments Given",

        "assignments_submitted":
            "Assignments Submitted",

        "assignment_submission_rate":
            "Assignment Submission Rate",

        "avg_login_count":
            "Average Login Count",

        "avg_resource_views":
            "Resource Views",

        "avg_forum_activity":
            "Forum Activity",

        "avg_time_spent_minutes":
            "Average Time Spent"
    }

    for student in intervention_students:

        student_id = student["student_id"]

        if student_id in factor_lookup.index:

            primary_factor = str(
                factor_lookup.loc[
                    student_id,
                    "primary_factor"
                ]
            )

            student["primary_factor"] = factor_names.get(
                primary_factor,
                primary_factor
            )

            student["support_priority"] = str(
                factor_lookup.loc[
                    student_id,
                    "support_priority"
                ]
            )

        else:

            student["primary_factor"] = "Not available"
            student["support_priority"] = "Review"

    cursor.close()
    connection.close()

    return render_template(
        "interventions.html",
        intervention_students=intervention_students
    )
@app.route("/interventions/record", methods=["POST"])
def record_intervention():

    if not session.get("faculty_logged_in"):
        return redirect(url_for("login"))

    student_id = request.form["student_id"]
    risk_area = request.form["risk_area"]
    intervention_type = request.form["intervention_type"]
    intervention_date = request.form["intervention_date"]
    notes = request.form["notes"]
    faculty = request.form["faculty"]
    status = request.form["status"]

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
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
    """, (
        student_id,
        intervention_date,
        risk_area,
        intervention_type,
        notes,
        faculty,
        status
    ))

    connection.commit()

    cursor.close()
    connection.close()

    return redirect(
        url_for(
            "student_profile",
            student_id=student_id
        )
    )
@app.route("/progress-monitoring")
def progress_monitoring():

    if not session.get("faculty_logged_in"):
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    # =========================================================
    # GET STUDENTS WITH THEIR LATEST INTERVENTION
    # =========================================================

    cursor.execute("""
        SELECT
            i.student_id,
            s.name,
            p.risk_level,
            p.primary_risk_area,
            i.intervention_type,
            i.intervention_date

        FROM interventions i

        INNER JOIN students s
            ON i.student_id = s.student_id

        LEFT JOIN predictions p
            ON i.student_id = p.student_id

        WHERE i.intervention_date = (
            SELECT MAX(i2.intervention_date)
            FROM interventions i2
            WHERE i2.student_id = i.student_id
        )

        ORDER BY i.intervention_date DESC
    """)

    intervention_students = cursor.fetchall()

    progress_students = []

    # =========================================================
    # PROCESS EACH STUDENT
    # =========================================================

    for record in intervention_students:

        student_id = record["student_id"]
        intervention_date = record["intervention_date"]

        # =====================================================
        # ATTENDANCE BEFORE INTERVENTION
        # Last 30 days before intervention
        # =====================================================

        cursor.execute("""
            SELECT AVG(attendance_percentage) AS avg_attendance
            FROM attendance_records
            WHERE student_id = %s
              AND record_date < %s
              AND record_date >= DATE_SUB(%s, INTERVAL 30 DAY)
        """, (
            student_id,
            intervention_date,
            intervention_date
        ))

        before_attendance = cursor.fetchone()

        baseline_attendance = (
            before_attendance["avg_attendance"]
            if before_attendance["avg_attendance"] is not None
            else None
        )

        # =====================================================
        # ATTENDANCE AFTER INTERVENTION
        # Next 30 days
        # =====================================================

        cursor.execute("""
            SELECT AVG(attendance_percentage) AS avg_attendance
            FROM attendance_records
            WHERE student_id = %s
              AND record_date > %s
              AND record_date <= DATE_ADD(%s, INTERVAL 30 DAY)
        """, (
            student_id,
            intervention_date,
            intervention_date
        ))

        after_attendance = cursor.fetchone()

        followup_attendance = (
            after_attendance["avg_attendance"]
            if after_attendance["avg_attendance"] is not None
            else None
        )

        # =====================================================
        # ASSIGNMENT PERFORMANCE BEFORE
        # =====================================================

        cursor.execute("""
            SELECT
                AVG(
                    CASE
                        WHEN max_score > 0
                        THEN (score / max_score) * 100
                        ELSE NULL
                    END
                ) AS assignment_score,

                AVG(
                    CASE
                        WHEN status = 'Submitted'
                        THEN 100
                        ELSE 0
                    END
                ) AS submission_rate

            FROM assignments

            WHERE student_id = %s
              AND assigned_date < %s
              AND assigned_date >= DATE_SUB(%s, INTERVAL 30 DAY)
        """, (
            student_id,
            intervention_date,
            intervention_date
        ))

        before_assignment = cursor.fetchone()

        baseline_assignment_score = (
            before_assignment["assignment_score"]
            if before_assignment["assignment_score"] is not None
            else None
        )

        baseline_submission_rate = (
            before_assignment["submission_rate"]
            if before_assignment["submission_rate"] is not None
            else None
        )

        # =====================================================
        # ASSIGNMENT PERFORMANCE AFTER
        # =====================================================

        cursor.execute("""
            SELECT
                AVG(
                    CASE
                        WHEN max_score > 0
                        THEN (score / max_score) * 100
                        ELSE NULL
                    END
                ) AS assignment_score,

                AVG(
                    CASE
                        WHEN status = 'Submitted'
                        THEN 100
                        ELSE 0
                    END
                ) AS submission_rate

            FROM assignments

            WHERE student_id = %s
              AND assigned_date > %s
              AND assigned_date <= DATE_ADD(%s, INTERVAL 30 DAY)
        """, (
            student_id,
            intervention_date,
            intervention_date
        ))

        after_assignment = cursor.fetchone()

        followup_assignment_score = (
            after_assignment["assignment_score"]
            if after_assignment["assignment_score"] is not None
            else None
        )

        followup_submission_rate = (
            after_assignment["submission_rate"]
            if after_assignment["submission_rate"] is not None
            else None
        )

        # =====================================================
        # ASSESSMENT PERFORMANCE BEFORE
        # =====================================================

        cursor.execute("""
            SELECT
                AVG(
                    CASE
                        WHEN max_score > 0
                        THEN (score / max_score) * 100
                        ELSE NULL
                    END
                ) AS assessment_score

            FROM assessments

            WHERE student_id = %s
              AND assessment_date < %s
        """, (
            student_id,
            intervention_date
        ))

        before_assessment = cursor.fetchone()

        baseline_assessment = (
            before_assessment["assessment_score"]
            if before_assessment["assessment_score"] is not None
            else None
        )

        # =====================================================
        # ASSESSMENT PERFORMANCE AFTER
        # =====================================================

        cursor.execute("""
            SELECT
                AVG(
                    CASE
                        WHEN max_score > 0
                        THEN (score / max_score) * 100
                        ELSE NULL
                    END
                ) AS assessment_score

            FROM assessments

            WHERE student_id = %s
              AND assessment_date > %s
        """, (
            student_id,
            intervention_date
        ))

        after_assessment = cursor.fetchone()

        followup_assessment = (
            after_assessment["assessment_score"]
            if after_assessment["assessment_score"] is not None
            else None
        )

        # =====================================================
        # LMS ENGAGEMENT BEFORE
        # =====================================================

        cursor.execute("""
            SELECT
                AVG(login_count) AS login_count,
                AVG(resource_views) AS resource_views,
                AVG(forum_activity) AS forum_activity,
                AVG(time_spent_minutes) AS time_spent

            FROM lms_activity

            WHERE student_id = %s
              AND activity_date < %s
              AND activity_date >= DATE_SUB(%s, INTERVAL 30 DAY)
        """, (
            student_id,
            intervention_date,
            intervention_date
        ))

        before_lms = cursor.fetchone()

        # =====================================================
        # LMS ENGAGEMENT AFTER
        # =====================================================

        cursor.execute("""
            SELECT
                AVG(login_count) AS login_count,
                AVG(resource_views) AS resource_views,
                AVG(forum_activity) AS forum_activity,
                AVG(time_spent_minutes) AS time_spent

            FROM lms_activity

            WHERE student_id = %s
              AND activity_date > %s
              AND activity_date <= DATE_ADD(%s, INTERVAL 30 DAY)
        """, (
            student_id,
            intervention_date,
            intervention_date
        ))

        after_lms = cursor.fetchone()

        # =====================================================
        # DETERMINE WHETHER FOLLOW-UP DATA EXISTS
        # =====================================================

        has_followup_data = (
            followup_attendance is not None
            or followup_assignment_score is not None
            or followup_submission_rate is not None
            or followup_assessment is not None
            or after_lms["login_count"] is not None
            or after_lms["resource_views"] is not None
            or after_lms["forum_activity"] is not None
            or after_lms["time_spent"] is not None
        )

        # =====================================================
        # PERFORMANCE CHANGE
        # Assessment is the strongest academic indicator.
        # If no post-intervention assessment exists, use
        # assignment score as a fallback.
        # =====================================================

        performance_change = None

        if baseline_assessment is not None and followup_assessment is not None:

            performance_change = (
                followup_assessment - baseline_assessment
            )

        elif baseline_assignment_score is not None and followup_assignment_score is not None:

            performance_change = (
                followup_assignment_score - baseline_assignment_score
            )

        # =====================================================
        # ATTENDANCE STATUS
        # =====================================================

        attendance_change = None

        if baseline_attendance is not None and followup_attendance is not None:

            attendance_change = (
                followup_attendance - baseline_attendance
            )

            if attendance_change > 5:
                attendance_status = "Improved"

            elif attendance_change < -5:
                attendance_status = "Needs Attention"

            else:
                attendance_status = "Stable"

        else:
            attendance_status = "Follow-up Pending"

        # =====================================================
        # ASSIGNMENT STATUS
        # =====================================================

        assignment_change = None

        if (
            baseline_submission_rate is not None
            and followup_submission_rate is not None
        ):

            assignment_change = (
                followup_submission_rate
                - baseline_submission_rate
            )

            if assignment_change > 5:
                assignment_status = "Improved"

            elif assignment_change < -5:
                assignment_status = "Needs Attention"

            else:
                assignment_status = "Stable"

        else:
            assignment_status = "Follow-up Pending"

        # =====================================================
        # PERFORMANCE STATUS
        # =====================================================

        if performance_change is not None:

            if performance_change > 5:
                performance_status = "Improved"

            elif performance_change < -5:
                performance_status = "Needs Attention"

            else:
                performance_status = "Stable"

        else:
            performance_status = "Follow-up Pending"

        # =====================================================
        # OVERALL PROGRESS
        # =====================================================

        if not has_followup_data:

            overall_progress = "Follow-up Pending"

        else:

            positive_indicators = 0
            negative_indicators = 0

            if performance_status == "Improved":
                positive_indicators += 1

            elif performance_status == "Needs Attention":
                negative_indicators += 1

            if attendance_status == "Improved":
                positive_indicators += 1

            elif attendance_status == "Needs Attention":
                negative_indicators += 1

            if assignment_status == "Improved":
                positive_indicators += 1

            elif assignment_status == "Needs Attention":
                negative_indicators += 1

            if positive_indicators > negative_indicators:

                overall_progress = "Improved"

            elif negative_indicators > positive_indicators:

                overall_progress = "Needs Attention"

            else:

                overall_progress = "Stable"

        # =====================================================
        # STORE RESULT
        # =====================================================

        record["performance_change"] = performance_change
        record["performance_status"] = performance_status
        record["attendance_status"] = attendance_status
        record["assignment_status"] = assignment_status
        record["overall_progress"] = overall_progress
        record["has_followup_data"] = has_followup_data

        progress_students.append(record)

    cursor.close()
    connection.close()

    # =========================================================
    # SUMMARY COUNTS
    # =========================================================

    total_monitored = len(progress_students)

    improved_count = sum(
        1
        for student in progress_students
        if student["overall_progress"] == "Improved"
    )

    stable_count = sum(
        1
        for student in progress_students
        if student["overall_progress"] == "Stable"
    )

    attention_count = sum(
        1
        for student in progress_students
        if student["overall_progress"] == "Needs Attention"
    )

    pending_count = sum(
        1
        for student in progress_students
        if student["overall_progress"] == "Follow-up Pending"
    )

    return render_template(
        "progress_monitoring.html",
        progress_students=progress_students,
        total_monitored=total_monitored,
        improved_count=improved_count,
        stable_count=stable_count,
        attention_count=attention_count,
        pending_count=pending_count
    )
@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


if __name__ == "__main__":

    app.run(debug=True)