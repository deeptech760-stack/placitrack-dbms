# Decision — PlaciTrack DBMS Mini Project

Outcome: A placement tracker (Flask + MySQL) with a basic UI, plus a
complete VTU-format mini-project report with real screenshots, matching the app.

Artifact / state / risk: code + UI + report document / new folder `placitrack`,
derived from existing `E:\claude-lab\placement-tracker` / low risk, local only.

In scope:
- Portals: Admin, Teacher and Student login with one-click demo accounts
  (user clarified "2 views" = student portal + teacher portal, like demo accounts
  in the original app; admin portal added per role question).
- Fixed seed data: 3 teachers, 30 students (10 mentees under each teacher),
  15 companies, 15 drives (one per company), sample applications/offers.
- MySQL: ER model, 3NF schema, PK/FK/UNIQUE/CHECK/NOT NULL/DEFAULT constraints,
  3 triggers, 2 stored procedures, 2 SQL views, JOIN/GROUP BY/nested queries.
- Student apply flow with eligibility reason; admin status update; teacher
  mentee view via stored procedure; audit log written by triggers.
- Report: template followed chapter-by-chapter, guidance boxes removed,
  diagrams (architecture, module, DFD-0, ER, schema) and app screenshots added.

Out of scope: rounds table of the original app, bulk shortlist upload, email/
notifications, seasons/policy engine, PPO/off-campus offers, deployment.
Application status (applied -> shortlisted -> selected -> offered/rejected)
replaces per-round tracking in this mini version.

Constraints: Flask + Jinja + plain CSS (basic UI, per user); MySQL 8 via Docker
on port 3307 for local runs; no paid services; template margins/fonts kept.

Core gates:
- G1 understand: REA-style read of original schema/README -> simplified entities
- G2 evidence: template docx fully extracted (250 paras, 26 tables, 13 sections)
- G3 decide: Flask + PyMySQL + MySQL 8 (Docker) -> matches template Ch.5 exactly
- G4 minimal: single app.py, 8 tables, server-rendered pages; skipped: see above
- G5 design: basic UI per user instruction (accessibility kept: labels, contrast)
- G6 communicate: humanizer pass on report prose; matplotlib PNG diagrams for docx
- G7 verify: pytest/test-client run against real MySQL, Playwright screenshots,
  Word PDF conversion for page count + TOC page numbers

Assumptions:
- Guide: Dr. Suhas, Associate Professor (surname not given; used as given).
- Team: Deepanshu Chaudhary (1BY25CS083), Deeksha TR (USN left blank),
  Bhargavi (USN left blank), per user.
- Declaration semester corrected Fourth -> Third to match cover/course 1BCS303.
- Teacher/student/company names in seed data are demo records, not real people.

OVERRIDE (superseded): webapp-pipeline design-kit UI -> user instruction
"keep the UI basic" | reason at the time: DBMS viva focus. Superseded later by
the user: restyle with the design-kit (first ink-peach-hud, then corrected by
the user to crest-navy — no peach HUD) via the designer agent;
design-kit_check_design must pass. Flask/Jinja stack unchanged.
OVERRIDE: diagram-design HTML-first output -> PNG diagrams | reason: figures must
embed in the VTU docx template; academic black-on-white style used instead.

# Decision — Live link + database viewer (2026-12-14)

Outcome: The public repo gets a real working link (login works) on a free
host, and the SQL database can be viewed/run from the browser locally.

Artifact / state / risk: existing repo `placitrack-dbms` (public) / deploy +
public-facing change / reversible (Render service can be deleted; repo stays).

In scope:
- Public Flask app `E:\claude-lab\placitrack` (not the private Next.js tracker).
- Full backend on Render free web service: real login, apply flow, triggers,
  stored procedures, views. Demo logins stay live (user: "let them login").
- Hosted MySQL reached via existing `DB_*` env vars (`database/init_remote.py`
  creates schema + seed on the hosted DB; no shell needed on the host).
- Local database viewer: phpMyAdmin service in `docker-compose.yml`
  (http://localhost:8080) + SQL-tab cheat sheet in README.

Out of scope: GitHub Pages static snapshot (user chose real backend);
migrating MySQL->Postgres; paid plans; securing demo credentials for real users.

Constraints: no paid APIs/tiers. Render free web service spins down after
15 min idle (~1 min wake), 750 free hours/month (render.com/docs/free,
fetched 2026-12-14). I cannot create the Render/Railway accounts — the user
connects the blueprint and creates the free MySQL (one-time clicks).

Core gates:
- G1 understand: app.py/seed.py/schema.sql read; both env-driven already.
- G2 evidence: render.com/pricing + /docs/free fetched 2026-12-14.
- G3 decide: Render web (free) + external free MySQL -> see OVERRIDE.
- G4 minimal: gunicorn + Procfile + render.yaml + init_remote.py + phpMyAdmin
  service; skipped: static snapshot, Postgres port, auth hardening.
- G7 verify: Docker MySQL + phpMyAdmin locally, init_remote against scratch
  DB, pytest suite, gunicorn boot + curl login page.

OVERRIDE: Render-hosted MySQL -> external free MySQL (Railway/TiDB) via DB_*
env vars | reason: Render pricing page (fetched 2026-12-14) offers free web
services + Postgres + Key Value only; no managed MySQL exists there.

# Update — presenting locally (2026-12-14, same day)

Outcome for presenting: README rewritten with screenshots from the local run
(`docs/images/`, Playwright capture of home, login and all three portals).
At the user's request the live-page presenting was dropped: nothing is
deployed (no Vercel, Render blueprint never connected), so the README now
documents running on localhost port 5000 (`Presenting locally` section)
instead of a hosted URL. Render files (`render.yaml`, `Procfile`,
`database/init_remote.py`) stay in the repo, unused for now.
