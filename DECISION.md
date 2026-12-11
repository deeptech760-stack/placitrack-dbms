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
