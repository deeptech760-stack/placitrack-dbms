"""PlaciTrack - placement tracker built as a DBMS mini project (1BCS303).

Flask + MySQL 8. Three portals: Admin, Teacher, Student.
Run:  python app.py   (expects MySQL from docker-compose.yml, seeded data)
"""
import math
import os
import secrets
from functools import wraps

import pymysql
from flask import (Flask, abort, flash, redirect, render_template, request,
                   session, url_for)
from markupsafe import Markup
from pymysql.cursors import DictCursor
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
# Set SECRET_KEY in the environment for persistent sessions; otherwise a
# fresh random key is used per process (safe default for a public repo).
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

DB = dict(
    host=os.environ.get("DB_HOST", "127.0.0.1"),
    port=int(os.environ.get("DB_PORT", "3307")),
    user=os.environ.get("DB_USER", "root"),
    password=os.environ.get("DB_PASSWORD", "placetrack_root"),
    database=os.environ.get("DB_NAME", "placetrack_db"),
    cursorclass=DictCursor,
    autocommit=True,
)

# Hosted free MySQL (Railway/TiDB on Render) requires TLS; local Docker does not.
# Demo-grade unverified context: the demo database holds no real secrets.
if os.environ.get("DB_SSL"):
    import ssl as _ssl
    DB["ssl"] = _ssl._create_unverified_context()

APP_STATUSES = ["applied", "shortlisted", "selected", "offered", "rejected"]
DRIVE_STATUSES = ["open", "closed", "completed"]


def db():
    return pymysql.connect(**DB)


def current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    conn = db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT user_id, name, email, role FROM app_user WHERE user_id=%s", (uid,))
            return cur.fetchone()
    finally:
        conn.close()


def role_required(role):
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            user = current_user()
            if not user:
                return redirect(url_for("login"))
            if user["role"] != role:
                abort(403)
            return view(user, *args, **kwargs)
        return wrapper
    return decorator


def flash_db_error(exc):
    msg = str(exc)
    if "Duplicate entry" in msg:
        flash("Record already exists: a value must be unique (see UNIQUE constraint).", "error")
    elif "below the drive minimum" in msg:
        flash("Not eligible: CGPA is below the drive minimum (rejected by trigger).", "error")
    elif "exceed the drive limit" in msg:
        flash("Not eligible: active backlogs exceed the drive limit (rejected by trigger).", "error")
    elif "not open for applications" in msg:
        flash("This drive is not open for applications (rejected by trigger).", "error")
    elif "foreign key constraint" in msg.lower():
        flash("Cannot do this: the record is referenced by other tables (foreign key).", "error")
    else:
        flash(f"Database error: {msg}", "error")


def call_procedure(cur, name, args):
    cur.callproc(name, args)
    rows = cur.fetchall()
    while cur.nextset():
        pass
    return rows


STAGE_DEFS = [
    ("Offered (placed)", "#2e7d32"),
    ("Selected", "#8e24aa"),
    ("Shortlisted", "#fb8c00"),
    ("Applied", "#1e88e5"),
    ("Rejected only", "#e53935"),
    ("No application", "#90a4ae"),
]
STAGE_ORDER = ["offered", "selected", "shortlisted", "applied", "rejected"]


def build_charts(cur, teacher_id=None):
    """Pie data for dashboards: placed vs unplaced students, and students by
    highest selection stage. teacher_id=None means all students (admin)."""
    where = "WHERE s.teacher_id=%s" if teacher_id is not None else ""
    params = (teacher_id,) if teacher_id is not None else ()
    cur.execute(f"SELECT COUNT(*) AS n FROM student s {where}", params)
    total = cur.fetchone()["n"]
    cur.execute(
        "SELECT COUNT(DISTINCT a.student_id) AS n FROM application a"
        " JOIN student s ON s.student_id=a.student_id"
        f" {'WHERE s.teacher_id=%s AND' if teacher_id is not None else 'WHERE'} a.status='offered'",
        params)
    placed = cur.fetchone()["n"]
    cur.execute(
        "SELECT s.student_id, a.status FROM student s"
        " LEFT JOIN application a ON a.student_id=s.student_id"
        f" {where} ORDER BY s.student_id", params)
    by_student = {}
    for row in cur.fetchall():
        by_student.setdefault(row["student_id"], set())
        if row["status"]:
            by_student[row["student_id"]].add(row["status"])
    counts = {label: 0 for label, _ in STAGE_DEFS}
    label_by_status = {"offered": "Offered (placed)", "selected": "Selected",
                       "shortlisted": "Shortlisted", "applied": "Applied",
                       "rejected": "Rejected only"}
    for statuses in by_student.values():
        stage = next((s for s in STAGE_ORDER if s in statuses), None)
        counts[label_by_status[stage] if stage else "No application"] += 1
    return {
        "total": total,
        "placed": placed,
        "placement": [("Placed", placed, "#2e7d32"),
                      ("Unplaced", total - placed, "#9e9e9e")],
        "stages": [(label, counts[label], color) for label, color in STAGE_DEFS],
    }


def pie_svg(data):
    """Render a pie chart as inline SVG from [(label, value, colour)]."""
    slices = [(label, value, color) for label, value, color in data if value > 0]
    total = sum(v for _, v, _ in slices)
    if total == 0:
        return Markup('<svg viewBox="0 0 220 220" width="220" height="220" role="img" '
                      'aria-label="No data"><circle cx="110" cy="110" r="95" fill="#cfd8dc"/>'
                      '<text x="110" y="115" text-anchor="middle" font-size="14">No data</text></svg>')
    if len(slices) == 1:
        label, _, color = slices[0]
        return Markup(f'<svg viewBox="0 0 220 220" width="220" height="220" role="img" '
                      f'aria-label="{label}"><circle cx="110" cy="110" r="95" fill="{color}"/>'
                      f'<text x="110" y="115" text-anchor="middle" font-size="16" '
                      f'font-weight="bold" fill="white">100%</text></svg>')
    cx = cy = 110
    r = 95
    parts = [f'<svg viewBox="0 0 220 220" width="220" height="220" role="img" aria-label="Pie chart">']
    angle = -math.pi / 2
    for label, value, color in slices:
        sweep = 2 * math.pi * value / total
        x1, y1 = cx + r * math.cos(angle), cy + r * math.sin(angle)
        angle += sweep
        x2, y2 = cx + r * math.cos(angle), cy + r * math.sin(angle)
        large = 1 if sweep > math.pi else 0
        parts.append(f'<path d="M {cx} {cy} L {x1:.1f} {y1:.1f} A {r} {r} 0 {large} 1 {x2:.1f} {y2:.1f} Z" '
                     f'fill="{color}" stroke="white" stroke-width="2"><title>{label}</title></path>')
        if value / total >= 0.07:
            mid = angle - sweep / 2
            tx, ty = cx + 0.62 * r * math.cos(mid), cy + 0.62 * r * math.sin(mid)
            parts.append(f'<text x="{tx:.0f}" y="{ty + 5:.0f}" text-anchor="middle" font-size="13" '
                         f'font-weight="bold" fill="white">{100 * value / total:.0f}%</text>')
    parts.append("</svg>")
    return Markup("".join(parts))


# ------------------------------------------------------------------- public

@app.route("/")
def home():
    conn = db()
    try:
        with conn.cursor() as cur:
            counts = {}
            for key, sql in {
                "teachers": "SELECT COUNT(*) n FROM teacher",
                "students": "SELECT COUNT(*) n FROM student",
                "companies": "SELECT COUNT(*) n FROM company",
                "open_drives": "SELECT COUNT(*) n FROM drive WHERE status='open'",
                "offers": "SELECT COUNT(*) n FROM application WHERE status='offered'",
            }.items():
                cur.execute(sql)
                counts[key] = cur.fetchone()["n"]
            cur.execute(
                "SELECT c.company_name, d.role_title, d.ctc_lpa, d.deadline"
                " FROM drive d JOIN company c ON c.company_id=d.company_id"
                " WHERE d.status='open' ORDER BY d.deadline LIMIT 8")
            drives = cur.fetchall()
    finally:
        conn.close()
    return render_template("home.html", counts=counts, drives=drives)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        conn = db()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM app_user WHERE email=%s", (email,))
                user = cur.fetchone()
        finally:
            conn.close()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["user_id"]
            session["name"] = user["name"]
            session["role"] = user["role"]
            flash(f"Welcome, {user['name']} ({user['role']}).", "success")
            return redirect(url_for(f"{user['role']}_dashboard"))
        flash("Invalid email or password.", "error")
    return render_template("login.html", demo=request.args.get("demo", ""))


@app.route("/register", methods=["GET", "POST"])
def register():
    conn = db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT t.teacher_id, u.name FROM teacher t"
                        " JOIN app_user u ON u.user_id=t.user_id ORDER BY u.name")
            teachers = cur.fetchall()
            if request.method == "POST":
                try:
                    cur.execute(
                        "INSERT INTO app_user (name,email,password_hash,role)"
                        " VALUES (%s,%s,%s,'student')",
                        (request.form["name"], request.form["email"].strip(),
                         generate_password_hash(request.form["password"])))
                    uid = cur.lastrowid
                    cur.execute(
                        "INSERT INTO student (user_id,usn,teacher_id,cgpa,active_backlogs)"
                        " VALUES (%s,%s,%s,%s,%s)",
                        (uid, request.form["usn"].strip(),
                         request.form.get("teacher_id") or None,
                         request.form["cgpa"], request.form["backlogs"]))
                    flash("Registration successful. Please log in.", "success")
                    return redirect(url_for("login"))
                except pymysql.MySQLError as exc:
                    app.logger.warning("register failed: %s", exc)
                    flash_db_error(exc)
    finally:
        conn.close()
    return render_template("register.html", teachers=teachers)


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("home"))


# -------------------------------------------------------------------- admin

@app.route("/admin")
@role_required("admin")
def admin_dashboard(user):
    conn = db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM v_teacher_summary ORDER BY teacher_name")
            summary = cur.fetchall()
            cur.execute(
                "SELECT u.name student_name, c.company_name, a.status, a.applied_at"
                " FROM application a JOIN student s ON s.student_id=a.student_id"
                " JOIN app_user u ON u.user_id=s.user_id"
                " JOIN drive d ON d.drive_id=a.drive_id"
                " JOIN company c ON c.company_id=d.company_id"
                " ORDER BY a.application_id DESC LIMIT 10")
            recent = cur.fetchall()
            cur.execute("SELECT * FROM audit_log ORDER BY log_id DESC LIMIT 10")
            audit = cur.fetchall()
            charts = build_charts(cur)
    finally:
        conn.close()
    return render_template("admin_dashboard.html", user=user, summary=summary,
                           recent=recent, audit=audit, charts=charts,
                           placement_svg=pie_svg(charts["placement"]),
                           stages_svg=pie_svg(charts["stages"]))


@app.route("/admin/students")
@role_required("admin")
def admin_students(user):
    q = request.args.get("q", "").strip()
    conn = db()
    try:
        with conn.cursor() as cur:
            if q:
                cur.execute(
                    "SELECT s.*, u.name, tu.name AS teacher_name FROM student s"
                    " JOIN app_user u ON u.user_id=s.user_id"
                    " LEFT JOIN teacher t ON t.teacher_id=s.teacher_id"
                    " LEFT JOIN app_user tu ON tu.user_id=t.user_id"
                    " WHERE u.name LIKE %s OR s.usn LIKE %s ORDER BY u.name",
                    (f"%{q}%", f"%{q}%"))
            else:
                cur.execute(
                    "SELECT s.*, u.name, tu.name AS teacher_name FROM student s"
                    " JOIN app_user u ON u.user_id=s.user_id"
                    " LEFT JOIN teacher t ON t.teacher_id=s.teacher_id"
                    " LEFT JOIN app_user tu ON tu.user_id=t.user_id ORDER BY u.name")
            students = cur.fetchall()
    finally:
        conn.close()
    return render_template("students.html", user=user, students=students, q=q)


@app.route("/admin/students/<int:student_id>/edit", methods=["GET", "POST"])
@role_required("admin")
def admin_student_edit(user, student_id):
    conn = db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT t.teacher_id, u.name FROM teacher t"
                        " JOIN app_user u ON u.user_id=t.user_id ORDER BY u.name")
            teachers = cur.fetchall()
            cur.execute(
                "SELECT s.*, u.name, u.email FROM student s JOIN app_user u"
                " ON u.user_id=s.user_id WHERE s.student_id=%s", (student_id,))
            student = cur.fetchone()
            if not student:
                abort(404)
            if request.method == "POST":
                try:
                    cur.execute(
                        "UPDATE student SET teacher_id=%s, cgpa=%s, active_backlogs=%s"
                        " WHERE student_id=%s",
                        (request.form.get("teacher_id") or None, request.form["cgpa"],
                         request.form["backlogs"], student_id))
                    flash("Student updated.", "success")
                    return redirect(url_for("admin_students"))
                except pymysql.MySQLError as exc:
                    flash_db_error(exc)
    finally:
        conn.close()
    return render_template("student_edit.html", user=user, student=student, teachers=teachers)


@app.route("/admin/students/<int:student_id>/delete", methods=["POST"])
@role_required("admin")
def admin_student_delete(user, student_id):
    conn = db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT user_id FROM student WHERE student_id=%s", (student_id,))
            row = cur.fetchone()
            if row:
                cur.execute("DELETE FROM app_user WHERE user_id=%s", (row["user_id"],))
                flash("Student deleted (login account removed; related rows cascade).", "success")
    finally:
        conn.close()
    return redirect(url_for("admin_students"))


@app.route("/admin/teachers", methods=["GET", "POST"])
@role_required("admin")
def admin_teachers(user):
    conn = db()
    try:
        with conn.cursor() as cur:
            if request.method == "POST":
                try:
                    cur.execute(
                        "INSERT INTO app_user (name,email,password_hash,role)"
                        " VALUES (%s,%s,%s,'teacher')",
                        (request.form["name"], request.form["email"].strip(),
                         generate_password_hash(request.form.get("password") or "placetrack123")))
                    cur.execute(
                        "INSERT INTO teacher (user_id,employee_id,qualification,expertise,phone)"
                        " VALUES (%s,%s,%s,%s,%s)",
                        (cur.lastrowid, request.form["employee_id"],
                         request.form.get("qualification"), request.form.get("expertise"),
                         request.form.get("phone")))
                    flash("Teacher added.", "success")
                    return redirect(url_for("admin_teachers"))
                except pymysql.MySQLError as exc:
                    flash_db_error(exc)
            cur.execute("SELECT * FROM v_teacher_summary ORDER BY teacher_name")
            teachers = cur.fetchall()
    finally:
        conn.close()
    return render_template("teachers.html", user=user, teachers=teachers)


@app.route("/admin/companies", methods=["GET", "POST"])
@role_required("admin")
def admin_companies(user):
    conn = db()
    try:
        with conn.cursor() as cur:
            if request.method == "POST":
                try:
                    cur.execute(
                        "INSERT INTO company (company_name,sector,location,website)"
                        " VALUES (%s,%s,%s,%s)",
                        (request.form["company_name"], request.form.get("sector"),
                         request.form.get("location"), request.form.get("website")))
                    flash("Company added.", "success")
                    return redirect(url_for("admin_companies"))
                except pymysql.MySQLError as exc:
                    flash_db_error(exc)
            cur.execute(
                "SELECT c.*, COUNT(d.drive_id) AS drives,"
                " (SELECT COUNT(*) FROM application a JOIN drive d2 ON d2.drive_id=a.drive_id"
                "   WHERE d2.company_id=c.company_id) AS applications"
                " FROM company c LEFT JOIN drive d ON d.company_id=c.company_id"
                " GROUP BY c.company_id ORDER BY c.company_name")
            companies = cur.fetchall()
    finally:
        conn.close()
    return render_template("companies.html", user=user, companies=companies)


@app.route("/admin/companies/<int:company_id>/delete", methods=["POST"])
@role_required("admin")
def admin_company_delete(user, company_id):
    conn = db()
    try:
        with conn.cursor() as cur:
            try:
                cur.execute("DELETE FROM company WHERE company_id=%s", (company_id,))
                flash("Company deleted.", "success")
            except pymysql.MySQLError as exc:
                flash_db_error(exc)
    finally:
        conn.close()
    return redirect(url_for("admin_companies"))


@app.route("/admin/drives", methods=["GET", "POST"])
@role_required("admin")
def admin_drives(user):
    conn = db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT company_id, company_name FROM company ORDER BY company_name")
            companies = cur.fetchall()
            if request.method == "POST":
                try:
                    cur.execute(
                        "INSERT INTO drive (company_id,role_title,ctc_lpa,drive_date,deadline,"
                        " min_cgpa,max_backlogs,description) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                        (request.form["company_id"], request.form["role_title"],
                         request.form["ctc_lpa"], request.form["drive_date"],
                         request.form["deadline"], request.form["min_cgpa"],
                         request.form["max_backlogs"], request.form.get("description")))
                    flash("Drive added.", "success")
                    return redirect(url_for("admin_drives"))
                except pymysql.MySQLError as exc:
                    flash_db_error(exc)
            cur.execute(
                "SELECT d.*, c.company_name,"
                " (SELECT COUNT(*) FROM application a WHERE a.drive_id=d.drive_id) AS applicants"
                " FROM drive d JOIN company c ON c.company_id=d.company_id"
                " ORDER BY d.drive_date")
            drives = cur.fetchall()
    finally:
        conn.close()
    return render_template("drives.html", user=user, drives=drives,
                           companies=companies, statuses=DRIVE_STATUSES)


@app.route("/admin/drives/<int:drive_id>/status", methods=["POST"])
@role_required("admin")
def admin_drive_status(user, drive_id):
    if request.form.get("status") not in DRIVE_STATUSES:
        abort(400)
    conn = db()
    try:
        with conn.cursor() as cur:
            cur.execute("UPDATE drive SET status=%s WHERE drive_id=%s",
                        (request.form["status"], drive_id))
        flash("Drive status updated.", "success")
    finally:
        conn.close()
    return redirect(url_for("admin_drives"))


@app.route("/admin/applications")
@role_required("admin")
def admin_applications(user):
    status = request.args.get("status", "")
    drive_id = request.args.get("drive_id", "")
    conn = db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT drive_id, d.role_title, c.company_name FROM drive d"
                        " JOIN company c ON c.company_id=d.company_id ORDER BY c.company_name")
            drives = cur.fetchall()
            if drive_id:
                rows = call_procedure(cur, "sp_get_drive_applicants", (int(drive_id),))
                return render_template("applications.html", user=user, rows=rows,
                                       drives=drives, statuses=APP_STATUSES,
                                       selected_status=status, selected_drive=drive_id,
                                       by_procedure=True)
            sql = ("SELECT a.application_id, u.name AS student_name, s.usn, c.company_name,"
                   " d.role_title, a.status, a.applied_at FROM application a"
                   " JOIN student s ON s.student_id=a.student_id"
                   " JOIN app_user u ON u.user_id=s.user_id"
                   " JOIN drive d ON d.drive_id=a.drive_id"
                   " JOIN company c ON c.company_id=d.company_id")
            params = []
            if status in APP_STATUSES:
                sql += " WHERE a.status=%s"
                params.append(status)
            sql += " ORDER BY a.applied_at DESC"
            cur.execute(sql, params)
            rows = cur.fetchall()
    finally:
        conn.close()
    return render_template("applications.html", user=user, rows=rows, drives=drives,
                           statuses=APP_STATUSES, selected_status=status,
                           selected_drive=drive_id, by_procedure=False)


@app.route("/admin/applications/<int:application_id>/status", methods=["POST"])
@role_required("admin")
def admin_application_status(user, application_id):
    new_status = request.form.get("status")
    if new_status not in APP_STATUSES:
        abort(400)
    conn = db()
    try:
        with conn.cursor() as cur:
            cur.execute("UPDATE application SET status=%s WHERE application_id=%s",
                        (new_status, application_id))
        flash("Application status updated (trigger wrote the audit log"
              + (" and created the offer)." if new_status == "offered" else ")."), "success")
    finally:
        conn.close()
    return redirect(url_for("admin_applications"))


@app.route("/admin/reports")
@role_required("admin")
def admin_reports(user):
    conn = db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM v_student_placement_status ORDER BY student_name, company_name")
            placement = cur.fetchall()
            cur.execute("SELECT * FROM v_teacher_summary ORDER BY teacher_name")
            summary = cur.fetchall()
            cur.execute("SELECT * FROM audit_log ORDER BY log_id DESC LIMIT 30")
            audit = cur.fetchall()
    finally:
        conn.close()
    return render_template("reports.html", user=user, placement=placement,
                           summary=summary, audit=audit)


# ------------------------------------------------------------------ teacher

@app.route("/teacher")
@role_required("teacher")
def teacher_dashboard(user):
    conn = db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT teacher_id FROM teacher WHERE user_id=%s", (user["user_id"],))
            row = cur.fetchone()
            mentees, applications = [], []
            charts = build_charts(cur, row["teacher_id"] if row else -1)
            if row:
                mentees = call_procedure(cur, "sp_get_students_by_teacher", (row["teacher_id"],))
                cur.execute(
                    "SELECT u.name AS student_name, c.company_name, d.role_title,"
                    " a.status, a.applied_at FROM application a"
                    " JOIN student s ON s.student_id=a.student_id AND s.teacher_id=%s"
                    " JOIN app_user u ON u.user_id=s.user_id"
                    " JOIN drive d ON d.drive_id=a.drive_id"
                    " JOIN company c ON c.company_id=d.company_id"
                    " ORDER BY a.applied_at DESC", (row["teacher_id"],))
                applications = cur.fetchall()
    finally:
        conn.close()
    return render_template("teacher_dashboard.html", user=user, mentees=mentees,
                           applications=applications, charts=charts,
                           placement_svg=pie_svg(charts["placement"]),
                           stages_svg=pie_svg(charts["stages"]))


# ------------------------------------------------------------------ student

def my_student(user):
    conn = db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT s.*, tu.name AS teacher_name FROM student s"
                " JOIN app_user u ON u.user_id=s.user_id"
                " LEFT JOIN teacher t ON t.teacher_id=s.teacher_id"
                " LEFT JOIN app_user tu ON tu.user_id=t.user_id"
                " WHERE s.user_id=%s", (user["user_id"],))
            return cur.fetchone()
    finally:
        conn.close()


@app.route("/student")
@role_required("student")
def student_dashboard(user):
    student = my_student(user)
    conn = db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT a.status, c.company_name, d.role_title FROM application a"
                " JOIN drive d ON d.drive_id=a.drive_id"
                " JOIN company c ON c.company_id=d.company_id"
                " WHERE a.student_id=%s ORDER BY a.applied_at DESC",
                (student["student_id"] if student else -1,))
            applications = cur.fetchall()
    finally:
        conn.close()
    return render_template("student_dashboard.html", user=user, student=student,
                           applications=applications)


@app.route("/student/drives")
@role_required("student")
def student_drives(user):
    student = my_student(user)
    conn = db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT d.*, c.company_name FROM drive d"
                " JOIN company c ON c.company_id=d.company_id ORDER BY d.deadline")
            drives = cur.fetchall()
            applied = set()
            if student:
                cur.execute("SELECT drive_id FROM application WHERE student_id=%s",
                            (student["student_id"],))
                applied = {r["drive_id"] for r in cur.fetchall()}
    finally:
        conn.close()
    for d in drives:
        if d["drive_id"] in applied:
            d["verdict"], d["reason"] = "Already applied", "You have applied for this drive."
        elif d["status"] != "open":
            d["verdict"], d["reason"] = "Closed", "This drive is not open for applications."
        elif student and float(student["cgpa"]) < float(d["min_cgpa"]):
            d["verdict"] = "Not eligible"
            d["reason"] = f"CGPA {student['cgpa']} is below the minimum {d['min_cgpa']}."
        elif student and student["active_backlogs"] > d["max_backlogs"]:
            d["verdict"] = "Not eligible"
            d["reason"] = (f"Active backlogs {student['active_backlogs']} exceed"
                           f" the limit {d['max_backlogs']}.")
        else:
            d["verdict"], d["reason"] = "Eligible", "You meet the criteria for this drive."
    return render_template("student_drives.html", user=user, drives=drives, student=student)


@app.route("/student/drives/<int:drive_id>/apply", methods=["POST"])
@role_required("student")
def student_apply(user, drive_id):
    student = my_student(user)
    if not student:
        abort(403)
    conn = db()
    try:
        with conn.cursor() as cur:
            try:
                cur.execute("INSERT INTO application (student_id, drive_id) VALUES (%s,%s)",
                            (student["student_id"], drive_id))
                flash("Application submitted. It is now stored with status 'applied'.", "success")
            except pymysql.MySQLError as exc:
                flash_db_error(exc)
    finally:
        conn.close()
    return redirect(url_for("student_drives"))


@app.route("/student/applications")
@role_required("student")
def student_applications(user):
    student = my_student(user)
    conn = db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT a.*, c.company_name, d.role_title, d.ctc_lpa, o.status AS offer_status"
                " FROM application a JOIN drive d ON d.drive_id=a.drive_id"
                " JOIN company c ON c.company_id=d.company_id"
                " LEFT JOIN offer o ON o.application_id=a.application_id"
                " WHERE a.student_id=%s ORDER BY a.applied_at DESC",
                (student["student_id"] if student else -1,))
            applications = cur.fetchall()
    finally:
        conn.close()
    return render_template("student_applications.html", user=user, applications=applications)


if __name__ == "__main__":
    # PORT is set by Render/Railway; local runs default to 5000 with reloader.
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")),
            debug=os.environ.get("FLASK_DEBUG", "1") == "1")
