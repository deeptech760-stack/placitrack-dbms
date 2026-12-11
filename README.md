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
