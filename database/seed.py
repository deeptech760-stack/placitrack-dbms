"""Seed PlaciTrack demo data into MySQL.

Run after schema.sql:  python database/seed.py
Demo password for every account: placetrack123
Data: 1 admin, 3 teachers, 30 students (10 per teacher), 15 companies,
15 drives, sample applications with status progression (triggers fire,
so audit_log and offer rows are created by the database itself).
"""
import os
import pymysql
from pymysql.cursors import DictCursor
from werkzeug.security import generate_password_hash

DEMO_PASSWORD = "placetrack123"

TEACHERS = [
    # name, employee_id, qualification, expertise, phone
    ("Dr. Meera Kulkarni", "EMP101", "M.Tech, Ph.D", "Database Systems", "9845010101"),
    ("Prof. Arjun Nair", "EMP102", "M.Tech, Ph.D", "Operating Systems", "9845010102"),
    ("Dr. Kavitha Reddy", "EMP103", "M.Tech, Ph.D", "Computer Networks", "9845010103"),
]

# name, cgpa, active_backlogs  (order gives USNs 1BY22CS001 .. 030)
STUDENTS = [
    ("Aarav Sharma", 9.20, 0), ("Ananya Iyer", 8.80, 0), ("Rohan Patel", 7.40, 1),
    ("Sneha Kulkarni", 6.20, 0), ("Aditya Verma", 8.10, 0), ("Priya Nair", 7.80, 0),
    ("Kiran Rao", 6.60, 2), ("Divya Shetty", 7.90, 0), ("Manish Kumar", 5.80, 1),
    ("Ishita Gupta", 8.50, 0),
    ("Rahul Mehta", 8.40, 0), ("Neha Joshi", 7.10, 0), ("Vikram Singh", 6.90, 1),
    ("Pooja Desai", 8.00, 0), ("Akash Reddy", 7.20, 0), ("Deepika Menon", 9.00, 0),
    ("Suresh Bhat", 6.40, 0), ("Ritu Malhotra", 6.00, 1), ("Nikhil Agarwal", 7.70, 0),
    ("Shreya Pillai", 8.30, 0),
    ("Karthik Anand", 9.50, 0), ("Lakshmi Prasad", 7.50, 0), ("Varun Kapoor", 6.80, 0),
    ("Meera Joseph", 8.60, 0), ("Sanjay Mishra", 6.10, 2), ("Anita Bose", 7.30, 0),
    ("Ravi Teja", 7.60, 1), ("Nandini Rao", 8.20, 0), ("Harish Chandra", 5.90, 0),
    ("Shruti Kamath", 8.90, 0),
]

# company, sector, location, website, role, ctc_lpa, drive_date, deadline,
# min_cgpa, max_backlogs, final_status
DRIVES = [
    ("Google", "Product IT", "Bengaluru", "careers.google.com", "Software Development Engineer", 45.00, "2027-01-18", "2027-01-10", 8.50, 0, "open"),
    ("Microsoft", "Product IT", "Hyderabad", "careers.microsoft.com", "Software Engineer", 48.00, "2027-01-20", "2027-01-12", 8.00, 0, "open"),
    ("Amazon", "Product IT", "Bengaluru", "amazon.jobs", "Software Development Engineer", 33.00, "2027-01-22", "2027-01-14", 7.50, 0, "open"),
    ("TCS", "IT Services", "Chennai", "tcs.com/careers", "System Engineer", 7.00, "2027-01-15", "2027-01-08", 6.00, 2, "open"),
    ("Infosys", "IT Services", "Mysuru", "infosys.com/careers", "System Engineer", 7.50, "2027-01-16", "2027-01-09", 6.50, 1, "open"),
    ("Wipro", "IT Services", "Bengaluru", "careers.wipro.com", "Project Engineer", 6.50, "2027-01-17", "2027-01-09", 6.00, 2, "open"),
    ("Accenture", "IT Services", "Hyderabad", "accenture.com/careers", "Associate Software Engineer", 6.75, "2027-01-19", "2027-01-11", 6.50, 1, "open"),
    ("Cognizant", "IT Services", "Chennai", "cognizant.com/careers", "Programmer Analyst", 6.50, "2026-11-10", "2026-11-02", 6.50, 2, "closed"),
    ("Capgemini", "IT Services", "Bengaluru", "capgemini.com/careers", "Analyst", 7.00, "2027-01-21", "2027-01-13", 6.50, 1, "open"),
    ("HCLTech", "IT Services", "Noida", "hcltech.com/careers", "Software Engineer", 7.25, "2027-01-23", "2027-01-15", 6.00, 2, "open"),
    ("Tech Mahindra", "IT Services", "Pune", "techmahindra.com/careers", "Associate Engineer", 5.50, "2026-10-12", "2026-10-05", 6.00, 2, "completed"),
    ("Mphasis", "IT Services", "Bengaluru", "mphasis.com/careers", "Associate Software Engineer", 6.00, "2026-10-20", "2026-10-12", 6.00, 1, "completed"),
    ("LTIMindtree", "IT Services", "Mumbai", "ltimindtree.com/careers", "Software Engineer", 7.00, "2027-01-24", "2027-01-16", 6.50, 1, "open"),
    ("Oracle", "Product IT", "Bengaluru", "oracle.com/careers", "Application Developer", 18.00, "2027-01-25", "2027-01-17", 7.50, 0, "open"),
    ("Deloitte", "Consulting", "Hyderabad", "deloitte.com/careers", "Analyst", 12.00, "2026-11-18", "2026-11-10", 7.00, 0, "closed"),
]

# (student_no, company, [status progression after the initial 'applied'])
APPLICATIONS = [
    (1, "Google", ["shortlisted"]),
    (21, "Google", ["shortlisted", "selected"]),
    (2, "Microsoft", ["shortlisted", "selected", "offered"]),
    (16, "Microsoft", ["shortlisted"]),
    (5, "Amazon", ["shortlisted", "offered"]),
    (24, "Amazon", []),
    (8, "TCS", ["shortlisted"]),
    (4, "TCS", []),
    (7, "TCS", []),
    (11, "Infosys", ["shortlisted", "selected", "offered"]),
    (12, "Infosys", []),
    (15, "Wipro", []),
    (13, "Wipro", ["rejected"]),
    (23, "Accenture", []),
    (20, "Accenture", ["shortlisted"]),
    (28, "Cognizant", ["shortlisted", "selected", "offered"]),
    (27, "Capgemini", ["shortlisted"]),
    (22, "Capgemini", []),
    (18, "HCLTech", []),
    (3, "Tech Mahindra", ["rejected"]),
    (14, "Mphasis", []),
    (19, "LTIMindtree", []),
    (10, "Oracle", ["shortlisted"]),
    (30, "Deloitte", ["shortlisted", "selected", "offered"]),
]


def connect():
    kwargs = dict(
        host=os.environ.get("DB_HOST", "127.0.0.1"),
        port=int(os.environ.get("DB_PORT", "3307")),
        user=os.environ.get("DB_USER", "root"),
        password=os.environ.get("DB_PASSWORD", "placetrack_root"),
        database=os.environ.get("DB_NAME", "placetrack_db"),
        cursorclass=DictCursor,
        autocommit=True,
    )
    if os.environ.get("DB_SSL"):
        import ssl
        kwargs["ssl"] = ssl._create_unverified_context()
    return pymysql.connect(**kwargs)


def add_user(cur, name, email, role):
    cur.execute(
        "INSERT INTO app_user (name, email, password_hash, role) VALUES (%s,%s,%s,%s)",
        (name, email, generate_password_hash(DEMO_PASSWORD), role),
    )
    return cur.lastrowid


def main():
    conn = connect()
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) AS n FROM app_user")
        if cur.fetchone()["n"]:
            raise SystemExit("Database already has data; re-import schema.sql first.")

        add_user(cur, "Placement Admin", "admin@placetrack.local", "admin")

        teacher_ids = []
        for i, (name, emp, qual, exp, phone) in enumerate(TEACHERS, start=1):
            uid = add_user(cur, name, f"teacher{i}@placetrack.local", "teacher")
            cur.execute(
                "INSERT INTO teacher (user_id, employee_id, qualification, expertise, phone)"
                " VALUES (%s,%s,%s,%s,%s)", (uid, emp, qual, exp, phone))
            teacher_ids.append(cur.lastrowid)

        student_ids = {}
        for i, (name, cgpa, backlogs) in enumerate(STUDENTS, start=1):
            uid = add_user(cur, name, f"student{i}@placetrack.local", "student")
            cur.execute(
                "INSERT INTO student (user_id, usn, teacher_id, branch, cgpa,"
                " active_backlogs, phone, admission_year) VALUES (%s,%s,%s,'CSE',%s,%s,%s,2022)",
                (uid, f"1BY22CS{i:03d}", teacher_ids[(i - 1) // 10], cgpa, backlogs,
                 f"98450102{i:02d}"))
            student_ids[i] = cur.lastrowid

        drive_ids = {}
        for (company, sector, loc, web, role, ctc, ddate, dl,
             min_cgpa, max_b, _final) in DRIVES:
            cur.execute(
                "INSERT INTO company (company_name, sector, location, website)"
                " VALUES (%s,%s,%s,%s)", (company, sector, loc, web))
            cid = cur.lastrowid
            cur.execute(
                "INSERT INTO drive (company_id, role_title, ctc_lpa, drive_date, deadline,"
                " min_cgpa, max_backlogs, status, description)"
                " VALUES (%s,%s,%s,%s,%s,%s,%s,'open',%s)",
                (cid, role, ctc, ddate, dl, min_cgpa, max_b,
                 f"{role} opportunity at {company} ({loc})."))
            drive_ids[company] = cur.lastrowid

        # Applications are inserted while every drive is still 'open' (the
        # BEFORE INSERT trigger enforces eligibility), then progressed.
        for student_no, company, progress in APPLICATIONS:
            cur.execute(
                "INSERT INTO application (student_id, drive_id) VALUES (%s,%s)",
                (student_ids[student_no], drive_ids[company]))
            app_id = cur.lastrowid
            for status in progress:
                cur.execute("UPDATE application SET status=%s WHERE application_id=%s",
                            (status, app_id))

        # Now close/complete the drives whose season has ended.
        for (company, *rest) in DRIVES:
            cur.execute("UPDATE drive SET status=%s WHERE drive_id=%s",
                        (rest[-1], drive_ids[company]))

        for table in ("app_user", "teacher", "student", "company", "drive",
                      "application", "offer", "audit_log"):
            cur.execute(f"SELECT COUNT(*) AS n FROM {table}")
            print(f"{table:12s} {cur.fetchone()['n']} rows")
    conn.close()
    print("Seed complete. Demo password for all accounts:", DEMO_PASSWORD)


if __name__ == "__main__":
    main()
