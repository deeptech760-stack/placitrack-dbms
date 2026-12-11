"""Integration tests against the real MySQL database (seeded demo data).

Run:  python -m pytest tests -q      (from the placitrack folder)
Tests that insert rows clean up after themselves.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pymysql  # noqa: E402
from pymysql.cursors import DictCursor  # noqa: E402

import app as placitrack  # noqa: E402

PWD = "placetrack123"


def client():
    placitrack.app.config["TESTING"] = True
    return placitrack.app.test_client()


def login(c, email, password=PWD):
    return c.post("/login", data={"email": email, "password": password},
                  follow_redirects=False)


def query(sql, params=()):
    conn = placitrack.db()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall()
    finally:
        conn.close()


def cleanup_application(student_no, company):
    aid = query(
        "SELECT a.application_id FROM application a"
        " JOIN student s ON s.student_id=a.student_id"
        " JOIN drive d ON d.drive_id=a.drive_id"
        " JOIN company c ON c.company_id=d.company_id"
        " WHERE s.usn=%s AND c.company_name=%s",
        (f"1BY22CS{student_no:03d}", company))
    for (app_id,) in [(r["application_id"],) for r in aid]:
        conn = placitrack.db()
        try:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM audit_log WHERE application_id=%s", (app_id,))
                cur.execute("DELETE FROM application WHERE application_id=%s", (app_id,))
        finally:
            conn.close()


def test_home_page_shows_seeded_counts():
    r = client().get("/")
    assert r.status_code == 200
    assert b"15" in r.data and b"Companies" in r.data


def test_login_wrong_password_rejected():
    r = login(client(), "student1@placetrack.local", "wrong-password")
    assert r.status_code == 200
    assert b"Invalid email or password" in r.data


def test_student_login_and_dashboard():
    c = client()
    r = login(c, "student1@placetrack.local")
    assert r.status_code == 302 and "/student" in r.headers["Location"]
    r = c.get("/student")
    assert r.status_code == 200 and b"Aarav Sharma" in r.data


def test_teacher_sees_only_own_ten_mentees():
    c = client()
    login(c, "teacher1@placetrack.local")
    r = c.get("/teacher")
    assert r.status_code == 200
    assert b"Aarav Sharma" in r.data        # teacher 1 mentee
    assert b"Rahul Mehta" not in r.data     # teacher 2 mentee


def test_teacher_cannot_open_admin():
    c = client()
    login(c, "teacher2@placetrack.local")
    assert c.get("/admin").status_code == 403


def test_ineligible_application_blocked_by_trigger():
    # student9 Manish Kumar CGPA 5.8, TCS drive minimum is 6.0
    c = client()
    login(c, "student9@placetrack.local")
    drive = query("SELECT drive_id FROM drive d JOIN company c ON c.company_id=d.company_id"
                  " WHERE c.company_name='TCS'")[0]["drive_id"]
    r = c.post(f"/student/drives/{drive}/apply", follow_redirects=True)
    assert b"below the drive minimum" in r.data
    rows = query("SELECT COUNT(*) n FROM application a JOIN student s"
                 " ON s.student_id=a.student_id WHERE s.usn='1BY22CS009'")
    assert rows[0]["n"] == 0


def test_duplicate_application_blocked():
    # student1 already applied to Google in seed data
    c = client()
    login(c, "student1@placetrack.local")
    drive = query("SELECT drive_id FROM drive d JOIN company c ON c.company_id=d.company_id"
                  " WHERE c.company_name='Google'")[0]["drive_id"]
    r = c.post(f"/student/drives/{drive}/apply", follow_redirects=True)
    assert b"already exists" in r.data


def test_apply_then_admin_offer_creates_offer_and_audit():
    try:
        # student6 Priya Nair (7.8 CGPA) applies to Infosys (min 6.5)
        c = client()
        login(c, "student6@placetrack.local")
        drive = query("SELECT drive_id FROM drive d JOIN company c ON c.company_id=d.company_id"
                      " WHERE c.company_name='Infosys'")[0]["drive_id"]
        r = c.post(f"/student/drives/{drive}/apply", follow_redirects=True)
        assert b"Application submitted" in r.data

        app_id = query(
            "SELECT a.application_id FROM application a JOIN student s"
            " ON s.student_id=a.student_id WHERE s.usn='1BY22CS006' AND a.drive_id=%s",
            (drive,))[0]["application_id"]

        admin = client()
        login(admin, "admin@placetrack.local")
        r = admin.post(f"/admin/applications/{app_id}/status",
                       data={"status": "offered"}, follow_redirects=True)
        assert b"created the offer" in r.data

        offers = query("SELECT COUNT(*) n FROM offer WHERE application_id=%s", (app_id,))
        assert offers[0]["n"] == 1
        logs = query("SELECT COUNT(*) n FROM audit_log"
                     " WHERE application_id=%s AND new_status='offered'", (app_id,))
        assert logs[0]["n"] == 1
    finally:
        cleanup_application(6, "Infosys")


def test_views_and_procedure_return_seeded_data():
    summary = query("SELECT teacher_name, mentee_count FROM v_teacher_summary"
                    " ORDER BY teacher_name")
    assert [r["mentee_count"] for r in summary] == [10, 10, 10]
    offers = query("SELECT COUNT(*) n FROM v_student_placement_status"
                   " WHERE offer_status IS NOT NULL")
    assert offers[0]["n"] == 5
    conn = placitrack.db()
    try:
        with conn.cursor() as cur:
            cur.callproc("sp_get_students_by_teacher", (1,))
            rows = cur.fetchall()
            while cur.nextset():
                pass
    finally:
        conn.close()
    assert len(rows) == 10


def test_dashboard_pie_charts_scoped_by_role():
    admin = client()
    login(admin, "admin@placetrack.local")
    r = admin.get("/admin")
    assert r.status_code == 200
    assert r.data.count(b"<svg") == 2
    assert b"Placed vs unplaced" in r.data and b"Students by selection stage" in r.data
    # all 30 students: 5 placed, 25 unplaced
    assert b">5</strong> (17%)" in r.data or b"Placed: <strong>5</strong>" in r.data
    assert b"Shortlisted: <strong>6</strong>" in r.data

    teacher = client()
    login(teacher, "teacher1@placetrack.local")
    r = teacher.get("/teacher")
    assert r.data.count(b"<svg") == 2
    # only this teacher's 10 mentees: 2 placed, 8 unplaced
    assert b"Placed: <strong>2</strong>" in r.data
    assert b"Unplaced: <strong>8</strong>" in r.data
    assert b"my mentees" in r.data


def test_register_duplicate_email_rejected():
    c = client()
    r = c.post("/register", data={
        "name": "Copy Cat", "email": "student1@placetrack.local",
        "password": "whatever123", "usn": "1BY22CS099",
        "teacher_id": "1", "cgpa": "8.0", "backlogs": "0"}, follow_redirects=True)
    assert b"already exists" in r.data
