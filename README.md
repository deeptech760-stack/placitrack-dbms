# PlaciTrack — DBMS Mini Project

A placement tracker built for the DBMS mini project (1BCS303), with a basic
user interface and fixed demo data: 3 teachers, 30 students and 15 companies.

- **Stack:** Python Flask (server-rendered HTML/CSS) + MySQL 8
- **Portals:** Admin (placement cell), Teacher (faculty mentor), Student
- **Seed data:** 3 teachers, 30 students (10 mentees per teacher),
  15 companies, 15 drives, sample applications and offers
- **Database features:** ER model normalised to 3NF, primary/foreign/unique/
  check constraints, 3 triggers, 2 stored procedures, 2 SQL views

## Run it

```powershell
docker compose up -d mysql
docker exec -i placitrack-mysql mysql -uroot -pplacetrack_root < database\schema.sql
E:/claude-lab/hackkit/.venv/Scripts/python.exe database/seed.py
E:/claude-lab/hackkit/.venv/Scripts/python.exe app.py
```

Set the `SECRET_KEY` environment variable for persistent login sessions
(otherwise a fresh random key is generated per process). Database settings
can be overridden with `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`.

Open http://127.0.0.1:5000 — the login page offers one-click demo accounts
(password `placetrack123` for every demo account):
`admin@placetrack.local`, `teacher1@placetrack.local`, `student1@placetrack.local`.

## See the database (phpMyAdmin in the browser)

```powershell
docker compose up -d mysql phpmyadmin
```

Open http://localhost:8080 and log in as `root` / `placetrack_root`, then pick
**placetrack_db** on the left. **Browse** shows any table; the **SQL** tab runs
backend commands live — good ones to show:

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

phpMyAdmin is local-only on purpose — the root password above is public demo
data, so never put this viewer on a public server.

## Live demo on Render (free host, real login)

Render has no managed MySQL, so the app runs on a free Render web service
against a free external MySQL. One-time setup:

1. **Free MySQL:** create a Railway project with a MySQL service (Free plan,
   $5/month credits, no card) or a TiDB Cloud Serverless cluster. Use its
   public endpoint (host, port, user, password) and make sure a database
   named `placetrack_db` exists there.
2. **Load schema + demo data into the hosted DB** (from this folder):

   ```powershell
   $env:DB_HOST = "<host>"; $env:DB_PORT = "<port>"
   $env:DB_USER = "<user>"; $env:DB_PASSWORD = "<password>"
   $env:DB_NAME = "placetrack_db"; $env:DB_SSL = "1"
   E:/claude-lab/hackkit/.venv/Scripts/python.exe database/init_remote.py
   ```

3. **Deploy the app:** on render.com choose *New + → Blueprint*, select
   `deeptech760-stack/placitrack-dbms`, fill the `DB_*` prompts with the same
   values from step 1 (`SECRET_KEY` is generated for you), then *Apply*.
   The live link is `https://placitrack-dbms.onrender.com` — log in with the
   demo accounts above; everything (apply, triggers, procedures) works.
   Free services sleep after 15 minutes idle and take ~1 minute to wake.

## Test

```powershell
E:/claude-lab/hackkit/.venv/Scripts/python.exe -m pytest tests -q
```

## Layout

```
placitrack/
├── app.py               Flask application (all routes)
├── templates/           Jinja pages for the three portals
├── static/style.css     Basic stylesheet
├── database/
│   ├── schema.sql       Tables, constraints, triggers, procedures, views
│   └── seed.py          Demo data loader (1 admin, 3 teachers, 30 students, 15 companies)
├── tests/test_app.py    Integration tests against the real MySQL database
└── report/              VTU-format mini project report (template_original.docx kept)
```

The report is `report/PlaciTrack_Mini_Project_Report.docx`.
