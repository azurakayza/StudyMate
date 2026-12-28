
import os
import sqlite3
import calendar

from datetime import date
from flask import Flask, render_template, request, redirect, url_for
from werkzeug.utils import secure_filename

app = Flask(__name__)

# ==========================================
# APPLICATION SETTINGS
# ==========================================

app.config["UPLOAD_FOLDER"] = os.path.join(
    "static", "uploads"
)

app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_db_connection():
    conn = sqlite3.connect("studymate.db")
    conn.row_factory = sqlite3.Row
    return conn


# ==========================================
# INITIALIZE DATABASE
# ==========================================

def init_db():

    conn = get_db_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course TEXT NOT NULL,
            title TEXT NOT NULL,
            deadline TEXT NOT NULL,
            description TEXT,
            completed INTEGER DEFAULT 0,
            priority TEXT DEFAULT 'Medium'
        )
    """)

    columns = conn.execute(
        "PRAGMA table_info(tasks)"
    ).fetchall()

    column_names = [column["name"] for column in columns]

    if "priority" not in column_names:
        conn.execute("""
            ALTER TABLE tasks
            ADD COLUMN priority TEXT DEFAULT 'Medium'
        """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS schedules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course TEXT NOT NULL,
            day TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            room TEXT
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS profile (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            nim TEXT DEFAULT '',
            program_study TEXT DEFAULT '',
            photo TEXT DEFAULT ''
        )
    """)

    conn.execute("""
        INSERT OR IGNORE INTO profile
        (id, name, nim, program_study, photo)
        VALUES (1, 'Azura', '', 'Bisnis Digital', '')
    """)

    conn.commit()
    conn.close()


# ==========================================
# DASHBOARD
# ==========================================

@app.route("/")
def home():

    conn = get_db_connection()

    today = date.today().isoformat()

    total_tasks = conn.execute(
        "SELECT COUNT(*) FROM tasks"
    ).fetchone()[0]

    completed_tasks = conn.execute(
        "SELECT COUNT(*) FROM tasks WHERE completed = 1"
    ).fetchone()[0]

    pending_tasks = conn.execute(
        "SELECT COUNT(*) FROM tasks WHERE completed = 0"
    ).fetchone()[0]

    recent_tasks = conn.execute("""
        SELECT * FROM tasks
        ORDER BY deadline
        LIMIT 5
    """).fetchall()

    recent_schedules = conn.execute("""
        SELECT * FROM schedules
        ORDER BY
            CASE day
                WHEN 'Senin' THEN 1
                WHEN 'Selasa' THEN 2
                WHEN 'Rabu' THEN 3
                WHEN 'Kamis' THEN 4
                WHEN 'Jumat' THEN 5
                WHEN 'Sabtu' THEN 6
                WHEN 'Minggu' THEN 7
            END,
            start_time
        LIMIT 5
    """).fetchall()

    overdue_tasks = conn.execute("""
        SELECT * FROM tasks
        WHERE completed = 0
        AND deadline < ?
        ORDER BY deadline
    """, (today,)).fetchall()

    today_tasks = conn.execute("""
        SELECT * FROM tasks
        WHERE completed = 0
        AND deadline = ?
        ORDER BY deadline
    """, (today,)).fetchall()

    upcoming_tasks = conn.execute("""
        SELECT * FROM tasks
        WHERE completed = 0
        AND deadline > ?
        ORDER BY deadline
    """, (today,)).fetchall()

    profile = conn.execute(
        "SELECT * FROM profile WHERE id = 1"
    ).fetchone()

    conn.close()

    if total_tasks > 0:
        progress_percentage = round(
            (completed_tasks / total_tasks) * 100
        )
    else:
        progress_percentage = 0

    return render_template(
        "dashboard.html",
        total_tasks=total_tasks,
        completed_tasks=completed_tasks,
        pending_tasks=pending_tasks,
        recent_tasks=recent_tasks,
        recent_schedules=recent_schedules,
        overdue_tasks=overdue_tasks,
        today_tasks=today_tasks,
        upcoming_tasks=upcoming_tasks,
        progress=progress_percentage,
        progress_percentage=progress_percentage,
        profile=profile
    )


# ==========================================
# PROFILE
# ==========================================

@app.route("/profile", methods=["GET", "POST"])
def profile_page():

    conn = get_db_connection()

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        nim = request.form.get("nim", "").strip()
        program_study = request.form.get(
            "program_study", ""
        ).strip()

        if not name:
            profile = conn.execute(
                "SELECT * FROM profile WHERE id = 1"
            ).fetchone()

            conn.close()

            return render_template(
                "profile.html",
                profile=profile,
                error="Nama pengguna tidak boleh kosong."
            )

        current_profile = conn.execute(
            "SELECT * FROM profile WHERE id = 1"
        ).fetchone()

        photo = current_profile["photo"]

        uploaded_file = request.files.get("photo")

        if uploaded_file and uploaded_file.filename:

            if allowed_file(uploaded_file.filename):

                filename = secure_filename(
                    uploaded_file.filename
                )

                extension = filename.rsplit(".", 1)[1].lower()

                new_filename = "profile_azura." + extension

                photo_path = os.path.join(
                    app.config["UPLOAD_FOLDER"],
                    new_filename
                )

                uploaded_file.save(photo_path)

                photo = new_filename

            else:
                conn.close()

                return render_template(
                    "profile.html",
                    profile=current_profile,
                    error="Format foto harus PNG, JPG, JPEG, atau WEBP."
                )

        conn.execute("""
            UPDATE profile
            SET name = ?,
                nim = ?,
                program_study = ?,
                photo = ?
            WHERE id = 1
        """, (
            name,
            nim,
            program_study,
            photo
        ))

        conn.commit()
        conn.close()

        return redirect(url_for("profile_page"))

    profile = conn.execute(
        "SELECT * FROM profile WHERE id = 1"
    ).fetchone()

    conn.close()

    return render_template(
        "profile.html",
        profile=profile
    )


# ==========================================
# FOCUS TIMER
# ==========================================

@app.route("/focus-timer")
def focus_timer():

    return render_template("focus_timer.html")


# ==========================================
# ACADEMIC CALENDAR
# ==========================================

@app.route("/calendar")
def academic_calendar():

    today = date.today()

    try:
        year = int(request.args.get("year", today.year))
        month = int(request.args.get("month", today.month))

        if month < 1 or month > 12:
            raise ValueError

        if year < 1900 or year > 9999:
            raise ValueError

    except (ValueError, TypeError):
        year = today.year
        month = today.month

    calendar_data = calendar.Calendar(firstweekday=0)

    weeks = calendar_data.monthdayscalendar(year, month)

    first_day = date(year, month, 1)

    last_day_number = calendar.monthrange(year, month)[1]

    last_day = date(year, month, last_day_number)

    conn = get_db_connection()

    tasks = conn.execute("""
        SELECT * FROM tasks
        WHERE deadline >= ?
        AND deadline <= ?
        ORDER BY deadline
    """, (
        first_day.isoformat(),
        last_day.isoformat()
    )).fetchall()

    conn.close()

    tasks_by_date = {}

    for task in tasks:

        deadline_date = date.fromisoformat(task["deadline"])

        day_number = deadline_date.day

        if day_number not in tasks_by_date:
            tasks_by_date[day_number] = []

        tasks_by_date[day_number].append(task)

    if month == 1:
        previous_month = 12
        previous_year = year - 1
    else:
        previous_month = month - 1
        previous_year = year

    if month == 12:
        next_month = 1
        next_year = year + 1
    else:
        next_month = month + 1
        next_year = year

    return render_template(
        "calendar.html",
        year=year,
        month=month,
        month_name=calendar.month_name[month],
        weeks=weeks,
        tasks_by_date=tasks_by_date,
        today=today.isoformat(),
        previous_month=previous_month,
        previous_year=previous_year,
        next_month=next_month,
        next_year=next_year
    )


# ==========================================
# MY TASKS
# ==========================================

@app.route("/tasks")
def tasks():

    search = request.args.get("search", "").strip()
    priority_filter = request.args.get("priority", "")
    status_filter = request.args.get("status", "")

    conn = get_db_connection()

    query = "SELECT * FROM tasks WHERE 1=1"
    params = []

    if search:
        query += " AND (title LIKE ? OR course LIKE ?)"
        params.extend([
            f"%{search}%",
            f"%{search}%"
        ])

    if priority_filter in ["High", "Medium", "Low"]:
        query += " AND priority = ?"
        params.append(priority_filter)

    if status_filter == "completed":
        query += " AND completed = 1"

    elif status_filter == "pending":
        query += " AND completed = 0"

    query += " ORDER BY deadline"

    task_list = conn.execute(
        query,
        params
    ).fetchall()

    conn.close()

    return render_template(
        "tasks.html",
        tasks=task_list,
        search=search,
        priority_filter=priority_filter,
        status_filter=status_filter
    )


# ==========================================
# ADD TASK
# ==========================================

@app.route("/add_task", methods=["POST"])
def add_task():

    course = request.form["course"]
    title = request.form["title"]
    deadline = request.form["deadline"]
    description = request.form["description"]

    priority = request.form.get("priority", "Medium")

    if priority not in ["High", "Medium", "Low"]:
        priority = "Medium"

    conn = get_db_connection()

    conn.execute("""
        INSERT INTO tasks
        (course, title, deadline, description, priority)
        VALUES (?, ?, ?, ?, ?)
    """, (
        course,
        title,
        deadline,
        description,
        priority
    ))

    conn.commit()
    conn.close()

    return redirect(url_for("tasks"))


# ==========================================
# EDIT TASK
# ==========================================

@app.route("/edit/<int:task_id>")
def edit_task(task_id):

    conn = get_db_connection()

    task = conn.execute(
        "SELECT * FROM tasks WHERE id = ?",
        (task_id,)
    ).fetchone()

    conn.close()

    if task is None:
        return "Task tidak ditemukan", 404

    return render_template(
        "edit_task.html",
        task=task
    )


# ==========================================
# UPDATE TASK
# ==========================================

@app.route("/update_task/<int:task_id>", methods=["POST"])
def update_task(task_id):

    course = request.form["course"]
    title = request.form["title"]
    deadline = request.form["deadline"]
    description = request.form["description"]

    priority = request.form.get("priority", "Medium")

    if priority not in ["High", "Medium", "Low"]:
        priority = "Medium"

    conn = get_db_connection()

    conn.execute("""
        UPDATE tasks
        SET course = ?,
            title = ?,
            deadline = ?,
            description = ?,
            priority = ?
        WHERE id = ?
    """, (
        course,
        title,
        deadline,
        description,
        priority,
        task_id
    ))

    conn.commit()
    conn.close()

    return redirect(url_for("tasks"))


# ==========================================
# COMPLETE TASK
# ==========================================

@app.route("/complete/<int:task_id>")
def complete_task(task_id):

    conn = get_db_connection()

    conn.execute("""
        UPDATE tasks
        SET completed = 1
        WHERE id = ?
    """, (task_id,))

    conn.commit()
    conn.close()

    return redirect(url_for("tasks"))


# ==========================================
# DELETE TASK
# ==========================================

@app.route("/delete/<int:task_id>")
def delete_task(task_id):

    conn = get_db_connection()

    conn.execute(
        "DELETE FROM tasks WHERE id = ?",
        (task_id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("tasks"))


# ==========================================
# SCHEDULE
# ==========================================

@app.route("/schedule")
def schedule():

    conn = get_db_connection()

    schedule_list = conn.execute("""
        SELECT * FROM schedules
        ORDER BY
            CASE day
                WHEN 'Senin' THEN 1
                WHEN 'Selasa' THEN 2
                WHEN 'Rabu' THEN 3
                WHEN 'Kamis' THEN 4
                WHEN 'Jumat' THEN 5
                WHEN 'Sabtu' THEN 6
                WHEN 'Minggu' THEN 7
            END,
            start_time
    """).fetchall()

    conn.close()

    return render_template(
        "schedule.html",
        schedules=schedule_list
    )


# ==========================================
# ADD SCHEDULE
# ==========================================

@app.route("/add_schedule", methods=["POST"])
def add_schedule():

    course = request.form["course"]
    day = request.form["day"]
    start_time = request.form["start_time"]
    end_time = request.form["end_time"]
    room = request.form["room"]

    conn = get_db_connection()

    conn.execute("""
        INSERT INTO schedules
        (course, day, start_time, end_time, room)
        VALUES (?, ?, ?, ?, ?)
    """, (
        course,
        day,
        start_time,
        end_time,
        room
    ))

    conn.commit()
    conn.close()

    return redirect(url_for("schedule"))


# ==========================================
# DELETE SCHEDULE
# ==========================================

@app.route("/delete_schedule/<int:schedule_id>")
def delete_schedule(schedule_id):

    conn = get_db_connection()

    conn.execute(
        "DELETE FROM schedules WHERE id = ?",
        (schedule_id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("schedule"))


# ==========================================
# STUDY PROGRESS
# ==========================================

@app.route("/progress")
def progress():

    conn = get_db_connection()

    total_tasks = conn.execute(
        "SELECT COUNT(*) FROM tasks"
    ).fetchone()[0]

    completed_tasks = conn.execute(
        "SELECT COUNT(*) FROM tasks WHERE completed = 1"
    ).fetchone()[0]

    pending_tasks = conn.execute(
        "SELECT COUNT(*) FROM tasks WHERE completed = 0"
    ).fetchone()[0]

    conn.close()

    if total_tasks > 0:
        progress_percentage = round(
            (completed_tasks / total_tasks) * 100
        )
    else:
        progress_percentage = 0

    return render_template(
        "progress.html",
        total_tasks=total_tasks,
        completed_tasks=completed_tasks,
        pending_tasks=pending_tasks,
        progress=progress_percentage
    )


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    init_db()

    app.run(debug=True)
