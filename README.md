# PlaciTrack: DBMS mini project (1BCS303)

A placement tracker built for the DBMS mini project (1BCS303). Students see which company drives they are eligible for and why, apply in one click, and follow each application until an offer. Teachers track the 10 students mentored by them. The placement cell (admin) manages students, teachers, companies and drives, and updates application status.

Stack: Python Flask with server-rendered pages, MySQL 8, Docker for local database and viewer. Demo data is fixed seed data: 3 teachers, 30 students, 15 companies, 15 drives, 24 applications and 5 offers.

For presenting, run it locally on http://127.0.0.1:5000. Commands are under [Presenting locally](#presenting-locally).

## Screenshots

Captured from a local run of this code on http://127.0.0.1:5000.

### Home and login

![PlaciTrack home page showing counts (3 teachers, 30 students, 15 companies, 11 open drives, 5 offers) and the open drives table](docs/images/home.png)

Home page. Counts and the open drives list come straight from SQL queries.

![PlaciTrack login page with email and password fields and demo account buttons for the three portals](docs/images/login.png)

Login page. The demo buttons prefill the email; every demo account uses the password `placetrack123`.

### Admin portal

![Admin dashboard with placed versus unplaced pie chart, students by selection stage chart, and teacher summary from view v_teacher_summary](docs/images/admin-dashboard.png)

Admin dashboard. The charts count placed students and highest selection stage; the teacher summary table reads from the `v_teacher_summary` view.

![Admin applications page listing applications with company, role and status columns](docs/images/admin-applications.png)

Applications list. Admin can filter by status, filter by drive (which calls `sp_get_drive_applicants`), and change an application status. Marking `offered` creates the offer row through a trigger.

![Admin reports page with student placement status from view v_student_placement_status and recent audit log rows](docs/images/admin-reports.png)

Reports. One row per application from `v_student_placement_status`, plus the newest `audit_log` rows written by the triggers.

### Teacher portal

![Teacher dashboard showing mentee list from stored procedure sp_get_students_by_teacher and placement charts for the teacher's mentees](docs/images/teacher-dashboard.png)

Teacher dashboard. The mentee list comes from `sp_get_students_by_teacher`; charts cover only that teacher's 10 mentees.

### Student portal

![Student drives page showing each drive with min CGPA, max backlogs, an eligibility verdict such as Closed or Eligible, and an Apply button](docs/images/student-drives.png)

Drives page for student Aarav Sharma (CGPA 9.20). Every drive shows a verdict with a reason. Closed drives have no Apply button; eligible drives do. Applying rechecks the same rule in MySQL through `trg_before_application_insert`.

![Student applications page showing application status per drive and offer status where an offer was issued](docs/images/student-applications.png)

My Applications. Status follows `applied`, `shortlisted`, `selected`, `offered`, `rejected`. Offer status appears once the `offer` row exists.

## Portals

| Portal | Login | What it can do |
| --- | --- | --- |
| Admin (placement cell) | `admin@placetrack.local` | Dashboard charts and reports; add, edit and delete students, teachers, companies and drives; update application status |
| Teacher (faculty mentor) | `teacher1@placetrack.local` (also `teacher2`, `teacher3`) | See the 10 mentees assigned to them with application and offer counts; see mentee applications and own placement charts |
| Student | `student1@placetrack.local` (also `student2` to `student30`) | See drives with an eligibility verdict and reason; apply; track status and offers |

All demo accounts use the password `placetrack123`. New students can also register from the login page; registration is rejected when the email already exists (UNIQUE constraint).

## Database design

MySQL 8 with InnoDB, normalised to 3NF. Eight tables: `app_user`, `teacher`, `student`, `company`, `drive`, `application`, `offer`, `audit_log`.

Constraints used: primary keys on every table; foreign keys with `ON DELETE CASCADE` for user-linked rows (`teacher`, `student`) and `ON DELETE SET NULL` for `student.teacher_id`; UNIQUE on user email, teacher employee id, student USN, company name, and one offer per application; CHECK on CGPA (0 to 10), active backlogs (0 or more) and admission year; ENUM for user role and application/drive status; defaults for branch, backlogs, drive criteria and status.

| Object | Type | Job |
| --- | --- | --- |
| `trg_before_application_insert` | Trigger | Blocks the insert with `SIGNAL SQLSTATE '45000'` when the drive is not open, the student CGPA is below the drive minimum, or active backlogs exceed the drive limit |
| `trg_after_application_insert` | Trigger | Writes an INSERT row to `audit_log` for every new application |
| `trg_after_application_update` | Trigger | Writes an UPDATE row to `audit_log` on status change; creates the `offer` row when status becomes `offered` |
| `sp_get_students_by_teacher(teacher_id)` | Stored procedure | Mentee list for one teacher, with application counts and offer counts per student |
| `sp_get_drive_applicants(drive_id)` | Stored procedure | All applicants for one drive, ordered by application date |
| `v_student_placement_status` | View | One row per application with student name, company, role, application status and offer status |
| `v_teacher_summary` | View | Mentee count, placed count, total applications and average CGPA per teacher |

Seed data exercises the triggers: inserting sample applications and progressing their statuses writes 48 `audit_log` rows and 5 `offer` rows through the database itself, not through app code.

## Run locally

You need Docker Desktop for MySQL and the database viewer. Python needs Flask and PyMySQL (the commands below use the kit venv at `E:/claude-lab/hackkit/.venv`).

```powershell
docker compose up -d mysql phpmyadmin
cmd /c "docker exec -i placitrack-mysql mysql -uroot -pplacetrack_root < database\schema.sql"
E:/claude-lab/hackkit/.venv/Scripts/python.exe database/seed.py
E:/claude-lab/hackkit/.venv/Scripts/python.exe app.py
```

Open http://127.0.0.1:5000 and log in with a demo account from the table above.

### See the database in the browser

phpMyAdmin runs with the compose file above at http://localhost:8080. Log in as `root` with password `placetrack_root`, then pick `placetrack_db` on the left. Browse shows any table. The SQL tab runs commands live; these are good ones to show:

```sql
SHOW TABLES;
SELECT COUNT(*) FROM student;                                  -- 30
CALL sp_get_students_by_teacher(1);                            -- stored procedure
CALL sp_get_drive_applicants(1);                               -- stored procedure
SELECT * FROM v_teacher_summary;                               -- view
SELECT * FROM v_student_placement_status LIMIT 10;             -- view
SELECT * FROM audit_log ORDER BY log_id DESC LIMIT 10;         -- written by triggers
-- Trigger demo: CGPA 5.80 student applying to Google (min 8.50) is rejected
INSERT INTO application (student_id, drive_id) VALUES (9, 1);  -- error 45000
```

Keep phpMyAdmin on your own machine. Its root password is committed in this repo because it is demo data, so never expose the viewer on a public server.

## Presenting locally

Run the full stack on your own machine. This is the setup to use during a presentation or viva: the app on port 5000, MySQL on port 3307, phpMyAdmin on port 8080.

```powershell
cd E:\claude-lab\placitrack
docker compose up -d mysql phpmyadmin
cmd /c "docker exec -i placitrack-mysql mysql -uroot -pplacetrack_root < database\schema.sql"
E:/claude-lab/hackkit/.venv/Scripts/python.exe database/seed.py
E:/claude-lab/hackkit/.venv/Scripts/python.exe app.py
```

Leave the last terminal open while presenting. Open http://127.0.0.1:5000 in the browser and log in with a demo account (`admin@placetrack.local`, `teacher1@placetrack.local` or `student1@placetrack.local`, password `placetrack123` for all). phpMyAdmin is at http://localhost:8080 (user `root`, password `placetrack_root`) for showing tables and running SQL live.

First run only: if Docker is not running yet, start Docker Desktop and wait until MySQL reports healthy (`docker compose ps`) before importing the schema. The schema import empties the database (it drops and recreates `placetrack_db`), so run `database/seed.py` again after it. Day to day you only need the compose command and the app command; skip the import and seed lines once the data exists.

If port 5000 is busy, set `$env:PORT = "5001"` before the app command and open http://127.0.0.1:5001 instead. Database settings come from `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` (defaults match the local Docker setup) and `SECRET_KEY` for login sessions.

Suggested demo order: admin dashboard charts, then student1 drives verdicts, apply to an eligible drive, admin dashboard again to mark it offered, then the phpMyAdmin SQL tab for the trigger rejection and procedure calls listed under [See the database in the browser](#see-the-database-in-the-browser).

## Tests

```powershell
E:/claude-lab/hackkit/.venv/Scripts/python.exe -m pytest tests -q
```

11 integration tests run against the real MySQL database: seeded counts on the home page, wrong-password rejection, student and teacher logins, teacher seeing only their own 10 mentees, teacher blocked from admin pages, the eligibility trigger and duplicate application rejection, status update to `offered` creating offer and audit rows, views and procedure returning seeded data, role-scoped dashboard charts, and duplicate-email registration rejection. Tests project inserts clean up after themselves.

## Project layout

```
placitrack/
├── app.py                  Flask application (all routes, three portals)
├── templates/              Jinja pages for the three portals
├── static/style.css        Stylesheet
├── database/
│   ├── schema.sql          Tables, constraints, triggers, procedures, views
│   ├── seed.py             Demo data loader (seeded counts above)
│   └── init_remote.py      Schema + seed loader for a hosted MySQL database
├── tests/test_app.py       Integration tests against the real MySQL database
├── docs/images/            Screenshots used in this README
├── docker-compose.yml      MySQL 8 on port 3307 + phpMyAdmin on port 8080
├── Procfile                gunicorn start command for hosted deploys
├── render.yaml             Render blueprint (free web service)
└── report/                 VTU-format mini project report
```

## Notes

All names, companies and records are demo seed data. The report is `report/PlaciTrack_Mini_Project_Report.docx`.
