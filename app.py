from flask import Flask, render_template, request, redirect, url_for
import sqlite3
import os

app = Flask(__name__)

DATABASE = os.path.join(os.path.dirname(__file__), "job_applications.db")

STATUSES = ["Applied", "Interview", "Selected", "Rejected"]


# DATABASE CONNECTION
def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


# CREATE AND UPDATE DATABASE
def create_table():
    conn = get_db_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL DEFAULT '',
            role TEXT NOT NULL DEFAULT '',
            location TEXT NOT NULL DEFAULT 'Not specified',
            status TEXT NOT NULL DEFAULT 'Applied',
            applied_date TEXT,
            notes TEXT,
            interview_date TEXT,
            follow_up_date TEXT
        )
    """)

    # Check existing database columns
    columns = {
        row["name"]
        for row in conn.execute(
            "PRAGMA table_info(applications)"
        ).fetchall()
    }

    # Add missing columns if required
    migrations = {
        "company": "TEXT NOT NULL DEFAULT ''",
        "role": "TEXT NOT NULL DEFAULT ''",
        "location": "TEXT NOT NULL DEFAULT 'Not specified'",
        "status": "TEXT NOT NULL DEFAULT 'Applied'",
        "applied_date": "TEXT",
        "notes": "TEXT",
        "interview_date": "TEXT",
        "follow_up_date": "TEXT"
    }

    for column, definition in migrations.items():
        if column not in columns:
            conn.execute(
                f"ALTER TABLE applications ADD COLUMN {column} {definition}"
            )

    conn.commit()
    conn.close()


# HOME PAGE
@app.route("/")
def index():
    conn = get_db_connection()

    search = request.args.get("search", "").strip()
    status_filter = request.args.get("status", "All")

    query = "SELECT * FROM applications WHERE 1=1"
    params = []

    if search:
        query += " AND (company LIKE ? OR role LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%"])

    if status_filter in STATUSES:
        query += " AND status = ?"
        params.append(status_filter)

    query += " ORDER BY id DESC"

    applications = conn.execute(query, params).fetchall()

    all_applications = conn.execute(
        "SELECT status FROM applications"
    ).fetchall()

    total = len(all_applications)
    interviews = sum(j["status"] == "Interview" for j in all_applications)
    selected = sum(j["status"] == "Selected" for j in all_applications)
    rejected = sum(j["status"] == "Rejected" for j in all_applications)

    conn.close()

    return render_template(
        "index.html",
        applications=applications,
        total=total,
        interviews=interviews,
        selected=selected,
        rejected=rejected,
        search=search,
        status_filter=status_filter
    )


# ADD APPLICATION
@app.route("/add", methods=["POST"])
def add_application():
    company = request.form.get("company", "").strip()
    role = request.form.get("role", "").strip()
    location = request.form.get("location", "").strip() or "Not specified"

    status = request.form.get("status", "Applied")
    applied_date = request.form.get("applied_date", "")
    notes = request.form.get("notes", "").strip()
    interview_date = request.form.get("interview_date", "")
    follow_up_date = request.form.get("follow_up_date", "")

    if not company or not role:
        return "Company name and job role are required.", 400

    if status not in STATUSES:
        return "Invalid application status.", 400

    conn = get_db_connection()

    conn.execute("""
        INSERT INTO applications
        (company, role, location, status, applied_date,
         notes, interview_date, follow_up_date)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        company, role, location, status, applied_date,
        notes, interview_date, follow_up_date
    ))

    conn.commit()
    conn.close()

    return redirect(url_for("index"))


# EDIT APPLICATION
@app.route("/edit/<int:job_id>", methods=["GET", "POST"])
def edit_application(job_id):
    conn = get_db_connection()

    if request.method == "POST":
        company = request.form.get("company", "").strip()
        role = request.form.get("role", "").strip()
        location = request.form.get("location", "").strip() or "Not specified"
        status = request.form.get("status", "Applied")

        applied_date = request.form.get("applied_date", "")
        notes = request.form.get("notes", "").strip()
        interview_date = request.form.get("interview_date", "")
        follow_up_date = request.form.get("follow_up_date", "")

        if not company or not role or status not in STATUSES:
            conn.close()
            return "Please enter valid application details.", 400

        conn.execute("""
            UPDATE applications
            SET company = ?, role = ?, location = ?, status = ?,
                applied_date = ?, notes = ?, interview_date = ?,
                follow_up_date = ?
            WHERE id = ?
        """, (
            company, role, location, status, applied_date,
            notes, interview_date, follow_up_date, job_id
        ))

        conn.commit()
        conn.close()

        return redirect(url_for("index"))

    job = conn.execute(
        "SELECT * FROM applications WHERE id = ?",
        (job_id,)
    ).fetchone()

    conn.close()

    if job is None:
        return "Application not found.", 404

    return render_template("edit.html", job=job, statuses=STATUSES)


# DELETE APPLICATION
@app.route("/delete/<int:job_id>", methods=["POST"])
def delete_application(job_id):
    conn = get_db_connection()

    conn.execute(
        "DELETE FROM applications WHERE id = ?",
        (job_id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("index"))


# RUN APPLICATION
if __name__ == "__main__":
    create_table()
    app.run(debug=True)