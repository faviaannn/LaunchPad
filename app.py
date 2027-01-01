
from flask import (
    Flask, render_template, request, redirect,
    url_for, jsonify, Response, session, flash, send_file
)
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

import uuid
import secrets
import hmac
import sqlite3
import csv
import os
import re
from io import StringIO, BytesIO
from urllib.parse import urlsplit
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, HRFlowable
)


# =====================================
# APPLICATION SETTINGS
# =====================================

app = Flask(__name__)

# Production must use a private secret supplied through the hosting environment.
SECRET_KEY = os.environ.get("SECRET_KEY")
IS_PRODUCTION = bool(os.environ.get("RENDER")) or bool(os.environ.get("DATABASE_URL"))

if IS_PRODUCTION and not SECRET_KEY:
    raise RuntimeError(
        "SECRET_KEY is missing. Set a strong, private SECRET_KEY environment "
        "variable before starting LaunchPad in production."
    )

app.secret_key = SECRET_KEY or "launchpad-local-development-only-key"

# Harden the browser session cookie.
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=IS_PRODUCTION
)


@app.before_request
def redirect_legacy_render_service():
    """
    Send visitors from the older Render URL to the database-backed primary URL.

    Set CANONICAL_URL only on the legacy Render service. The primary service
    leaves it unset and continues serving requests normally.
    """
    canonical_url = os.environ.get("CANONICAL_URL", "").strip().rstrip("/")
    if not canonical_url:
        return None

    parsed_url = urlsplit(canonical_url)
    if parsed_url.scheme != "https" or not parsed_url.netloc:
        app.logger.error("CANONICAL_URL must be a valid HTTPS URL.")
        return None

    if request.host.lower() == parsed_url.netloc.lower():
        return None

    return redirect(
        f"{canonical_url}{request.full_path}",
        code=308
    )


@app.before_request
def protect_post_requests():
    """Reject POST requests without a valid session-bound CSRF token."""
    if request.method != "POST":
        return None

    expected_token = session.get("_csrf_token")
    submitted_token = (
        request.form.get("csrf_token")
        or request.headers.get("X-CSRFToken")
    )

    if (
        not expected_token
        or not submitted_token
        or not hmac.compare_digest(expected_token, submitted_token)
    ):
        return "Invalid or missing security token. Refresh the page and try again.", 400

    return None


@app.context_processor
def inject_csrf_token():
    """Make a CSRF token available to every rendered template."""
    if "_csrf_token" not in session:
        session["_csrf_token"] = secrets.token_urlsafe(32)

    return {"csrf_token": session["_csrf_token"]}


DB_NAME = os.path.join(app.root_path, "launchpad.db")

UPLOAD_FOLDER = os.path.join(app.root_path, "uploads")
ALLOWED_RESUME_EXTENSIONS = {"pdf", "docx"}

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024


# =====================================
# DATABASE CONNECTION WRAPPERS
# =====================================

class SQLiteConnection:

    def __init__(self, connection):
        self.connection = connection
        self.is_postgres = False

    def execute(self, query, params=()):
        return self.connection.execute(query, params)

    def commit(self):
        self.connection.commit()

    def rollback(self):
        self.connection.rollback()

    def close(self):
        self.connection.close()


class PostgresConnection:

    def __init__(self, connection):
        self.connection = connection
        self.is_postgres = True

    def execute(self, query, params=()):
        query = query.replace("?", "%s")
        return self.connection.execute(query, params)

    def commit(self):
        self.connection.commit()

    def rollback(self):
        self.connection.rollback()

    def close(self):
        self.connection.close()


def get_db():
    database_url = os.environ.get("DATABASE_URL")

    if database_url:
        import psycopg
        from psycopg.rows import dict_row

        connection = psycopg.connect(
            database_url,
            row_factory=dict_row
        )

        return PostgresConnection(connection)

    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row

    return conn
# =====================================
# DATABASE SETUP AND MIGRATION
# =====================================


def create_table():

    conn = get_db()

    is_postgres = isinstance(conn, PostgresConnection)

    # Match foreign-key column types with the users table.
    user_id_type = "BIGINT" if is_postgres else "INTEGER"

    if is_postgres:

        # PostgreSQL table definitions.
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id BIGSERIAL PRIMARY KEY,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                id BIGSERIAL PRIMARY KEY,
                company TEXT NOT NULL,
                role TEXT NOT NULL,
                status TEXT NOT NULL,
                applied_date TEXT NOT NULL,
                user_id BIGINT
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS skills (
                id BIGSERIAL PRIMARY KEY,
                name TEXT NOT NULL,
                level TEXT NOT NULL,
                user_id BIGINT
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS interview_scores (
                id BIGSERIAL PRIMARY KEY,
                score INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                user_id BIGINT
            )
        """)

    else:

        # SQLite table definitions.
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company TEXT NOT NULL,
                role TEXT NOT NULL,
                status TEXT NOT NULL,
                applied_date TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS skills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                level TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS interview_scores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                score INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

    # Legacy profile table.
    conn.execute("""
        CREATE TABLE IF NOT EXISTS student_profile (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            full_name TEXT DEFAULT '',
            college TEXT DEFAULT '',
            course TEXT DEFAULT '',
            graduation_year TEXT DEFAULT '',
            career_goal TEXT DEFAULT ''
        )
    """)

    conn.execute("""
        INSERT INTO student_profile
        (id, full_name, college, course, graduation_year, career_goal)
        VALUES (1, '', '', '', '', '')
        ON CONFLICT(id) DO NOTHING
    """)

    # Add ownership columns to older databases.
    if is_postgres:

        for table in ("applications", "skills", "interview_scores"):
            conn.execute(
                f"ALTER TABLE {table} "
                "ADD COLUMN IF NOT EXISTS user_id BIGINT"
            )

    else:

        for table in ("applications", "skills", "interview_scores"):

            columns = [
                row["name"]
                for row in conn.execute(
                    f"PRAGMA table_info({table})"
                ).fetchall()
            ]

            if "user_id" not in columns:
                conn.execute(
                    f"ALTER TABLE {table} ADD COLUMN user_id INTEGER"
                )

    # Separate profile for every account.
    conn.execute(f"""
        CREATE TABLE IF NOT EXISTS student_profiles (
            user_id {user_id_type} PRIMARY KEY,
            full_name TEXT DEFAULT '',
            college TEXT DEFAULT '',
            course TEXT DEFAULT '',
            graduation_year TEXT DEFAULT '',
            career_goal TEXT DEFAULT '',
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    # Uploaded resume information.
    conn.execute(f"""
        CREATE TABLE IF NOT EXISTS uploaded_resumes (
            user_id {user_id_type} PRIMARY KEY,
            original_filename TEXT NOT NULL,
            stored_filename TEXT NOT NULL,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    # Store uploaded resume bytes in the database so they survive host redeploys.
    if is_postgres:
        conn.execute(
            "ALTER TABLE uploaded_resumes "
            "ADD COLUMN IF NOT EXISTS file_data BYTEA"
        )
    else:
        resume_columns = [
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(uploaded_resumes)"
            ).fetchall()
        ]
        if "file_data" not in resume_columns:
            conn.execute(
                "ALTER TABLE uploaded_resumes ADD COLUMN file_data BLOB"
            )

    # Database indexes.
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_applications_user
        ON applications(user_id)
    """)

    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_skills_user
        ON skills(user_id)
    """)

    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_scores_user
        ON interview_scores(user_id)
    """)

    conn.commit()
    conn.close()


# =====================================
# LOGIN PROTECTION
# =====================================

def login_required(route_function):

    @wraps(route_function)
    def decorated_function(*args, **kwargs):

        if "user_id" not in session:
            flash("Please log in to continue.", "error")
            return redirect(url_for("login"))

        return route_function(*args, **kwargs)

    return decorated_function


# =====================================
# REGISTER
# =====================================

@app.route("/register", methods=["GET", "POST"])

def register():

    if "user_id" in session:
        return redirect(url_for("home"))

    if request.method == "POST":

        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not full_name or not email or not password:
            flash("Please complete all required fields.", "error")
            return render_template("register.html")

        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
            flash("Please enter a valid email address.", "error")
            return render_template("register.html")

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
            return render_template("register.html")

        if password != confirm_password:
            flash("Your passwords do not match.", "error")
            return render_template("register.html")

        conn = get_db()

        try:
            existing_user = conn.execute(
                "SELECT id FROM users WHERE email = ?",
                (email,)
            ).fetchone()

            if existing_user:
                flash("An account with this email already exists.", "error")
                return render_template("register.html")

            password_hash = generate_password_hash(password)

            conn.execute("""
                INSERT INTO users (full_name, email, password_hash)
                VALUES (?, ?, ?)
            """, (full_name, email, password_hash))

            user = conn.execute(
                "SELECT id FROM users WHERE email = ?",
                (email,)
            ).fetchone()

            user_id = user["id"]

            user_count = conn.execute(
                "SELECT COUNT(*) AS total FROM users"
            ).fetchone()["total"]

            if user_count == 1:

                conn.execute("""
                    UPDATE applications
                    SET user_id = ?
                    WHERE user_id IS NULL
                """, (user_id,))

                conn.execute("""
                    UPDATE skills
                    SET user_id = ?
                    WHERE user_id IS NULL
                """, (user_id,))

                conn.execute("""
                    UPDATE interview_scores
                    SET user_id = ?
                    WHERE user_id IS NULL
                """, (user_id,))

                old_profile = conn.execute("""
                    SELECT * FROM student_profile WHERE id = 1
                """).fetchone()

                conn.execute("""
                    INSERT INTO student_profiles
                    (user_id, full_name, college, course,
                     graduation_year, career_goal)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    user_id,
                    full_name or old_profile["full_name"],
                    old_profile["college"],
                    old_profile["course"],
                    old_profile["graduation_year"],
                    old_profile["career_goal"]
                ))

            else:

                conn.execute("""
                    INSERT INTO student_profiles
                    (user_id, full_name, college, course,
                     graduation_year, career_goal)
                    VALUES (?, ?, '', '', '', '')
                """, (user_id, full_name))

            conn.commit()

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()

        session.clear()
        session["user_id"] = user_id
        session["user_name"] = full_name

        flash("Your LaunchPad account has been created!", "success")
        return redirect(url_for("home"))

    return render_template("register.html")


# =====================================
# LOGIN
# =====================================

@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("home"))

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Please enter your email and password.", "error")
            return render_template("login.html")

        conn = get_db()

        try:
            user = conn.execute("""
                SELECT * FROM users WHERE email = ?
            """, (email,)).fetchone()

        finally:
            conn.close()

        if user and check_password_hash(
            user["password_hash"], password
        ):

            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["full_name"]

            flash("Welcome back to LaunchPad!", "success")
            return redirect(url_for("home"))

        flash("Incorrect email or password.", "error")

    return render_template("login.html")



# =====================================
# LOGOUT
# =====================================

@app.route("/logout", methods=["POST"])
@login_required
def logout():

    session.clear()

    flash("You have been logged out successfully.", "success")

    return redirect(url_for("login"))


# =====================================
# RESUME BUILDER PAGE
# =====================================

@app.route("/resume")
@login_required
def resume_builder():

    conn = get_db()

    uploaded_resume = conn.execute("""
        SELECT original_filename, uploaded_at
        FROM uploaded_resumes
        WHERE user_id = ?
    """, (session["user_id"],)).fetchone()

    conn.close()

    return render_template(
        "resume.html",
        uploaded_resume=uploaded_resume
    )


# =====================================
# RESUME UPLOAD
# =====================================

@app.route("/upload_resume", methods=["POST"])
@login_required
def upload_resume():

    uploaded_file = request.files.get("resume_file")

    if uploaded_file is None or not uploaded_file.filename:
        flash("Please choose a resume file first.", "error")
        return redirect(url_for("resume_builder"))

    original_filename = secure_filename(uploaded_file.filename)

    if not original_filename:
        flash("Please choose a valid filename.", "error")
        return redirect(url_for("resume_builder"))

    extension = (
        original_filename.rsplit(".", 1)[-1].lower()
        if "." in original_filename else ""
    )

    if extension not in ALLOWED_RESUME_EXTENSIONS:
        flash("Only PDF and DOCX files are allowed.", "error")
        return redirect(url_for("resume_builder"))

    # Store file bytes in PostgreSQL/SQLite rather than Render's ephemeral disk.
    file_data = uploaded_file.read()

    if not file_data:
        flash("The selected resume file is empty.", "error")
        return redirect(url_for("resume_builder"))

    stored_filename = (
        f"user_{session['user_id']}_{uuid.uuid4().hex}.{extension}"
    )

    conn = None

    try:

        conn = get_db()

        previous = conn.execute("""
            SELECT stored_filename
            FROM uploaded_resumes
            WHERE user_id = ?
        """, (session["user_id"],)).fetchone()

        conn.execute("""
            INSERT INTO uploaded_resumes
            (user_id, original_filename, stored_filename, uploaded_at, file_data)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP, ?)

            ON CONFLICT(user_id) DO UPDATE SET
                original_filename = excluded.original_filename,
                stored_filename = excluded.stored_filename,
                uploaded_at = CURRENT_TIMESTAMP,
                file_data = excluded.file_data
        """, (
            session["user_id"],
            original_filename,
            stored_filename,
            file_data
        ))

        conn.commit()

        # Remove a previous file from the legacy local-filesystem version.
        if previous:
            old_path = os.path.join(
                app.config["UPLOAD_FOLDER"],
                previous["stored_filename"]
            )
            if os.path.isfile(old_path):
                os.remove(old_path)

        flash("Resume uploaded successfully!", "success")

    except Exception:

        if conn:
            conn.rollback()

        app.logger.exception("Resume upload failed.")
        flash("Something went wrong while uploading your resume.", "error")

    finally:

        if conn:
            conn.close()

    return redirect(url_for("resume_builder"))


# =====================================
# DOWNLOAD UPLOADED RESUME
# =====================================

@app.route("/download_uploaded_resume")
@login_required
def download_uploaded_resume():

    conn = get_db()

    try:
        uploaded_resume = conn.execute("""
            SELECT original_filename, stored_filename, file_data
            FROM uploaded_resumes
            WHERE user_id = ?
        """, (session["user_id"],)).fetchone()
    finally:
        conn.close()

    if uploaded_resume is None:
        flash("You have not uploaded a resume yet.", "error")
        return redirect(url_for("resume_builder"))

    file_data = uploaded_resume["file_data"]

    if file_data is not None:
        return send_file(
            BytesIO(bytes(file_data)),
            as_attachment=True,
            download_name=uploaded_resume["original_filename"]
        )

    # Backward compatibility for older uploads still on local disk.
    file_path = os.path.join(
        app.config["UPLOAD_FOLDER"],
        uploaded_resume["stored_filename"]
    )

    if not os.path.isfile(file_path):
        flash(
            "Uploaded resume file could not be found. Please upload it again.",
            "error"
        )
        return redirect(url_for("resume_builder"))

    return send_file(
        file_path,
        as_attachment=True,
        download_name=uploaded_resume["original_filename"]
    )


# =====================================
# HOME / DASHBOARD
# =====================================

@app.route("/")
@login_required
def home():

    user_id = session["user_id"]

    conn = get_db()

    applications = conn.execute("""
        SELECT * FROM applications
        WHERE user_id = ?
        ORDER BY id DESC
    """, (user_id,)).fetchall()

    skills = conn.execute("""
        SELECT * FROM skills
        WHERE user_id = ?
        ORDER BY id DESC
    """, (user_id,)).fetchall()

    interview_history = conn.execute("""
        SELECT * FROM interview_scores
        WHERE user_id = ?
        ORDER BY id DESC
    """, (user_id,)).fetchall()

    profile = conn.execute("""
        SELECT * FROM student_profiles
        WHERE user_id = ?
    """, (user_id,)).fetchone()

    conn.close()

    interview_total_answers = len(interview_history)
    interview_total_score = sum(
        int(item["score"]) for item in interview_history
    )
    interview_average_score = (
        round(interview_total_score / interview_total_answers)
        if interview_total_answers else 0
    )

    recent_activity = applications[:5]

    total = len(applications)

    applied = sum(
        1 for item in applications
        if item["status"] == "Applied"
    )

    interviews = sum(
        1 for item in applications
        if item["status"] == "Interview"
    )

    selected = sum(
        1 for item in applications
        if item["status"] == "Selected"
    )

    rejected = sum(
        1 for item in applications
        if item["status"] == "Rejected"
    )

    selection_rate = (
        round((selected / total) * 100, 1) if total else 0
    )

    interview_rate = (
        round((interviews / total) * 100, 1) if total else 0
    )

    if total:

        applied_pct = round((applied / total) * 100, 1)
        interview_pct = round((interviews / total) * 100, 1)
        selected_pct = round((selected / total) * 100, 1)
        rejected_pct = round((rejected / total) * 100, 1)

    else:

        applied_pct = 0
        interview_pct = 0
        selected_pct = 0
        rejected_pct = 0

    chart_gradient = (
        f"conic-gradient("
        f"#789487 0% {applied_pct}%, "
        f"#c47755 {applied_pct}% {applied_pct + interview_pct}%, "
        f"#24483f {applied_pct + interview_pct}% "
        f"{applied_pct + interview_pct + selected_pct}%, "
        f"#d9d5cc {applied_pct + interview_pct + selected_pct}% 100%)"
    )

    level_scores = {
        "Beginner": 25,
        "Intermediate": 60,
        "Advanced": 90
    }

    skill_count = len(skills)

    overall_skill_score = (
        round(
            sum(
                level_scores.get(skill["level"], 0)
                for skill in skills
            ) / skill_count
        )
        if skill_count else 0
    )

    return render_template(
        "index.html",
        applications=applications,
        recent_activity=recent_activity,
        skills=skills,
        total=total,
        applied=applied,
        interviews=interviews,
        selected=selected,
        rejected=rejected,
        selection_rate=selection_rate,
        interview_rate=interview_rate,
        applied_pct=applied_pct,
        interview_pct=interview_pct,
        selected_pct=selected_pct,
        rejected_pct=rejected_pct,
        chart_gradient=chart_gradient,
        skill_count=skill_count,
        overall_skill_score=overall_skill_score,
        interview_history=interview_history,
        interview_total_answers=interview_total_answers,
        interview_total_score=interview_total_score,
        interview_average_score=interview_average_score,
        profile=profile
    )


# =====================================
# SAVE STUDENT PROFILE
# =====================================

@app.route("/save_profile", methods=["POST"])
@login_required
def save_profile():

    user_id = session["user_id"]

    full_name = request.form.get("full_name", "").strip()
    college = request.form.get("college", "").strip()
    course = request.form.get("course", "").strip()
    graduation_year = request.form.get("graduation_year", "").strip()
    career_goal = request.form.get("career_goal", "").strip()

    conn = get_db()

    conn.execute("""
        UPDATE student_profiles
        SET full_name = ?,
            college = ?,
            course = ?,
            graduation_year = ?,
            career_goal = ?
        WHERE user_id = ?
    """, (
        full_name, college, course,
        graduation_year, career_goal, user_id
    ))

    conn.execute("""
        UPDATE users SET full_name = ?
        WHERE id = ?
    """, (full_name, user_id))

    conn.commit()
    conn.close()

    session["user_name"] = full_name

    flash("Your profile has been updated.", "success")

    return redirect(url_for("home"))


# =====================================
# ADD APPLICATION
# =====================================

@app.route("/add", methods=["POST"])
@login_required
def add_application():

    user_id = session["user_id"]

    company = request.form.get("company", "").strip()
    role = request.form.get("role", "").strip()
    status = request.form.get("status", "")
    applied_date = request.form.get("applied_date", "")

    allowed_statuses = [
        "Applied", "Interview", "Selected", "Rejected"
    ]

    if company and role and applied_date and status in allowed_statuses:

        conn = get_db()

        conn.execute("""
            INSERT INTO applications
            (company, role, status, applied_date, user_id)
            VALUES (?, ?, ?, ?, ?)
        """, (company, role, status, applied_date, user_id))

        conn.commit()
        conn.close()

    return redirect(url_for("home"))


# =====================================
# EDIT APPLICATION
# =====================================

@app.route("/edit/<int:application_id>", methods=["GET", "POST"])
@login_required
def edit_application(application_id):

    user_id = session["user_id"]

    conn = get_db()

    application = conn.execute("""
        SELECT * FROM applications
        WHERE id = ? AND user_id = ?
    """, (application_id, user_id)).fetchone()

    if application is None:

        conn.close()
        flash("Application not found.", "error")

        return redirect(url_for("home"))

    if request.method == "POST":

        company = request.form.get("company", "").strip()
        role = request.form.get("role", "").strip()
        status = request.form.get("status", "")
        applied_date = request.form.get("applied_date", "")

        allowed_statuses = [
            "Applied", "Interview", "Selected", "Rejected"
        ]

        if company and role and applied_date and status in allowed_statuses:

            conn.execute("""
                UPDATE applications
                SET company = ?, role = ?, status = ?, applied_date = ?
                WHERE id = ? AND user_id = ?
            """, (
                company, role, status, applied_date,
                application_id, user_id
            ))

            conn.commit()
            conn.close()

            flash("Application updated successfully.", "success")

            return redirect(url_for("home"))

        flash("Please enter valid application details.", "error")

    conn.close()

    return render_template(
        "edit_application.html",
        application=application
    )


# =====================================
# DELETE APPLICATION
# =====================================

@app.route("/delete/<int:application_id>", methods=["POST"])
@login_required
def delete_application(application_id):

    conn = get_db()

    conn.execute("""
        DELETE FROM applications
        WHERE id = ? AND user_id = ?
    """, (application_id, session["user_id"]))

    conn.commit()
    conn.close()

    return redirect(url_for("home"))


# =====================================
# ADD SKILL
# =====================================

@app.route("/add_skill", methods=["POST"])
@login_required
def add_skill():

    name = request.form.get("name", "").strip()
    level = request.form.get("level", "")

    allowed_levels = [
        "Beginner", "Intermediate", "Advanced"
    ]

    if name and level in allowed_levels:

        conn = get_db()

        conn.execute("""
            INSERT INTO skills (name, level, user_id)
            VALUES (?, ?, ?)
        """, (name, level, session["user_id"]))

        conn.commit()
        conn.close()

    return redirect(url_for("home"))


# =====================================
# DELETE SKILL
# =====================================

@app.route("/delete_skill/<int:skill_id>", methods=["POST"])
@login_required
def delete_skill(skill_id):

    conn = get_db()

    conn.execute("""
        DELETE FROM skills
        WHERE id = ? AND user_id = ?
    """, (skill_id, session["user_id"]))

    conn.commit()
    conn.close()

    return redirect(url_for("home"))


# =====================================
# SAVE INTERVIEW SCORE
# =====================================

@app.route("/save_score", methods=["POST"])
@login_required
def save_score():

    data = request.get_json(silent=True)

    if not data or type(data.get("score")) is not int:
        return jsonify({"error": "Invalid score"}), 400

    score = data["score"]

    if score < 0 or score > 100:
        return jsonify({
            "error": "Score must be between 0 and 100"
        }), 400

    conn = get_db()

    conn.execute("""
        INSERT INTO interview_scores (score, user_id)
        VALUES (?, ?)
    """, (score, session["user_id"]))

    conn.commit()
    conn.close()

    return jsonify({
        "message": "Score saved successfully"
    })


# =====================================
# EXPORT APPLICATIONS TO CSV
# =====================================

@app.route("/export_applications")
@login_required
def export_applications():

    conn = get_db()

    applications = conn.execute("""
        SELECT company, role, status, applied_date
        FROM applications
        WHERE user_id = ?
        ORDER BY id DESC
    """, (session["user_id"],)).fetchall()

    conn.close()

    output = StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Company", "Job Role", "Status", "Date Applied"
    ])

    for application in applications:

        writer.writerow([
            application["company"],
            application["role"],
            application["status"],
            application["applied_date"]
        ])

    return Response(
        "\ufeff" + output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
            "attachment; filename=launchpad_applications.csv"
        }
    )


# =====================================
# RESUME BUILDER - GENERATE PDF
# =====================================

@app.route("/generate_resume", methods=["POST"])
@login_required
def generate_resume():

    data = {
        "full_name": request.form.get("full_name", "").strip(),
        "email": request.form.get("email", "").strip(),
        "phone": request.form.get("phone", "").strip(),
        "location": request.form.get("location", "").strip(),
        "summary": request.form.get("summary", "").strip(),
        "skills": request.form.get("skills", "").strip()
    }

    colleges = request.form.getlist("college[]")
    courses = request.form.getlist("course[]")
    graduation_years = request.form.getlist("graduation_year[]")

    project_names = request.form.getlist("project_name[]")
    project_descriptions = request.form.getlist("project_description[]")

    experience_roles = request.form.getlist("experience[]")
    company_names = request.form.getlist("company_name[]")
    experience_descriptions = request.form.getlist(
        "experience_description[]"
    )

    if not data["full_name"] or not data["email"]:
        return "Full name and email are required.", 400

    pdf_buffer = BytesIO()

    document = SimpleDocTemplate(
        pdf_buffer,
        pagesize=A4,
        rightMargin=50,
        leftMargin=50,
        topMargin=45,
        bottomMargin=45
    )

    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="ResumeName",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=25,
        leading=30,
        textColor=colors.HexColor("#24483f"),
        alignment=1,
        spaceAfter=10
    ))

    styles.add(ParagraphStyle(
        name="ResumeContact",
        parent=styles["Normal"],
        fontSize=9,
        leading=14,
        alignment=1,
        textColor=colors.HexColor("#68756d"),
        spaceAfter=18
    ))

    styles.add(ParagraphStyle(
        name="ResumeHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=16,
        textColor=colors.HexColor("#24483f"),
        spaceBefore=15,
        spaceAfter=6
    ))

    styles.add(ParagraphStyle(
        name="ResumeBody",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=14,
        textColor=colors.HexColor("#414b44"),
        spaceAfter=6
    ))

    styles.add(ParagraphStyle(
        name="ResumeEntryTitle",
        parent=styles["BodyText"],
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#24483f"),
        spaceBefore=5,
        spaceAfter=3
    ))

    story = []

    def safe_text(value):
        return escape(str(value)).replace("\n", "<br/>")

    def add_section(title):

        story.append(
            Paragraph(title.upper(), styles["ResumeHeading"])
        )

        story.append(HRFlowable(
            width="100%",
            thickness=1,
            color=colors.HexColor("#789487")
        ))

        story.append(Spacer(1, 7))

    # Personal header.
    story.append(Paragraph(
        safe_text(data["full_name"]),
        styles["ResumeName"]
    ))

    contact_details = [
        safe_text(item)
        for item in [
            data["email"], data["phone"], data["location"]
        ] if item
    ]

    story.append(Paragraph(
        " | ".join(contact_details),
        styles["ResumeContact"]
    ))

    story.append(HRFlowable(
        width="100%",
        thickness=2,
        color=colors.HexColor("#789487")
    ))

    story.append(Spacer(1, 12))

    # Professional summary.
    if data["summary"]:

        add_section("Professional Summary")

        story.append(Paragraph(
            safe_text(data["summary"]),
            styles["ResumeBody"]
        ))

    # Education.
    education_entries = []

    for college, course, year in zip(
        colleges, courses, graduation_years
    ):

        college = college.strip()
        course = course.strip()
        year = year.strip()

        if college or course or year:
            education_entries.append((college, course, year))

    if education_entries:

        add_section("Education")

        for college, course, year in education_entries:

            if college:
                story.append(Paragraph(
                    safe_text(college),
                    styles["ResumeEntryTitle"]
                ))

            details = " | ".join(
                safe_text(item)
                for item in [course, year] if item
            )

            if details:
                story.append(Paragraph(
                    details,
                    styles["ResumeBody"]
                ))

    # Skills.
    if data["skills"]:

        add_section("Skills")

        story.append(Paragraph(
            safe_text(data["skills"]),
            styles["ResumeBody"]
        ))

    # Projects.
    project_entries = []

    for name, description in zip(
        project_names, project_descriptions
    ):

        name = name.strip()
        description = description.strip()

        if name or description:
            project_entries.append((name, description))

    if project_entries:

        add_section("Projects")

        for name, description in project_entries:

            if name:
                story.append(Paragraph(
                    safe_text(name),
                    styles["ResumeEntryTitle"]
                ))

            if description:
                story.append(Paragraph(
                    safe_text(description),
                    styles["ResumeBody"]
                ))

    # Work experience.
    experience_entries = []

    for role, company, description in zip(
        experience_roles,
        company_names,
        experience_descriptions
    ):

        role = role.strip()
        company = company.strip()
        description = description.strip()

        if role or company or description:
            experience_entries.append(
                (role, company, description)
            )

    if experience_entries:

        add_section("Work Experience")

        for role, company, description in experience_entries:

            heading = " - ".join(
                safe_text(item)
                for item in [role, company] if item
            )

            if heading:
                story.append(Paragraph(
                    heading,
                    styles["ResumeEntryTitle"]
                ))

            if description:
                story.append(Paragraph(
                    safe_text(description),
                    styles["ResumeBody"]
                ))

    document.build(story)
    pdf_buffer.seek(0)

    safe_filename = "".join(
        character for character in data["full_name"]
        if character.isalnum() or character in (" ", "-", "_")
    ).strip().replace(" ", "_")

    safe_filename = safe_filename or "My"

    return Response(
        pdf_buffer.getvalue(),
        mimetype="application/pdf",
        headers={
            "Content-Disposition":
            f'attachment; filename="{safe_filename}_Resume.pdf"'
        }
    )


# =====================================
# FILE SIZE ERROR
# =====================================

@app.errorhandler(413)
def file_too_large(error):

    flash("Your file is too large. Maximum size is 5 MB.", "error")

    return redirect(url_for("resume_builder"))


# =====================================
# START APPLICATION
# =====================================

create_table()

if __name__ == "__main__":
    app.run(
        debug=os.environ.get("FLASK_DEBUG", "false").lower() == "true",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000))
    )
