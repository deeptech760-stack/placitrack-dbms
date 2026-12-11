"""Generate report diagrams (Chapter 3 + schema) as PNGs with matplotlib."""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "report", "figures")
os.makedirs(OUT, exist_ok=True)

INK = "#1a1a1a"
BLUE = "#123a5f"
LIGHT = "#e3ecf4"
LIGHT2 = "#f4f6f8"


def canvas(w=10, h=7):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, text, fs=11, bold=False, fc="white", tc=INK):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=fc, edgecolor=INK, lw=1.2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, color=tc, weight="bold" if bold else "normal", linespacing=1.35)


def band(ax, x, y, w, h, title):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=LIGHT2, edgecolor=BLUE, lw=1.6))
    ax.text(x + 0.18, y + h - 0.32, title, ha="left", va="center",
            fontsize=12, weight="bold", color=BLUE)


def arrow(ax, p1, p2, label=None, lx=None, ly=None, both=False, style=None, color=INK):
    a = FancyArrowPatch(p1, p2, arrowstyle=style or ("<|-|>" if both else "-|>"),
                        mutation_scale=16, color=color, lw=1.3,
                        shrinkA=2, shrinkB=2)
    ax.add_patch(a)
    if label:
        ax.text(lx if lx is not None else (p1[0] + p2[0]) / 2,
                ly if ly is not None else (p1[1] + p2[1]) / 2,
                label, ha="center", va="center", fontsize=9.5, color=color,
                bbox=dict(facecolor="white", edgecolor="none", pad=1.2))


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=300, bbox_inches="tight",
                facecolor="white")
    plt.close(fig)
    print("saved", name)


# --------------------------------------------------------------- Fig 3.1
def architecture():
    fig, ax = canvas(10, 8.0)
    for x, label in [(1.2, "Admin\n(placement cell)"), (4.0, "Teacher\n(faculty mentor)"),
                     (6.8, "Student")]:
        box(ax, x, 6.9, 2.1, 0.75, label, fs=11, fc=LIGHT)
    arrow(ax, (5.0, 6.9), (5.0, 6.45), "browser requests / responses", lx=7.6, ly=6.68, both=True)

    band(ax, 0.7, 5.1, 8.6, 1.55, "Presentation Tier — HTML pages (Jinja templates) + CSS")
    for x, t in [(1.0, "Home, Login,\nRegistration"), (3.7, "Admin pages:\nstudents, drives,\napplications"),
                 (6.5, "Teacher & student\ndashboards, tables,\nforms")]:
        box(ax, x, 5.22, 2.4, 0.95, t, fs=10)
    arrow(ax, (5.0, 5.1), (5.0, 4.75), "form submissions (HTTP POST)", lx=7.9, ly=4.92, both=True)

    band(ax, 0.7, 3.2, 8.6, 1.55, "Application Tier — Python Flask (app.py)")
    for x, t in [(1.0, "Routes & role checks\nby login role"),
                 (3.7, "Session login,\ninput validation,\neligibility verdict"),
                 (6.5, "PyMySQL queries,\nstored-procedure calls")]:
        box(ax, x, 3.32, 2.4, 0.95, t, fs=10)
    arrow(ax, (5.0, 3.2), (5.0, 2.85), "parameterised SQL queries", lx=7.9, ly=3.02, both=True)

    band(ax, 0.7, 1.0, 8.6, 1.85, "Data Tier — MySQL 8 database (placetrack_db)")
    for x, t in [(1.0, "Tables: app_user, teacher,\nstudent, company, drive,\napplication, offer, audit_log"),
                 (5.4, "Triggers, stored procedures\nand views guard and\nreport the data")]:
        box(ax, x, 1.15, 3.9, 1.15, t, fs=10)
    save(fig, "fig3_1_architecture.png")


# --------------------------------------------------------------- Fig 3.2
def admin_module():
    fig, ax = canvas(10, 6.4)
    box(ax, 0.4, 2.7, 1.9, 0.9, "Admin login\n(session role)", fs=11, bold=True, fc=LIGHT)
    box(ax, 3.0, 2.7, 2.1, 0.9, "Admin dashboard\npie charts, counts +\nteacher summary view", fs=10.5)
    arrow(ax, (2.3, 3.15), (3.0, 3.15), both=True)
    targets = [
        (2.3, "Manage students & teachers\nsearch, edit mentor / CGPA,\nadd teacher, delete student"),
        (1.75, "Manage companies & drives\nadd company / drive,\nopen-close-complete drive"),
        (1.2, "Update application status\napplied → shortlisted →\nselected → offered / rejected"),
        (0.65, "Reports page\nplacement-status view,\nteacher-summary view, audit log"),
    ]
    ys = [4.9, 3.85, 2.8, 1.75]
    for (y, (_, t)) in zip(ys, targets):
        box(ax, 6.0, y - 0.45, 3.6, 0.9, t, fs=10.5)
        arrow(ax, (5.1, 3.15), (6.0, y), both=False)
    ax.text(5.0, 0.75, "Status update to 'offered' fires trigger trg_after_application_update:\noffer row created and audit log written automatically.",
            ha="center", fontsize=10.5, style="italic")
    save(fig, "fig3_2_admin_module.png")


# --------------------------------------------------------------- Fig 3.3
def user_module():
    fig, ax = canvas(10, 7.2)
    # student column
    ax.text(2.5, 6.85, "Student portal", ha="center", fontsize=13, weight="bold", color=BLUE)
    steps_s = ["Register / Login", "Student dashboard\n(profile summary)",
               "View drives with eligibility\nverdict and reason",
               "Apply for a drive\n(trigger re-checks rule)",
               "My Applications\ntrack status and offer"]
    y = 5.9
    for i, t in enumerate(steps_s):
        box(ax, 0.6, y - 0.55, 3.8, 0.75, t, fs=10.5, fc=LIGHT if i == 0 else "white")
        if i:
            arrow(ax, (2.5, y + 1.12 - 0.55), (2.5, y + 0.20))
        y -= 1.12
    # teacher column
    ax.text(7.5, 6.85, "Teacher portal", ha="center", fontsize=13, weight="bold", color=BLUE)
    steps_t = ["Teacher login", "Teacher dashboard",
               "View my 10 mentees\n(sp_get_students_by_teacher)",
               "View applications\nmade by my mentees"]
    y = 5.9
    for i, t in enumerate(steps_t):
        box(ax, 5.6, y - 0.55, 3.8, 0.75, t, fs=10.5, fc=LIGHT if i == 0 else "white")
        if i:
            arrow(ax, (7.5, y + 1.12 - 0.55), (7.5, y + 0.20))
        y -= 1.12
    box(ax, 3.1, 0.25, 3.8, 0.7, "MySQL 8 database\n(placetrack_db)", fs=11, bold=True, fc=LIGHT)
    arrow(ax, (2.5, 0.87), (4.0, 0.95), "SQL reads / writes", lx=1.55, ly=0.6)
    arrow(ax, (7.5, 1.99), (5.9, 0.95), "SQL reads", lx=8.35, ly=1.45)
    save(fig, "fig3_3_user_module.png")


# --------------------------------------------------------------- Fig 3.4
def dfd0():
    fig, ax = canvas(10, 6.2)
    from matplotlib.patches import Circle
    for y, name in [(4.9, "Admin"), (3.1, "Teacher"), (1.3, "Student")]:
        box(ax, 0.3, y - 0.42, 1.9, 0.84, name, fs=12, bold=True, fc=LIGHT)
    c = Circle((5.0, 3.1), 1.25, facecolor="white", edgecolor=INK, lw=1.4)
    ax.add_patch(c)
    ax.text(5.0, 3.1, "0\nPlaciTrack\nsystem", ha="center", va="center",
            fontsize=12, weight="bold", linespacing=1.4)
    # data store: open rectangle (three lines)
    ax.plot([7.9, 9.6], [3.75, 3.75], color=INK, lw=1.4)
    ax.plot([7.9, 9.6], [2.45, 2.45], color=INK, lw=1.4)
    ax.plot([7.9, 7.9], [2.45, 3.75], color=INK, lw=1.4)
    ax.plot([8.15, 8.15], [2.45, 3.75], color=INK, lw=1.4)
    ax.text(8.9, 3.1, "D1\nMySQL\ndatabase", ha="center", va="center",
            fontsize=11, weight="bold", linespacing=1.35)
    flows = [
        ((2.2, 4.9), (3.95, 3.9), "credentials, drive &\ncompany details", 2.75, 4.75),
        ((3.95, 3.55), (2.2, 4.45), "all records, reports,\naudit log", 2.75, 3.85),
        ((2.2, 3.1), (3.8, 3.1), "login", 3.0, 3.42),
        ((3.8, 2.75), (2.2, 2.75), "mentee lists &\ntheir applications", 3.0, 2.42),
        ((2.2, 1.3), (3.95, 2.3), "application requests", 3.15, 1.3),
        ((3.95, 2.6), (2.2, 1.75), "eligible drives, status\n& offer information", 2.7, 2.1),
    ]
    for p1, p2, label, lx, ly in flows:
        arrow(ax, p1, p2, label, lx=lx, ly=ly)
    arrow(ax, (6.25, 3.35), (7.9, 3.35), "SQL queries  /  rows", lx=7.05, ly=3.68)
    arrow(ax, (7.9, 2.85), (6.25, 2.85), "", lx=7.05, ly=2.7)
    save(fig, "fig3_4_dfd0.png")


# --------------------------------------------------------------- Fig 4.2
def schema():
    fig, ax = canvas(11.3, 10.4)
    tables = {
        "app_user": ["user_id INT PK", "name VARCHAR(60)", "email VARCHAR(100) UQ",
                     "password_hash VARCHAR(255)", "role ENUM", "created_at DATETIME"],
        "teacher": ["teacher_id INT PK", "user_id INT FK→app_user", "employee_id VARCHAR(20) UQ",
                    "qualification VARCHAR(80)", "expertise VARCHAR(80)", "phone VARCHAR(15)"],
        "student": ["student_id INT PK", "user_id INT FK→app_user", "usn VARCHAR(20) UQ",
                    "teacher_id INT FK→teacher", "branch VARCHAR(50)", "cgpa DECIMAL(4,2)",
                    "active_backlogs INT", "admission_year INT"],
        "company": ["company_id INT PK", "company_name VARCHAR(80) UQ",
                    "sector VARCHAR(60)", "location VARCHAR(60)", "website VARCHAR(120)"],
        "drive": ["drive_id INT PK", "company_id INT FK→company", "role_title VARCHAR(80)",
                  "ctc_lpa DECIMAL(6,2)", "drive_date, deadline DATE",
                  "min_cgpa DECIMAL(4,2)", "max_backlogs INT", "status ENUM"],
        "application": ["application_id INT PK", "student_id INT FK→student",
                        "drive_id INT FK→drive", "status ENUM",
                        "applied_at DATETIME"],
        "offer": ["offer_id INT PK", "application_id INT FK→application UQ",
                  "offered_at DATETIME", "status ENUM"],
        "audit_log": ["log_id INT PK", "application_id INT FK (nullable)",
                      "student_id INT FK (nullable)", "action VARCHAR(20)",
                      "old_status VARCHAR(20)", "new_status VARCHAR(20)",
                      "action_at DATETIME"],
    }
    pos = {
        "app_user": (0.15, 7.3), "teacher": (3.6, 7.3), "student": (7.05, 7.3),
        "company": (0.15, 4.15), "drive": (3.6, 4.15), "application": (7.05, 4.15),
        "audit_log": (0.15, 0.9), "offer": (7.05, 0.9),
    }
    W, H = 3.2, 2.35
    centers = {}
    for name, cols in tables.items():
        x, y = pos[name]
        centers[name] = (x + W / 2, y + H / 2)
        ax.add_patch(Rectangle((x, y), W, H, facecolor="white", edgecolor=INK, lw=1.3))
        ax.add_patch(Rectangle((x, y + H - 0.42), W, 0.42, facecolor=LIGHT, edgecolor=INK, lw=1.3))
        ax.text(x + W / 2, y + H - 0.21, name, ha="center", va="center",
                fontsize=12, weight="bold", color=BLUE)
        ax.text(x + 0.14, y + H - 0.62, "\n".join(cols), ha="left", va="top",
                fontsize=8.6, linespacing=1.28)
    c = centers
    # horizontal FK arrows (row 1 and row 2)
    arrow(ax, (c["teacher"][0] - 1.6, 8.4), (c["app_user"][0] + 1.6, 8.4))
    arrow(ax, (c["student"][0] - 1.6, 8.4), (c["teacher"][0] + 1.6, 8.4))
    arrow(ax, (c["drive"][0] - 1.6, 5.3), (c["company"][0] + 1.6, 5.3))
    arrow(ax, (c["application"][0] - 1.6, 5.3), (c["drive"][0] + 1.6, 5.3))
    # vertical FK arrows
    arrow(ax, (c["application"][0], 6.5), (c["student"][0], 7.3), "student_id", lx=9.5, ly=6.9)
    arrow(ax, (c["offer"][0], 3.25), (c["application"][0], 4.15), "application_id", lx=9.65, ly=3.7)
    # student.user_id -> app_user routed above the top row
    ax.plot([8.65, 8.65, 1.75, 1.75], [9.65, 9.95, 9.95, 9.68], color=INK, lw=1.2)
    arrow(ax, (1.75, 9.68), (1.75, 9.66), "student.user_id", lx=5.2, ly=9.8)
    # audit_log FKs routed along the bottom and right side (dashed)
    ax.plot([1.2, 1.2, 10.5, 10.5], [0.9, 0.3, 0.3, 4.15], color=INK, lw=1.1, ls="--")
    arrow(ax, (10.5, 4.15), (10.27, 4.15), "audit_log.application_id", lx=8.2, ly=0.14)
    ax.plot([2.4, 2.4, 10.85, 10.85], [0.9, 0.58, 0.58, 7.3], color=INK, lw=1.1, ls="--")
    arrow(ax, (10.85, 7.3), (10.27, 7.3), "audit_log.student_id", lx=6.2, ly=0.72)
    save(fig, "fig4_2_schema.png")


# --------------------------------------------------------------- Fig 4.1 ER
def er_diagram():
    from matplotlib.patches import Polygon
    fig, ax = canvas(10.3, 9.9)
    W, H = 2.4, 1.55
    entities = {
        "APP_USER": (["user_id", "name", "email", "password_hash", "role"], (3.95, 8.2)),
        "TEACHER": (["teacher_id", "employee_id", "qualification", "expertise", "phone"], (0.3, 5.6)),
        "STUDENT": (["student_id", "usn", "teacher_id", "cgpa", "active_backlogs"], (3.95, 5.6)),
        "COMPANY": (["company_id", "company_name", "sector", "location"], (7.6, 5.6)),
        "APPLICATION": (["application_id", "student_id", "drive_id", "status", "applied_at"], (3.95, 2.9)),
        "DRIVE": (["drive_id", "role_title", "ctc_lpa", "min_cgpa", "status"], (7.6, 2.9)),
        "OFFER": (["offer_id", "application_id", "offered_at", "status"], (3.95, 0.5)),
    }
    boxes = {}
    for name, (attrs, (x, y)) in entities.items():
        boxes[name] = (x, y)
        ax.add_patch(Rectangle((x, y), W, H, facecolor="white", edgecolor=INK, lw=1.4))
        ax.add_patch(Rectangle((x, y + H - 0.38), W, 0.38, facecolor=LIGHT, edgecolor=INK, lw=1.4))
        ax.text(x + W / 2, y + H - 0.19, name, ha="center", va="center",
                fontsize=11, weight="bold", color=BLUE)
        for i, a in enumerate(attrs):
            ty = y + H - 0.62 - i * 0.19
            is_pk = a.endswith("_id") and i == 0
            ax.text(x + 0.14, ty, a, ha="left", va="center", fontsize=9.5,
                    weight="bold" if is_pk else "normal")
            if is_pk:
                ax.plot([x + 0.14, x + 0.14 + len(a) * 0.082], [ty - 0.075, ty - 0.075],
                        color=INK, lw=1.0)
    labels = {
        "LOGIN": ((5.15, 7.6), 1.15, 0.8),      # STUDENT <-> APP_USER (vertical)
        "LOGIN": ((5.15, 7.6), 1.15, 0.8),
    }
    diamonds = {
        "login_student": ("LOGIN", (5.15, 7.6)),
        "login_teacher": ("LOGIN", (3.3, 7.55)),
        "mentors": ("MENTORS", (3.3, 6.38)),
        "conducts": ("CONDUCTS", (8.8, 4.72)),
        "makes": ("MAKES", (5.15, 4.72)),
        "receives": ("RECEIVES", (6.75, 3.68)),
        "yields": ("YIELDS", (5.15, 2.42)),
    }
    dcenters = {}
    for key, (label, (cx, cy)) in diamonds.items():
        dcenters[key] = (cx, cy)
        pts = [(cx, cy + 0.4), (cx + 0.58, cy), (cx, cy - 0.4), (cx - 0.58, cy)]
        ax.add_patch(Polygon(pts, closed=True, facecolor="white", edgecolor=INK, lw=1.3))
        ax.text(cx, cy, label, ha="center", va="center", fontsize=7.5, weight="bold")
    C = boxes
    def line(p1, p2):
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=INK, lw=1.2)
    def card(text, x, y):
        ax.text(x, y, text, ha="center", va="center", fontsize=10, weight="bold",
                bbox=dict(facecolor="white", edgecolor="none", pad=0.8))
    # LOGIN student (vertical)
    line((5.15, C["STUDENT"][1] + H), (5.15, 7.2))
    line((5.15, 8.0), (5.15, 8.2))
    card("1", 4.78, 7.32); card("1", 4.78, 7.92)
    # LOGIN teacher (diagonal)
    line((2.3, 7.15), (2.78, 7.3)); line((3.72, 7.78), (4.4, 8.2))
    card("1", 2.5, 7.48); card("1", 4.18, 7.8)
    # MENTORS (horizontal TEACHER-STUDENT)
    line((C["TEACHER"][0] + W, 6.38), (2.72, 6.38)); line((3.88, 6.38), (C["STUDENT"][0], 6.38))
    card("1", 2.82, 6.64); card("N", 3.78, 6.64)
    # CONDUCTS (vertical COMPANY-DRIVE): COMPANY 1 conducts N drives
    line((8.8, C["DRIVE"][1] + H), (8.8, 4.34)); line((8.8, 5.1), (8.8, 5.6))
    card("N", 8.3, 4.52); card("1", 8.3, 5.38)
    # MAKES (vertical STUDENT-APPLICATION): STUDENT 1 makes N applications
    line((5.15, C["APPLICATION"][1] + H), (5.15, 4.34)); line((5.15, 5.1), (5.15, 5.6))
    card("N", 4.68, 4.52); card("1", 4.68, 5.38)
    # RECEIVES (horizontal DRIVE-APPLICATION)
    line((C["APPLICATION"][0] + W, 3.68), (6.17, 3.68)); line((7.33, 3.68), (C["DRIVE"][0], 3.68))
    card("N", 6.32, 3.92); card("1", 7.18, 3.92)
    # YIELDS (vertical APPLICATION-OFFER)
    line((5.15, C["OFFER"][1] + H), (5.15, 2.02)); line((5.15, 2.82), (5.15, C["APPLICATION"][1]))
    card("1", 4.82, 2.15); card("1", 4.82, 2.72)
    ax.text(5.15, 9.85, "Key attribute underlined.  Numbers on a relationship give its cardinality.",
            ha="center", fontsize=9.5, style="italic")
    save(fig, "fig4_1_er.png")


def er_diagram():
    """ER diagram v2: generous gaps, diamonds centred in each gap,
    connector lines drawn box-edge to diamond-vertex only."""
    from matplotlib.patches import Polygon
    fig, ax = canvas(11.0, 12.5)
    W, H = 2.2, 1.55
    entities = {
        "APP_USER": (["user_id", "name", "email", "password_hash", "role"], (4.3, 10.6)),
        "TEACHER": (["teacher_id", "employee_id", "qualification", "expertise", "phone"], (0.25, 7.35)),
        "STUDENT": (["student_id", "usn", "teacher_id", "cgpa", "active_backlogs"], (4.3, 7.35)),
        "COMPANY": (["company_id", "company_name", "sector", "location"], (8.35, 7.35)),
        "APPLICATION": (["application_id", "student_id", "drive_id", "status", "applied_at"], (4.3, 3.65)),
        "DRIVE": (["drive_id", "role_title", "ctc_lpa", "min_cgpa", "status"], (8.35, 3.65)),
        "OFFER": (["offer_id", "application_id", "offered_at", "status"], (4.3, 0.4)),
    }
    for name, (attrs, (x, y)) in entities.items():
        ax.add_patch(Rectangle((x, y), W, H, facecolor="white", edgecolor=INK, lw=1.4))
        ax.add_patch(Rectangle((x, y + H - 0.38), W, 0.38, facecolor=LIGHT, edgecolor=INK, lw=1.4))
        ax.text(x + W / 2, y + H - 0.19, name, ha="center", va="center",
                fontsize=11, weight="bold", color=BLUE)
        for i, a in enumerate(attrs):
            ty = y + H - 0.62 - i * 0.19
            is_pk = i == 0
            ax.text(x + 0.14, ty, a, ha="left", va="center", fontsize=9.5,
                    weight="bold" if is_pk else "normal")
            if is_pk:
                ax.plot([x + 0.14, x + 0.14 + len(a) * 0.082], [ty - 0.075, ty - 0.075],
                        color=INK, lw=1.0)

    def diamond(cx, cy, label):
        pts = [(cx, cy + 0.34), (cx + 0.52, cy), (cx, cy - 0.34), (cx - 0.52, cy)]
        ax.add_patch(Polygon(pts, closed=True, facecolor="white", edgecolor=INK, lw=1.3, zorder=3))
        ax.text(cx, cy, label, ha="center", va="center", fontsize=7.5,
                weight="bold", zorder=4)

    def seg(p1, p2):
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=INK, lw=1.2, zorder=2)

    def card(text, x, y):
        ax.text(x, y, text, ha="center", va="center", fontsize=10, weight="bold", zorder=5,
                bbox=dict(facecolor="white", edgecolor="none", pad=0.8))

    # LOGIN: STUDENT (bottom of APP_USER) 1:1, centred at y=9.75
    diamond(5.4, 9.75, "LOGIN")
    seg((5.4, 8.9), (5.4, 9.41)); seg((5.4, 10.09), (5.4, 10.6))
    card("1", 5.02, 9.15); card("1", 5.02, 10.34)
    # LOGIN: TEACHER (diagonal), diamond midway between the two attach points
    diamond(3.35, 9.75, "LOGIN")
    seg((2.3, 8.9), (3.35, 9.41)); seg((3.35, 10.09), (4.4, 10.6))
    card("1", 2.45, 9.3); card("1", 4.05, 10.12)
    # MENTORS: TEACHER 1 - STUDENT N
    diamond(3.37, 8.12, "MENTORS")
    seg((2.45, 8.12), (2.85, 8.12)); seg((3.89, 8.12), (4.3, 8.12))
    card("1", 2.65, 8.38); card("N", 4.1, 8.38)
    # CONDUCTS: COMPANY 1 - DRIVE N
    diamond(9.45, 6.27, "CONDUCTS")
    seg((9.45, 7.35), (9.45, 6.61)); seg((9.45, 5.93), (9.45, 5.2))
    card("1", 9.07, 6.98); card("N", 9.07, 5.56)
    # MAKES: STUDENT 1 - APPLICATION N
    diamond(5.4, 6.27, "MAKES")
    seg((5.4, 7.35), (5.4, 6.61)); seg((5.4, 5.93), (5.4, 5.2))
    card("1", 5.02, 6.98); card("N", 5.02, 5.56)
    # RECEIVES: DRIVE 1 - APPLICATION N
    diamond(7.42, 4.42, "RECEIVES")
    seg((6.5, 4.42), (6.9, 4.42)); seg((7.94, 4.42), (8.35, 4.42))
    card("N", 6.7, 4.68); card("1", 8.15, 4.68)
    # YIELDS: APPLICATION 1 - OFFER 1
    diamond(5.4, 2.8, "YIELDS")
    seg((5.4, 3.65), (5.4, 3.14)); seg((5.4, 2.46), (5.4, 1.95))
    card("1", 5.02, 3.39); card("1", 5.02, 2.2)
    ax.text(5.5, 12.35, "Key attribute underlined.  Numbers on a relationship give its cardinality.",
            ha="center", fontsize=9.5, style="italic")
    save(fig, "fig4_1_er.png")


def user_module_v2():
    fig, ax = canvas(10, 8.4)
    ax.text(2.5, 8.05, "Student portal", ha="center", fontsize=13, weight="bold", color=BLUE)
    ax.text(7.5, 8.05, "Teacher portal", ha="center", fontsize=13, weight="bold", color=BLUE)
    steps_s = ["Register / Login", "Student dashboard\n(profile summary)",
               "View drives with eligibility\nverdict and reason",
               "Apply for a drive\n(trigger re-checks rule)",
               "My Applications\ntrack status and offer"]
    steps_t = ["Teacher login", "Teacher dashboard",
               "View my 10 mentees\n(sp_get_students_by_teacher)",
               "View applications\nmade by my mentees"]
    tops = [7.6, 6.25, 4.9, 3.55, 2.2]
    for i, t in enumerate(steps_s):
        y = tops[i] - 0.72
        box(ax, 0.6, y, 3.8, 0.72, t, fs=10.5, fc=LIGHT if i == 0 else "white")
        if i:
            arrow(ax, (2.5, tops[i - 1] - 0.72), (2.5, tops[i]))
    for i, t in enumerate(steps_t):
        y = tops[i] - 0.72
        box(ax, 5.6, y, 3.8, 0.72, t, fs=10.5, fc=LIGHT if i == 0 else "white")
        if i:
            arrow(ax, (7.5, tops[i - 1] - 0.72), (7.5, tops[i]))
    box(ax, 3.2, 0.3, 3.6, 0.72, "MySQL 8 database\n(placetrack_db)", fs=11, bold=True, fc=LIGHT)
    arrow(ax, (2.5, 1.48), (4.1, 1.02), "SQL reads / writes", lx=1.35, ly=1.05)
    arrow(ax, (7.5, 2.83), (5.9, 1.02), "SQL reads", lx=8.3, ly=1.7)
    save(fig, "fig3_3_user_module.png")


def dfd0_v2():
    fig, ax = canvas(10.5, 6.2)
    from matplotlib.patches import Circle
    # external entities (left), centres y = 5.0 / 3.1 / 1.2
    for y, name in [(5.0, "Admin"), (3.1, "Teacher"), (1.2, "Student")]:
        box(ax, 0.3, y - 0.4, 1.9, 0.8, name, fs=12, bold=True, fc=LIGHT)
    c = Circle((5.2, 3.1), 1.25, facecolor="white", edgecolor=INK, lw=1.4, zorder=3)
    ax.add_patch(c)
    ax.text(5.2, 3.1, "0\nPlaciTrack\nsystem", ha="center", va="center",
            fontsize=12, weight="bold", linespacing=1.4, zorder=4)
    # data store D1 (right, open rectangle)
    ax.plot([8.1, 9.9], [3.7, 3.7], color=INK, lw=1.4)
    ax.plot([8.1, 9.9], [2.5, 2.5], color=INK, lw=1.4)
    ax.plot([8.1, 8.1], [2.5, 3.7], color=INK, lw=1.4)
    ax.plot([8.35, 8.35], [2.5, 3.7], color=INK, lw=1.4)
    ax.text(9.12, 3.1, "D1\nMySQL\ndatabase", ha="center", va="center",
            fontsize=11, weight="bold", linespacing=1.35)
    # Admin flows: bent lines, arrowheads at circle (out) and entity (back)
    ax.plot([2.2, 3.35], [5.22, 5.22], color=INK, lw=1.3)
    arrow(ax, (3.35, 5.22), (4.67, 4.23))
    ax.plot([4.4, 3.35], [4.06, 4.95], color=INK, lw=1.3)
    arrow(ax, (3.35, 4.95), (2.2, 4.95))
    ax.text(2.78, 5.52, "credentials, drive\n& company details", ha="center", fontsize=9.5)
    ax.text(2.8, 4.3, "all records, reports\n& audit log", ha="center", fontsize=9.5)
    # Teacher flows: straight horizontal pair
    arrow(ax, (2.2, 3.28), (3.98, 3.28))
    arrow(ax, (3.98, 2.92), (2.2, 2.92))
    ax.text(3.1, 3.52, "login", ha="center", fontsize=9.5)
    ax.text(3.1, 2.32, "mentee lists & their\napplications", ha="center", fontsize=9.5)
    # Student flows: bent lines, arrowheads at circle (out) and entity (back)
    ax.plot([2.2, 3.35], [1.38, 1.38], color=INK, lw=1.3)
    arrow(ax, (3.35, 1.38), (4.4, 2.14))
    ax.plot([4.67, 3.35], [1.97, 1.05], color=INK, lw=1.3)
    arrow(ax, (3.35, 1.05), (2.2, 1.05))
    ax.text(2.78, 1.72, "application\nrequests", ha="center", fontsize=9.5)
    ax.text(3.2, 0.48, "eligible drives, status\n& offer information", ha="center", fontsize=9.5)
    # Process <-> data store
    arrow(ax, (6.38, 3.32), (8.08, 3.32))
    arrow(ax, (8.08, 2.9), (6.38, 2.9))
    ax.text(7.22, 3.58, "SQL queries /\nrows returned", ha="center", fontsize=9.5)
    save(fig, "fig3_4_dfd0.png")


architecture()
admin_module()
user_module_v2()
dfd0_v2()
schema()
er_diagram()
print("all done")
