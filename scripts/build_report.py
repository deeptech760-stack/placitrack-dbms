"""Build PlaciTrack_Mini_Project_Report.docx from template_original.docx.

Edits the template in place (sections, headers, footers and styles preserved):
deletes the instruction page and every Guidance paragraph, fills all chapters,
inserts generated diagrams and app screenshots, expands tables for all
7 constraint-description tables, normalization example and 13 screenshots.
Page numbers in TOC/LOF/LOT are filled in a second pass (update_toc.py)
after a Word PDF conversion fixes the real pagination.
"""
import copy
import os

import docx
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "report", "template_original.docx")
DST = os.path.join(ROOT, "report", "PlaciTrack_Mini_Project_Report.docx")
FIG = os.path.join(ROOT, "report", "figures")
SHOT = os.path.join(ROOT, "report", "screenshots")

TITLE = "PLACITRACK"
TEAM = [("Deepanshu Chaudhary", "1BY25CS083"), ("Deeksha TR", ""), ("Bhargavi", "")]
GUIDE = "Dr. Suhas"
GUIDE_DESIG = "Associate Professor"

doc = docx.Document(SRC)
ORIG_TABLES = list(doc.tables)  # capture before inserting any new tables

# ------------------------------------------------------------ helpers


def _clean_rpr(r_el):
    rPr = r_el.find(qn("w:rPr"))
    if rPr is None:
        return None
    rPr = copy.deepcopy(rPr)
    for tag in ("w:highlight", "w:shd"):
        for el in rPr.findall(qn(tag)):
            rPr.remove(el)
    return rPr


def set_para(para, segments):
    """Replace paragraph contents. segments: str or [(text, bold, italic)]."""
    if isinstance(segments, str):
        segments = [(segments, False, False)]
    pPr = para._p.find(qn("w:pPr"))
    src_rpr = None
    if para.runs:
        src_rpr = _clean_rpr(para.runs[0]._r)
    for child in list(para._p):
        if child is not pPr:
            para._p.remove(child)
    if pPr is not None:
        for el in pPr.findall(qn("w:shd")):
            pPr.remove(el)
    for text, bold, italic in segments:
        run = para.add_run(text)
        if src_rpr is not None:
            run._r.insert(0, copy.deepcopy(src_rpr))
        run.bold = bold
        run.italic = italic
    return para


def find_para(starts):
    for p in doc.paragraphs:
        if p.text.strip().startswith(starts):
            return p
    raise KeyError(f"paragraph not found: {starts!r}")


def find_para_by_element(el):
    for p in doc.paragraphs:
        if p._p is el:
            return p
    raise KeyError("inserted paragraph not found")


def find_table_by_element(el):
    for t in doc.tables:
        if t._tbl is el:
            return t
    raise KeyError("inserted table not found")


def delete_para(para):
    para._p.getparent().remove(para._p)


def insert_para_after(src_para, segments):
    new_el = copy.deepcopy(src_para._p)
    src_para._p.addnext(new_el)
    new_para = find_para_by_element(new_el)
    set_para(new_para, segments)
    return new_para


def insert_para_after_tbl(anchor_el, src_para, segments):
    new_el = copy.deepcopy(src_para._p)
    anchor_el.addnext(new_el)
    new_para = find_para_by_element(new_el)
    set_para(new_para, segments)
    return new_para


def unnumber(para):
    """Strip list numbering/indent inherited from a copied list paragraph."""
    pPr = para._p.get_or_add_pPr()
    for tag in ("w:numPr", "w:ind"):
        for el in pPr.findall(qn(tag)):
            pPr.remove(el)
    return para


def page_break_before(tbl_el, src_para):
    new_el = copy.deepcopy(src_para._p)
    tbl_el.addprevious(new_el)
    para = find_para_by_element(new_el)
    set_para(para, "")
    para.add_run().add_break(WD_BREAK.PAGE)
    return para


def insert_table_after(anchor_el, template_table, rows, cols):
    new_el = copy.deepcopy(template_table._tbl)
    anchor_el.addnext(new_el)
    return find_table_by_element(new_el)


def set_cell(cell, text, bold=False, size=10.5, italic=False):
    tc = cell._tc
    first_p = cell.paragraphs[0]._p if cell.paragraphs else None
    for p in list(cell.paragraphs)[1:]:
        tc.remove(p._p)
    para = cell.paragraphs[0]
    set_para(para, [(text, bold, italic)])
    for r in para.runs:
        r.font.size = Pt(size)
        r.font.name = "Times New Roman"
    return para


def rebuild_rows(table, rows, size=10.5):
    """Keep header row, delete the rest, add one row per data tuple."""
    tbl = table._tbl
    for tr in list(tbl.tr_lst)[1:]:
        tbl.remove(tr)
    for row_data in rows:
        row = table.add_row()
        for i, val in enumerate(row_data):
            set_cell(row.cells[i], val, size=size)


def set_header_row(table, labels, size=10.5):
    for i, label in enumerate(labels):
        set_cell(table.rows[0].cells[i], label, bold=True, size=size)


def _set_cant_split(cell):
    """Keep a figure table row intact on one page (no split across pages)."""
    tr = cell._tc.getparent()
    trPr = tr.get_or_add_trPr()
    for el in trPr.findall(qn("w:cantSplit")):
        trPr.remove(el)
    order = ["cnfStyle", "divId", "gridBefore", "gridAfter", "wBefore", "wAfter",
             "cantSplit", "trHeight", "tblHeader", "tblCellSpacing", "jc",
             "hidden", "ins", "del"]
    cant = trPr.makeelement(qn("w:cantSplit"), {})
    cant.set(qn("w:val"), "true")
    for child in trPr:
        tag = child.tag.split("}")[1]
        if tag in order and order.index(tag) > order.index("cantSplit"):
            child.addprevious(cant)
            break
    else:
        trPr.append(cant)


def set_picture(cell, path, width=6.0):
    tc = cell._tc
    for p in list(cell.paragraphs)[1:]:
        tc.remove(p._p)
    para = cell.paragraphs[0]
    set_para(para, "")
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = para.add_run()
    run.add_picture(path, width=Inches(width))
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    # template figure rows may carry a fixed (exact) height that would clip a
    # tall diagram inside the cell; drop it so the row grows with the image
    trPr = cell._tc.getparent().get_or_add_trPr()
    for el in trPr.findall(qn("w:trHeight")):
        trPr.remove(el)
    _set_cant_split(cell)


def new_table_like(anchor_el, src_table, n_rows, n_cols):
    """Insert a copy of src_table (borders/style) after anchor, resized."""
    new_el = copy.deepcopy(src_table._tbl)
    # drop all rows
    for tr in list(new_el.tr_lst):
        new_el.remove(tr)
    anchor_el.addnext(new_el)
    table = find_table_by_element(new_el)
    # python-docx add_row needs at least the grid; rebuild via _new_table is
    # complex, so instead grow from the copied (now empty) table element:
    from docx.table import Table
    return table


def make_table_after(anchor_el, src_table, rows, cols):
    """Create a fresh table (copying tblPr of src_table), insert after anchor."""
    table = doc.add_table(rows=rows, cols=cols)
    new_tbl = table._tbl
    src_tbl_pr = src_table._tbl.tblPr
    if src_tbl_pr is not None and new_tbl.tblPr is not None:
        new_tbl.replace(new_tbl.tblPr, copy.deepcopy(src_tbl_pr))
    new_tbl.getparent().remove(new_tbl)
    anchor_el.addnext(new_tbl)
    table = find_table_by_element(new_tbl)
    for row in table.rows:
        for cell in row.cells:
            set_cell(cell, "")
    return table


def code_table(table, code):
    cell = table.cell(0, 0)
    tc = cell._tc
    for p in list(cell.paragraphs)[1:]:
        tc.remove(p._p)
    lines = code.strip("\n").split("\n")
    for i, line in enumerate(lines):
        para = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
        if i == 0:
            set_para(para, "")
        para.paragraph_format.space_after = Pt(0)
        para.paragraph_format.space_before = Pt(0)
        para.paragraph_format.line_spacing = 1.0
        run = para.add_run(line if line else " ")
        run.font.name = "Consolas"
        run.font.size = Pt(8.5)


# ------------------------------------------------- 1. delete instruction page
body = doc.element.body
for el in list(body.iterchildren())[:14]:
    body.remove(el)

# ------------------------------------------------- 2. delete guidance paras
for p in list(doc.paragraphs):
    if p.text.strip().startswith("Guidance:"):
        delete_para(p)

# ------------------------------------------------- 3. headers: project title
for section in doc.sections:
    for para in section.header.paragraphs:
        if "[Project Title]" in para.text:
            set_para(para, para.text.replace("[Project Title]", TITLE))

# ------------------------------------------------- 4. cover page
set_para(find_para("“[PROJECT TITLE"), f"“{TITLE} – PLACEMENT TRACKER SYSTEM”")
set_para(find_para("[Dr. Guide Name]"), GUIDE)
set_para(find_para("[Designation], Dept"), f"{GUIDE_DESIG}, Dept. of CSE, BMSIT&M")

cover_table = ORIG_TABLES[0]
# ensure 3 rows by copying an existing row (keeps borderless, centred style)
while len(cover_table.rows) < 3:
    cover_table._tbl.append(copy.deepcopy(cover_table.rows[1]._tr))
set_cell(cover_table.cell(0, 0), TEAM[0][0], size=12)
set_cell(cover_table.cell(0, 1), f"USN: {TEAM[0][1]}", size=12)
set_cell(cover_table.cell(1, 0), TEAM[1][0], size=12)
set_cell(cover_table.cell(1, 1), "", size=12)
set_cell(cover_table.cell(2, 0), TEAM[2][0], size=12)
set_cell(cover_table.cell(2, 1), "", size=12)

# ------------------------------------------------- 5. certificate
cert = find_para("This is to certify")
set_para(cert,
         "This is to certify that the Mini Project entitled "
         f"“{TITLE} – Placement Tracker System” is a bonafide work carried out by "
         "Deepanshu Chaudhary (1BY25CS083), Deeksha TR (USN: __________) and "
         "Bhargavi (USN: __________) in partial fulfilment of the requirements of "
         "the Database Management Systems (1BCS303) for the award of the degree "
         "of Bachelor of Engineering in Computer Science and Engineering of "
         "Visvesvaraya Technological University, Belagavi, during the academic "
         "year 2026–2027. It is certified that all corrections and suggestions "
         "indicated for internal assessment have been incorporated in the report. "
         "The mini project report has been approved as it satisfies the academic "
         "requirements in respect of mini project work prescribed for the said degree.")

sig_table = ORIG_TABLES[1]
for row in sig_table.rows:
    for cell in row.cells:
        for para in cell.paragraphs:
            if "Prof. Guide Name" in para.text:
                set_para(para, para.text.replace("[Prof. Guide Name]", GUIDE))
            if "[Designation]" in para.text:
                set_para(para, para.text.replace("[Designation]", GUIDE_DESIG))
            if "[Dr. Satish Kumar T]" in para.text:
                set_para(para, para.text.replace("[Dr. Satish Kumar T]", "Dr. Satish Kumar T"))

# ------------------------------------------------- 6. declaration
decl1 = find_para("We, [Student Name 1]")
set_para(decl1,
         "We, Deepanshu Chaudhary (1BY25CS083), Deeksha TR (USN: __________) and "
         "Bhargavi (USN: __________), students of the Third Semester, Department "
         "of Computer Science and Engineering, BMS Institute of Technology & "
         "Management, Bengaluru, hereby declare that the Mini Project entitled "
         f"“{TITLE} – Placement Tracker System” has been carried out by us under "
         f"the guidance of {GUIDE}, {GUIDE_DESIG}, Department of Computer Science "
         "and Engineering, and submitted in partial fulfilment of the requirements "
         "of the Database Management Systems (1BCS303) of Visvesvaraya "
         "Technological University, Belagavi, during the academic year 2026–2027.")
set_para(find_para("Date: [DD/MM/YYYY]"), "Date: __________")

decl_table = ORIG_TABLES[3]
while len(decl_table.rows) < 4:
    decl_table.add_row()
for i, (name, usn) in enumerate(TEAM, start=1):
    set_cell(decl_table.cell(i, 0), name)
    set_cell(decl_table.cell(i, 1), usn)
    set_cell(decl_table.cell(i, 2), "")
    set_cell(decl_table.cell(i, 3), "")

# ------------------------------------------------- 7. acknowledgement
for starts, new_text in [
    ("We are grateful to [Dr. Sanjay H A]",
     "We are grateful to Dr. Sanjay H A, Principal, BMS Institute of Technology & "
     "Management, for providing an excellent environment and the facilities needed for this work."),
    ("We sincerely thank [Dr. Satish Kumar T]",
     "We sincerely thank Dr. Satish Kumar T, Professor and Head, Department of "
     "Computer Science and Engineering, for the constant encouragement and support."),
    ("We express our deep gratitude",
     f"We express our deep gratitude to our guide, {GUIDE}, {GUIDE_DESIG}, Department "
     "of Computer Science and Engineering, for the valuable guidance, suggestions "
     "and encouragement throughout the course of this project."),
]:
    set_para(find_para(starts), new_text)

p1 = find_para("[Student Name 1]")
set_para(p1, TEAM[0][0])
p2 = find_para("[Student Name 2]")
set_para(p2, TEAM[1][0])
p3 = insert_para_after(p2, TEAM[2][0])

# ------------------------------------------------- 8. abstract (250-300 words)
abs1 = find_para("[Paragraph 1")
abs2 = find_para("[Paragraph 2")
abs3 = find_para("[Paragraph 3")
set_para(abs1,
         "Placement work in most colleges is still tracked in spreadsheets and on "
         "chat groups. The placement cell keeps separate files for student details, "
         "company drives and application status, so the same information is typed "
         "many times and the copies soon disagree. Students ask the same questions "
         "every week: am I eligible for this company, why was I rejected, and when "
         "is the next round?Checking eligibility by hand against CGPA and backlog "
         "records takes time and errors are common. A single database is needed so "
         "that each student, company, drive and application is stored once and "
         "every screen works from that one record.")
set_para(abs2,
         f"The {TITLE} Placement Tracker is a database driven web application "
         "built with HTML, CSS and Jinja templates for the front end, Python Flask "
         "for the application layer and MySQL 8 as the database. It has three "
         "portals. The admin portal manages students, teachers, companies and "
         "drives and updates application status. The teacher portal shows a faculty "
         "member the ten students mentored by them and their applications. The "
         "student portal shows each drive with an eligibility verdict and the "
         "reason behind it, and lets the student apply and follow the status. "
         "Seed data holds 3 teachers, 30 students and 15 companies.")
set_para(abs3,
         "The database was designed with an entity relationship model and "
         "normalised up to 3NF into eight tables. Primary keys, foreign keys, "
         "unique and check constraints keep the data valid, and a unique key on "
         "student and drive stops duplicate applications. Three triggers enforce "
         "eligibility at insert time, write an audit log of every status change "
         "and create an offer row when an application reaches the offered state. "
         "Two stored procedures return a teacher's mentees and a drive's "
         "applicants, and two views summarise placement by student and by teacher. "
         "Integration tests against the live database pass.")
words = len(" ".join([abs1.text, abs2.text, abs3.text]).split())
print("abstract words:", words)
set_para(find_para("Keywords:"), "Keywords: DBMS, MySQL, ER Model, Normalisation, Triggers, Stored Procedures, Flask")

# ------------------------------------------------- 9. Chapter 1
p = find_para('[The “Project Title” is a database application')
set_para(p,
         f"{TITLE} is a database application for campus placements. It stores the "
         "records of students, the teachers who mentor them, the companies that "
         "visit, the drives they conduct and the applications students make. A "
         "student logs in, sees the list of drives, and gets a clear verdict for "
         "each drive: eligible, not eligible with the reason, closed, or already "
         "applied. Applying takes one click. The placement cell updates the status "
         "of each application as a drive progresses, and the student follows that "
         "status on their pages.")
p_intro2 = insert_para_after(p,
         "Each teacher in the system mentors ten students. A teacher login shows "
         "only those ten mentees, their CGPA and backlogs, how many applications "
         "each has made and whether any offer has come through. This keeps "
         "mentoring work in the same system as the placement records instead of in "
         "a separate register. The admin keeps the master data: student and "
         "teacher accounts, companies, drives with their eligibility criteria, and "
         "the status of every application.")
insert_para_after(p_intro2,
         "The system is sized for a class demonstration. Interview round "
         "scheduling, bulk shortlist upload and season policies are kept out "
         "of scope here and are listed as future enhancements in Section 8.2. "
         "The data volume is fixed at 3 teachers, 30 students and 15 companies "
         "so that every table and report can be checked by hand during a viva.")

bullets = [
    ("[To replace the manual, paper-based process",
     "To replace the manual, spreadsheet based process of tracking placements with one centralised MySQL database."),
    ("[To reduce errors, duplication and delays",
     "To reduce errors, duplication and delays in checking eligibility and updating application status."),
    ("[To give users quick and secure access",
     "To give students, teachers and the placement cell quick access to the records they need, each through their own login."),
    ("[To generate reports/statistics",
     "To generate placement reports by student and by teacher from database views, without spreadsheet work."),
]
last_bullet = None
for starts, text in bullets:
    bp = find_para(starts)
    set_para(bp, text)
    last_bullet = bp
last_bullet = insert_para_after(last_bullet,
    "To let a teacher review the placement progress of the ten students mentored by them.")
insert_para_after(last_bullet,
    "To keep an audit log of every application status change, written automatically by database triggers.")

p_prob2 = set_para(find_para("[At present,"),
         "At present, placement tracking is managed with spreadsheets and chat "
         "groups. Student details, drive details and application status live in "
         "different files, so a CGPA correction has to be made in every copy and "
         "the copies drift apart. Eligibility for a drive is checked by hand "
         "against CGPA and backlog limits, which is slow and easy to get wrong. "
         "Students cannot see why they are not eligible, and teachers have no "
         "single view of their mentees.")
p_prob2 = insert_para_after(p_prob2,
         "The aim of this project is to design and implement a database driven "
         "system that stores each record once, checks eligibility with a stated "
         "reason, prevents duplicate applications, and produces placement reports "
         "from SQL views. Database features such as constraints, triggers and "
         "stored procedures carry the rules, so the data stays correct even if a "
         "request bypasses the web page.")

objectives = [
    ("[To design an ER model", "To design an ER model and a normalised relational schema (up to 3NF) for students, teachers, companies, drives, applications and offers."),
    ("[To implement the database in MySQL", "To implement the database in MySQL 8 with primary key, foreign key, unique, check, not null and default constraints."),
    ("[To develop a user-friendly front end", "To develop a simple front end for the admin, teacher and student portals covering insert, update, delete, search and status tracking."),
    ("[To implement triggers and stored procedures", "To implement triggers for eligibility checking, audit logging and offer creation, and stored procedures for teacher mentees and drive applicants."),
    ("[To provide secure login", "To provide secure login for the three roles with hashed passwords, and to restrict each portal to its own records."),
]
for starts, text in objectives:
    set_para(find_para(starts), text)

set_para(find_para("Scope: [Describe"),
         "Scope: The system covers one placement season for a fixed group of "
         "3 teachers, 30 students (10 mentored by each teacher) and 15 companies. "
         "The admin manages student, teacher, company and drive records and "
         "updates application status. A teacher views their mentees and their "
         "applications. A student registers, views drives with eligibility "
         "verdicts, applies, and tracks application and offer status. Reports "
         "come from two SQL views, and every status change is audit logged.")
set_para(find_para("Limitations: [Describe"),
         "Limitations: Interview rounds are not modelled as separate records; "
         "progress is shown through the application status (applied, shortlisted, "
         "selected, offered, rejected). There is no resume upload, no email or "
         "SMS notification, no bulk shortlist upload and no online payment. "
         "Authentication is a simple session login with one role per account, and "
         "the application is meant to run locally for a class demo.")

# ------------------------------------------------- 10. Chapter 2
frs = [
    ("User Registration and Login:",
     [("Student Registration and Login: ", True, False),
      ("The system shall allow new students to register with name, email, password, USN, mentor teacher, CGPA and backlogs. Existing users log in with email and password and are redirected to the portal for their role. Wrong credentials are rejected with an error message, and passwords are stored only as hashes.", False, False)]),
    ("Manage [Entity 1]:",
     [("Manage Students and Teachers: ", True, False),
      ("The administrator shall be able to search students by name or USN, edit CGPA, backlogs and mentor teacher, and delete a student account. The administrator shall also add teachers with employee ID, qualification and expertise.", False, False)]),
    ("Manage [Entity 2]:",
     [("Manage Companies and Drives: ", True, False),
      ("The administrator shall be able to add companies and create drives with role, CTC, drive date, deadline, minimum CGPA and maximum backlogs. A drive status (open, closed, completed) can be changed at any time.", False, False)]),
    ("Search and Filter:",
     [("Apply and Track Applications: ", True, False),
      ("A student shall see every drive with an eligibility verdict and its reason, and shall be able to apply for eligible drives. The database shall allow only one application per student per drive. Application status shall be visible to the student, the mentor teacher and the admin.", False, False)]),
    ("Transactions: [e.g.",
     [("Status Updates and Offers: ", True, False),
      ("The administrator shall update application status through applied, shortlisted, selected and offered or rejected. When the status becomes offered, a trigger shall create the offer record and log the change automatically.", False, False)]),
    ("Reports: The system shall generate",
     [("Search and Reports: ", True, False),
      ("Users shall search students by name or USN and filter applications by status or drive. The system shall generate reports from the views v_student_placement_status and v_teacher_summary, and show the trigger written audit log. The admin and teacher dashboards shall also show pie charts for placed versus unplaced students and for students by selection stage (applied, shortlisted, selected, offered, rejected, no application), computed for all students in the admin portal and only for mentees in the teacher portal.", False, False)]),
]
for starts, segs in frs:
    set_para(find_para(starts), segs)

hw = ORIG_TABLES[7]
set_header_row(hw, ["Component", "Minimum Requirement"])
rebuild_rows(hw, [
    ["Processor", "Intel Core i3 or AMD Ryzen 3 (or equivalent)"],
    ["RAM", "8 GB"],
    ["Hard Disk", "10 GB free space (for Docker images and the MySQL data volume)"],
    ["Input/Output Devices", "Keyboard, mouse and monitor"],
])

sw = ORIG_TABLES[8]
set_header_row(sw, ["Component", "Specification"])
rebuild_rows(sw, [
    ["Operating System", "Windows 11 (development machine)"],
    ["Front End", "HTML5, CSS3 and Jinja2 templates served by Flask; no JavaScript framework"],
    ["Back End / Server-side", "Python 3.11 with Flask 3 and PyMySQL"],
    ["Database", "MySQL 8.4 (Docker container, port 3307)"],
    ["IDE / Tools", "Visual Studio Code, Docker Desktop, MySQL command line client"],
    ["Web Browser", "Google Chrome or Microsoft Edge (current version)"],
])

# ------------------------------------------------- 11. Chapter 3 and figures
set_para(find_para("Existing system: [Describe"),
         "Existing system: Placement records are kept in separate spreadsheets for "
         "students, drives and applications, and shortlists are shared over chat "
         "groups. The same student data is typed into many files, so copies "
         "disagree after any correction. Checking whether a student meets a "
         "drive's CGPA and backlog criteria is done by eye, status updates have "
         "to be typed into every file, and there is no history of who changed "
         "what. Producing a branch or teacher wise placement list means filtering "
         "spreadsheets by hand.")
set_para(find_para("Proposed system: [Describe"),
         "Proposed system: PlaciTrack stores each record once in a normalised "
         "MySQL database. Students, teachers, companies and drives are master "
         "tables; applications link a student to a drive. Eligibility is checked "
         "in the application and again by a BEFORE INSERT trigger, so an "
         "ineligible application cannot be stored. Foreign keys with defined "
         "delete actions prevent orphan records, and unique keys prevent "
         "duplicate applications. Status changes write audit log rows through "
         "triggers, offers are created automatically, and reports come from SQL "
         "views. Each role sees only its own portal.")

arch_para = find_para("The system follows a three-tier architecture")
set_para(arch_para, arch_para.text)  # unchanged except normalised by set_para
set_picture(ORIG_TABLES[9].cell(0, 0), os.path.join(FIG, "fig3_1_architecture.png"), width=4.8)

set_para(find_para("[After logging in, the administrator"),
         "After logging in as admin, the placement cell reaches a dashboard with "
         "placement pie charts for all students, counts and the teacher summary "
         "view. From there the admin manages "
         "students and teachers (searching students by name or USN, editing CGPA, "
         "backlogs and mentor, adding teachers, deleting a student account), "
         "manages companies and drives (adding companies, creating drives with "
         "eligibility criteria and changing drive status), and updates each "
         "application through its states. Setting the status to offered fires "
         "the update trigger, which writes the audit log and creates the offer. "
         "The reports page shows both views and the audit log. Fig. 3.2 summarises "
         "the admin module.")
set_picture(ORIG_TABLES[10].cell(0, 0), os.path.join(FIG, "fig3_2_admin_module.png"), width=4.8)

set_para(find_para("[After logging in, a user can view"),
         "The user module covers the student and teacher portals. A student "
         "registers or logs in, sees a dashboard with CGPA, backlogs and mentor, "
         "views every drive with an eligibility verdict and applies in one click. "
         "The My Applications page shows the status of each application and any "
         "offer. A teacher logs in and sees the ten students mentored by them "
         "(returned by the stored procedure sp_get_students_by_teacher) with "
         "their CGPA, backlog, application and offer counts, plus the "
         "applications those students have made. The teacher dashboard pie "
         "charts use only the mentee records, so a teacher's placed count "
         "covers their own ten students. Fig. 3.3 shows both flows.")
set_picture(ORIG_TABLES[11].cell(0, 0), os.path.join(FIG, "fig3_3_user_module.png"), width=4.4)

set_para(find_para("[Fig. 3.4 shows the Level-0"),
         "Fig. 3.4 shows the Level-0 Data Flow Diagram (context diagram) of the "
         "system. The three external entities are Admin, Teacher and Student. "
         "The admin sends credentials and company and drive details and receives "
         "all records, reports and the audit log. The teacher logs in and "
         "receives the list of mentees with their application status. The "
         "student sends application requests and receives eligible drives, "
         "status updates and offer information. All data is read from and "
         "written to the single data store D1, the MySQL database, through SQL "
         "queries.")
set_picture(ORIG_TABLES[12].cell(0, 0), os.path.join(FIG, "fig3_4_dfd0.png"), width=4.4)

# ------------------------------------------------- 12. Chapter 4
p41 = find_para("An Entity Relationship (ER) diagram represents")
set_para(p41,
         "An Entity Relationship (ER) diagram represents the entities of the "
         "system, their attributes and the relationships among them, along with "
         "cardinality ratios and participation constraints. Fig. 4.1 shows the "
         f"ER diagram of the {TITLE} system. Entities are drawn as rectangles "
         "with their attributes listed inside and the key attribute underlined; "
         "relationships are diamonds labelled with the cardinality on each side. "
         "The model follows the entity relationship approach described in [2] "
         "and [3]. One teacher mentors many students, one company conducts many "
         "drives, and a student makes many applications, each for one drive. An "
         "application yields at most one offer. Each teacher and student also "
         "has exactly one login account in APP_USER.")
set_picture(ORIG_TABLES[13].cell(0, 0), os.path.join(FIG, "fig4_1_er.png"), width=5.7)
page_break_before(ORIG_TABLES[13]._tbl, p41)

ent_table = ORIG_TABLES[14]
set_header_row(ent_table, ["Entity", "Attributes (Primary key underlined/bold)", "Relationships"], size=10)
rebuild_rows(ent_table, [
    ["APP_USER", "user_id (PK), name, email, password_hash, role, created_at", "Login account for one TEACHER or STUDENT (1:1)"],
    ["TEACHER", "teacher_id (PK), user_id (FK), employee_id, qualification, expertise, phone", "MENTORS STUDENT (1:N)"],
    ["STUDENT", "student_id (PK), user_id (FK), usn, teacher_id (FK), branch, cgpa, active_backlogs, phone, admission_year", "MAKES APPLICATION (1:N); mentored by TEACHER"],
    ["COMPANY", "company_id (PK), company_name, sector, location, website", "CONDUCTS DRIVE (1:N)"],
    ["DRIVE", "drive_id (PK), company_id (FK), role_title, ctc_lpa, drive_date, deadline, min_cgpa, max_backlogs, status, description", "RECEIVES APPLICATION (1:N)"],
    ["APPLICATION", "application_id (PK), student_id (FK), drive_id (FK), status, applied_at", "YIELDS OFFER (1:1); recorded in AUDIT_LOG"],
    ["OFFER", "offer_id (PK), application_id (FK), offered_at, status", "Created for exactly one APPLICATION"],
    ["AUDIT_LOG", "log_id (PK), application_id (FK), student_id (FK), action, old_status, new_status, action_at", "System table written by triggers on APPLICATION"],
], size=10)

set_picture(ORIG_TABLES[15].cell(0, 0), os.path.join(FIG, "fig4_2_schema.png"), width=5.7)
page_break_before(ORIG_TABLES[15]._tbl, find_para("The ER diagram is mapped"))

# ---- 4.4 normalisation example (inserted after the 3NF list paragraph)
p3nf = find_para("3NF: The relation is in 2NF")
p_norm = unnumber(insert_para_after(p3nf,
    "To show the steps, consider the first draft of the placement record, drawn "
    "as one wide table in Table 4.2. Teacher names and company details were "
    "copied into every applicant row, and a student's skills were stored as a "
    "comma separated list in one column."))
cap_para = find_para("Table 4.1: Entities and Attributes")
cap2 = unnumber(insert_para_after(p_norm, "Table 4.2: Unnormalized placement record (first draft)"))
cap2.alignment = WD_ALIGN_PARAGRAPH.CENTER
unnorm = make_table_after(cap2._p, ent_table, 4, 7)
headers = ["Student USN", "Student name", "CGPA", "Teacher name", "Company", "Drive role", "Application status"]
for i, h in enumerate(headers):
    set_cell(unnorm.rows[0].cells[i], h, bold=True, size=8.5)
for r, row in enumerate([
    ["1BY22CS001", "Aarav Sharma", "9.20", "Dr. Meera Kulkarni", "Google", "Software Development Engineer", "Shortlisted"],
    ["1BY22CS002", "Ananya Iyer", "8.80", "Dr. Meera Kulkarni", "Microsoft", "Software Engineer", "Offered"],
    ["1BY22CS021", "Karthik Anand", "9.50", "Dr. Kavitha Reddy", "Google", "Software Development Engineer", "Selected"],
], start=1):
    for c, val in enumerate(row):
        set_cell(unnorm.rows[r].cells[c], val, size=8.5)

p_fd = insert_para_after(cap2,
    "Functional dependencies in the draft are: student_usn determines "
    "student_name and cgpa; student_usn also determines teacher_name, because "
    "each student has one mentor; (company_name, role_title) determines the "
    "drive terms such as CTC; and (student_usn, company_name, role_title) "
    "determines application_status. Teacher names repeat for all ten mentees "
    "and company rows repeat for every applicant, so renaming a teacher or "
    "correcting a CTC means editing many rows, and deleting the last applicant "
    "of a company would delete the company itself.")
# NOTE: insert_para_after takes a paragraph; move the FD paragraph after the table instead
# (it was inserted right after the caption, so relocate it after the table element)
unnumber(p_fd)
p_fd.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
fd_el = p_fd._p
fd_el.getparent().remove(fd_el)
unnorm._tbl.addnext(fd_el)

cap3 = unnumber(insert_para_after(p_fd, "Table 4.3: Decomposition of the draft record"))
cap3.alignment = WD_ALIGN_PARAGRAPH.CENTER
decomp = make_table_after(cap3._p, ent_table, 6, 4)
for i, h in enumerate(["Relation", "Primary key", "Foreign keys", "Redundancy removed"]):
    set_cell(decomp.rows[0].cells[i], h, bold=True, size=9.5)
for r, row in enumerate([
    ["TEACHER (teacher_id, ...)", "teacher_id", "user_id → app_user", "Teacher name stored once, not per student"],
    ["STUDENT (usn, ..., teacher_id)", "student_id", "user_id → app_user; teacher_id → teacher", "Mentor reached through teacher_id"],
    ["COMPANY (company_id, ...)", "company_id", "None", "Company details stored once"],
    ["DRIVE (drive_id, ...)", "drive_id", "company_id → company", "CTC and criteria stored once per drive"],
    ["APPLICATION (student_id, drive_id, ...)", "application_id", "student_id → student; drive_id → drive", "Status depends on the student-drive pair"],
], start=1):
    for c, val in enumerate(row):
        set_cell(decomp.rows[r].cells[c], val, size=9.5)

unnumber(insert_para_after(find_para("Table 4.3: Decomposition"),
    "1NF: In the draft, the skills column held a comma separated list and "
    "company details repeated as a group. The final schema has no repeating "
    "groups: every attribute holds one atomic value, and the skills column was "
    "dropped from this mini version. 2NF: In APPLICATION the candidate key "
    "(student_id, drive_id) is composite, and status and applied_at depend on "
    "the whole pair, not on either part alone. Every other relation has a "
    "single attribute primary key, so no partial dependency exists. 3NF: "
    "teacher_name depended on student_id only through teacher_id, and "
    "company_name depended on drive_id only through company_id. Moving those "
    "attributes into TEACHER and COMPANY removes the transitive dependencies, "
    "so every non-key attribute depends on its own primary key. All relations "
    "are therefore in 3NF [1], [2]."))

# ---- 4.5 constraints text
set_para(find_para("Domain constraints:"),
         "Domain constraints: Each attribute takes values only from its domain: "
         "INT for identifiers and backlog counts, VARCHAR for names and codes, "
         "DECIMAL(4,2) for CGPA and percentages, DATE for drive dates and "
         "DATETIME for timestamps. CHECK constraints add value limits, such as "
         "cgpa between 0 and 10, active_backlogs at least 0, ctc_lpa above 0, "
         "and drive deadline on or before the drive date.")
set_para(find_para("Key constraints:"),
         "Key constraints: Every table has a primary key (user_id, teacher_id, "
         "student_id, company_id, drive_id, application_id, offer_id, log_id) "
         "whose values are unique and NOT NULL. Alternate keys are declared "
         "UNIQUE: app_user.email, teacher.employee_id, student.usn, "
         "company.company_name, teacher.user_id, student.user_id and "
         "offer.application_id. APPLICATION also has UNIQUE(student_id, "
         "drive_id), so a student cannot apply twice to the same drive.")
set_para(find_para("Referential integrity:"),
         "Referential integrity: Foreign keys refer to existing primary key "
         "values. teacher.user_id and student.user_id cascade when the login "
         "account is deleted. student.teacher_id becomes NULL if a teacher "
         "record is removed, so students are never orphaned. drive.company_id "
         "uses ON DELETE RESTRICT: a company with drives cannot be deleted. "
         "application rows cascade from student and drive, offer rows cascade "
         "from application, and audit_log keeps its copy with SET NULL.")
# (fourth bullet keeps template text; it has no brackets to replace)

# ---- 4.5 description tables
DESC = {
    "app_user": [
        ["user_id", "INT", "PRIMARY KEY, AUTO_INCREMENT", "Unique ID of the login account"],
        ["name", "VARCHAR(60)", "NOT NULL", "Full name of the user"],
        ["email", "VARCHAR(100)", "UNIQUE, NOT NULL", "Login email address"],
        ["password_hash", "VARCHAR(255)", "NOT NULL", "Hashed password (never plain text)"],
        ["role", "ENUM('admin','teacher','student')", "NOT NULL, CHECK (role in list)", "Portal the user belongs to"],
        ["created_at", "DATETIME", "NOT NULL, DEFAULT CURRENT_TIMESTAMP", "Account creation time"],
    ],
    "teacher": [
        ["teacher_id", "INT", "PRIMARY KEY, AUTO_INCREMENT", "Unique ID of the teacher"],
        ["user_id", "INT", "UNIQUE, NOT NULL, FOREIGN KEY → app_user(user_id) ON DELETE CASCADE", "Login account of the teacher"],
        ["employee_id", "VARCHAR(20)", "UNIQUE, NOT NULL", "College employee ID"],
        ["qualification", "VARCHAR(80)", "NULL allowed", "Degrees, e.g. M.Tech, Ph.D"],
        ["expertise", "VARCHAR(80)", "NULL allowed", "Area of expertise"],
        ["phone", "VARCHAR(15)", "NULL allowed", "Contact phone number"],
    ],
    "student": [
        ["student_id", "INT", "PRIMARY KEY, AUTO_INCREMENT", "Unique ID of the student"],
        ["user_id", "INT", "UNIQUE, NOT NULL, FOREIGN KEY → app_user(user_id) ON DELETE CASCADE", "Login account of the student"],
        ["usn", "VARCHAR(20)", "UNIQUE, NOT NULL", "University seat number"],
        ["teacher_id", "INT", "NULL allowed, FOREIGN KEY → teacher(teacher_id) ON DELETE SET NULL", "Faculty mentor (10 students per teacher)"],
        ["branch", "VARCHAR(50)", "NOT NULL, DEFAULT 'CSE'", "Branch of the student"],
        ["cgpa", "DECIMAL(4,2)", "NOT NULL, CHECK (cgpa >= 0 AND cgpa <= 10)", "Current CGPA used for eligibility"],
        ["active_backlogs", "INT", "NOT NULL, DEFAULT 0, CHECK (>= 0)", "Number of active backlogs"],
        ["phone", "VARCHAR(15)", "NULL allowed", "Contact phone number"],
        ["admission_year", "INT", "NOT NULL, DEFAULT 2022, CHECK (2000 to 2100)", "Year of admission"],
    ],
    "company": [
        ["company_id", "INT", "PRIMARY KEY, AUTO_INCREMENT", "Unique ID of the company"],
        ["company_name", "VARCHAR(80)", "UNIQUE, NOT NULL", "Name of the company"],
        ["sector", "VARCHAR(60)", "NULL allowed", "Sector, e.g. Product IT, IT Services"],
        ["location", "VARCHAR(60)", "NULL allowed", "Office location of the drive"],
        ["website", "VARCHAR(120)", "NULL allowed", "Careers website"],
    ],
    "drive": [
        ["drive_id", "INT", "PRIMARY KEY, AUTO_INCREMENT", "Unique ID of the drive"],
        ["company_id", "INT", "NOT NULL, FOREIGN KEY → company(company_id) ON DELETE RESTRICT", "Company conducting the drive"],
        ["role_title", "VARCHAR(80)", "NOT NULL", "Role offered, e.g. Software Engineer"],
        ["ctc_lpa", "DECIMAL(6,2)", "NOT NULL, CHECK (ctc_lpa > 0)", "Cost to company in lakh rupees per annum"],
        ["drive_date", "DATE", "NOT NULL", "Date of the campus drive"],
        ["deadline", "DATE", "NOT NULL, CHECK (deadline <= drive_date)", "Last date to apply"],
        ["min_cgpa", "DECIMAL(4,2)", "NOT NULL, DEFAULT 6.00, CHECK (0 to 10)", "Minimum CGPA to apply"],
        ["max_backlogs", "INT", "NOT NULL, DEFAULT 0, CHECK (>= 0)", "Maximum active backlogs allowed"],
        ["status", "ENUM('open','closed','completed')", "NOT NULL, DEFAULT 'open'", "Whether applications are accepted"],
        ["description", "VARCHAR(300)", "NULL allowed", "Short description of the role"],
    ],
    "application": [
        ["application_id", "INT", "PRIMARY KEY, AUTO_INCREMENT", "Unique ID of the application"],
        ["student_id", "INT", "NOT NULL, FOREIGN KEY → student(student_id) ON DELETE CASCADE", "Applicant"],
        ["drive_id", "INT", "NOT NULL, FOREIGN KEY → drive(drive_id) ON DELETE CASCADE", "Drive applied to"],
        ["status", "ENUM('applied','shortlisted','selected','offered','rejected')", "NOT NULL, DEFAULT 'applied'", "Current stage of the application"],
        ["applied_at", "DATETIME", "NOT NULL, DEFAULT CURRENT_TIMESTAMP", "Date and time of application"],
        ["(student_id, drive_id)", "—", "UNIQUE (table constraint)", "One application per student per drive"],
    ],
    "offer": [
        ["offer_id", "INT", "PRIMARY KEY, AUTO_INCREMENT", "Unique ID of the offer"],
        ["application_id", "INT", "UNIQUE, NOT NULL, FOREIGN KEY → application(application_id) ON DELETE CASCADE", "Application that produced the offer"],
        ["offered_at", "DATETIME", "NOT NULL, DEFAULT CURRENT_TIMESTAMP", "Date and time the offer was created"],
        ["status", "ENUM('offered','accepted','declined')", "NOT NULL, DEFAULT 'offered'", "Student response to the offer"],
    ],
    "audit_log": [
        ["log_id", "INT", "PRIMARY KEY, AUTO_INCREMENT", "Unique ID of the log entry"],
        ["application_id", "INT", "NULL allowed, FOREIGN KEY → application ON DELETE SET NULL", "Application changed (kept after deletion)"],
        ["student_id", "INT", "NULL allowed, FOREIGN KEY → student ON DELETE SET NULL", "Student whose application changed"],
        ["action", "VARCHAR(20)", "NOT NULL", "INSERT or UPDATE recorded by a trigger"],
        ["old_status", "VARCHAR(20)", "NULL allowed", "Status before the change"],
        ["new_status", "VARCHAR(20)", "NULL allowed", "Status after the change"],
        ["action_at", "DATETIME", "NOT NULL, DEFAULT CURRENT_TIMESTAMP", "Time of the change"],
    ],
}

desc_template = ORIG_TABLES[16]
set_para(find_para("Table 4.2: Description of [Table Name] Table"),
         "Table 4.4: Description of app_user Table")
set_header_row(desc_template, ["Column Name", "Data Type", "Constraint", "Description"])
rebuild_rows(desc_template, DESC["app_user"])

anchor_el = desc_template._tbl
caption_src = find_para("Table 4.4: Description of app_user Table")
table_no = 5
for tname in ["teacher", "student", "company", "drive", "application", "offer", "audit_log"]:
    cap = insert_para_after_tbl(anchor_el, caption_src,
                                  f"Table 4.{table_no}: Description of {tname} Table")
    new_table = insert_table_after(cap._p, desc_template, 0, 0)
    set_header_row(new_table, ["Column Name", "Data Type", "Constraint", "Description"])
    rebuild_rows(new_table, DESC[tname])
    anchor_el = new_table._tbl
    table_no += 1

# ------------------------------------------------- 13. Chapter 5
p51 = find_para("MySQL is an open-source Relational Database")
set_para(p51, p51.text.replace("[MySQL Workbench / phpMyAdmin]",
                               "MySQL Workbench and the mysql command line client") +
    " The project used MySQL 8.4 Community Server with InnoDB tables. The "
    "server ran in a Docker container during development, and the schemas, "
    "triggers, procedures and seed data were also loaded and checked with the "
    "mysql command line client [4].")

set_para(find_para("[The user interface is developed using HTML5"),
         "The user interface is developed using HTML5, CSS3 and Jinja2 templates "
         "in Visual Studio Code. There is no JavaScript framework and no CSS "
         "library; one plain stylesheet styles all pages. The application layer "
         "is a Python Flask program (app.py) that routes each URL, checks the "
         "session role, validates form input and runs parameterised SQL through "
         "PyMySQL [5], [6]. Passwords are hashed with the Werkzeug helper before "
         "storage. The front end is deliberately basic: the project is about "
         "the database, and a plain page with a clear table is enough for the "
         "20 or so operations the system offers.")

CODE_CREATE_1 = """
CREATE DATABASE placetrack_db;
USE placetrack_db;

CREATE TABLE app_user (
    user_id       INT NOT NULL AUTO_INCREMENT,
    name          VARCHAR(60)  NOT NULL,
    email         VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role          ENUM('admin','teacher','student') NOT NULL,
    created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id)
);

CREATE TABLE teacher (
    teacher_id    INT NOT NULL AUTO_INCREMENT,
    user_id       INT NOT NULL UNIQUE,
    employee_id   VARCHAR(20) NOT NULL UNIQUE,
    qualification VARCHAR(80),
    expertise     VARCHAR(80),
    phone         VARCHAR(15),
    PRIMARY KEY (teacher_id),
    FOREIGN KEY (user_id) REFERENCES app_user(user_id)
        ON DELETE CASCADE
);

CREATE TABLE student (
    student_id      INT NOT NULL AUTO_INCREMENT,
    user_id         INT NOT NULL UNIQUE,
    usn             VARCHAR(20) NOT NULL UNIQUE,
    teacher_id      INT NULL,
    branch          VARCHAR(50) NOT NULL DEFAULT 'CSE',
    cgpa            DECIMAL(4,2) NOT NULL,
    active_backlogs INT NOT NULL DEFAULT 0,
    phone           VARCHAR(15),
    admission_year  INT NOT NULL DEFAULT 2022,
    PRIMARY KEY (student_id),
    FOREIGN KEY (user_id) REFERENCES app_user(user_id)
        ON DELETE CASCADE,
    FOREIGN KEY (teacher_id) REFERENCES teacher(teacher_id)
        ON DELETE SET NULL,
    CHECK (cgpa >= 0 AND cgpa <= 10),
    CHECK (active_backlogs >= 0)
);
"""
CODE_CREATE_2 = """
CREATE TABLE company (
    company_id   INT NOT NULL AUTO_INCREMENT,
    company_name VARCHAR(80) NOT NULL UNIQUE,
    sector       VARCHAR(60),
    location     VARCHAR(60),
    website      VARCHAR(120),
    PRIMARY KEY (company_id)
);

CREATE TABLE drive (
    drive_id     INT NOT NULL AUTO_INCREMENT,
    company_id   INT NOT NULL,
    role_title   VARCHAR(80) NOT NULL,
    ctc_lpa      DECIMAL(6,2) NOT NULL,
    drive_date   DATE NOT NULL,
    deadline     DATE NOT NULL,
    min_cgpa     DECIMAL(4,2) NOT NULL DEFAULT 6.00,
    max_backlogs INT NOT NULL DEFAULT 0,
    status       ENUM('open','closed','completed')
                 NOT NULL DEFAULT 'open',
    description  VARCHAR(300),
    PRIMARY KEY (drive_id),
    FOREIGN KEY (company_id) REFERENCES company(company_id)
        ON DELETE RESTRICT,
    CHECK (ctc_lpa > 0),
    CHECK (deadline <= drive_date)
);

CREATE TABLE application (
    application_id INT NOT NULL AUTO_INCREMENT,
    student_id     INT NOT NULL,
    drive_id       INT NOT NULL,
    status         ENUM('applied','shortlisted','selected',
                        'offered','rejected')
                   NOT NULL DEFAULT 'applied',
    applied_at     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (application_id),
    UNIQUE (student_id, drive_id),
    FOREIGN KEY (student_id) REFERENCES student(student_id)
        ON DELETE CASCADE,
    FOREIGN KEY (drive_id) REFERENCES drive(drive_id)
        ON DELETE CASCADE
);
"""
CODE_CREATE_3 = """
CREATE TABLE offer (
    offer_id       INT NOT NULL AUTO_INCREMENT,
    application_id INT NOT NULL UNIQUE,
    offered_at     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status         ENUM('offered','accepted','declined')
                   NOT NULL DEFAULT 'offered',
    PRIMARY KEY (offer_id),
    FOREIGN KEY (application_id)
        REFERENCES application(application_id)
        ON DELETE CASCADE
);

CREATE TABLE audit_log (
    log_id         INT NOT NULL AUTO_INCREMENT,
    application_id INT NULL,
    student_id     INT NULL,
    action         VARCHAR(20) NOT NULL,
    old_status     VARCHAR(20) NULL,
    new_status     VARCHAR(20) NULL,
    action_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (log_id),
    FOREIGN KEY (application_id)
        REFERENCES application(application_id)
        ON DELETE SET NULL,
    FOREIGN KEY (student_id)
        REFERENCES student(student_id)
        ON DELETE SET NULL
);
"""

code_table(ORIG_TABLES[17], CODE_CREATE_1)
# second and third code tables after the first
anchor_el = ORIG_TABLES[17]._tbl
t2 = insert_table_after(anchor_el, ORIG_TABLES[17], 0, 0)
code_table(t2, CODE_CREATE_2)
t3 = insert_table_after(t2._tbl, ORIG_TABLES[17], 0, 0)
code_table(t3, CODE_CREATE_3)

CODE_TRIGGERS = """
-- Trigger 1: eligibility gate (BEFORE INSERT on application)
CREATE TRIGGER trg_before_application_insert
BEFORE INSERT ON application
FOR EACH ROW
BEGIN
    DECLARE v_cgpa DECIMAL(4,2);
    DECLARE v_backlogs INT;
    DECLARE v_min_cgpa DECIMAL(4,2);
    DECLARE v_max_backlogs INT;
    DECLARE v_drive_status VARCHAR(20);

    SELECT cgpa, active_backlogs INTO v_cgpa, v_backlogs
      FROM student WHERE student_id = NEW.student_id;
    SELECT min_cgpa, max_backlogs, status
      INTO v_min_cgpa, v_max_backlogs, v_drive_status
      FROM drive WHERE drive_id = NEW.drive_id;

    IF v_drive_status <> 'open' THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT =
              'Drive is not open for applications';
    END IF;
    IF v_cgpa < v_min_cgpa THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT =
              'Student CGPA is below the drive minimum';
    END IF;
    IF v_backlogs > v_max_backlogs THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT =
              'Student active backlogs exceed the drive limit';
    END IF;
END;

-- Trigger 2: log every new application
CREATE TRIGGER trg_after_application_insert
AFTER INSERT ON application
FOR EACH ROW
BEGIN
    INSERT INTO audit_log
        (application_id, student_id, action, old_status, new_status)
    VALUES (NEW.application_id, NEW.student_id,
            'INSERT', NULL, NEW.status);
END;

-- Trigger 3: log status changes; create the offer on 'offered'
CREATE TRIGGER trg_after_application_update
AFTER UPDATE ON application
FOR EACH ROW
BEGIN
    IF NEW.status <> OLD.status THEN
        INSERT INTO audit_log
            (application_id, student_id, action,
             old_status, new_status)
        VALUES (NEW.application_id, NEW.student_id,
                'UPDATE', OLD.status, NEW.status);
    END IF;

    IF NEW.status = 'offered' AND OLD.status <> 'offered' THEN
        INSERT INTO offer (application_id, status)
        VALUES (NEW.application_id, 'offered')
        ON DUPLICATE KEY UPDATE status = 'offered';
    END IF;
END;
"""

set_para(find_para("[A trigger is used to"),
         "Three triggers are used on the application table. The BEFORE INSERT "
         "trigger trg_before_application_insert reads the student's CGPA and "
         "backlogs and the drive criteria, and rejects the insert with an error "
         "when the drive is closed or the student is not eligible, so the rule "
         "holds even for direct SQL inserts. The AFTER INSERT trigger writes "
         "the first audit log row. The AFTER UPDATE trigger logs every status "
         "change with old and new values, and when the new status is offered "
         "it creates the offer row. The trigger code is listed below.")
code_table(ORIG_TABLES[18], CODE_TRIGGERS)

CODE_PROCS = """
-- Mentees of one teacher, with application and offer counts
CREATE PROCEDURE sp_get_students_by_teacher(IN p_teacher_id INT)
BEGIN
    SELECT s.student_id, u.name AS student_name, s.usn,
           s.cgpa, s.active_backlogs,
           COUNT(a.application_id) AS total_applications,
           SUM(CASE WHEN a.status = 'offered'
                    THEN 1 ELSE 0 END) AS offers
      FROM student s
      JOIN app_user u ON u.user_id = s.user_id
      LEFT JOIN application a
        ON a.student_id = s.student_id
     WHERE s.teacher_id = p_teacher_id
     GROUP BY s.student_id, u.name, s.usn,
              s.cgpa, s.active_backlogs
     ORDER BY u.name;
END;

-- Applicants of one drive (used by the admin filter)
CREATE PROCEDURE sp_get_drive_applicants(IN p_drive_id INT)
BEGIN
    SELECT c.company_name, d.role_title,
           u.name AS student_name, s.usn, s.cgpa,
           a.status, a.applied_at
      FROM application a
      JOIN student s   ON s.student_id = a.student_id
      JOIN app_user u  ON u.user_id = s.user_id
      JOIN drive d     ON d.drive_id = a.drive_id
      JOIN company c   ON c.company_id = d.company_id
     WHERE a.drive_id = p_drive_id
     ORDER BY a.applied_at;
END;
"""

set_para(find_para("[A stored procedure is used to"),
         "Two stored procedures hold queries that are called from the web "
         "application. sp_get_students_by_teacher returns the mentees of one "
         "teacher with their application and offer counts, and it backs the "
         "teacher dashboard. sp_get_drive_applicants returns every applicant "
         "of one drive, and it backs the drive filter on the admin applications "
         "page. Both procedures are listed below.")
code_table(ORIG_TABLES[19], CODE_PROCS)

CODE_QUERIES = """
-- Q1. Teacher summary from the view (GROUP BY inside the view)
SELECT * FROM v_teacher_summary ORDER BY teacher_id;

-- Q2. Applications and offers per company (JOIN + GROUP BY)
SELECT c.company_name,
       COUNT(a.application_id) AS applications,
       SUM(CASE WHEN a.status = 'offered'
                THEN 1 ELSE 0 END) AS offers
  FROM company c
  LEFT JOIN drive d ON d.company_id = c.company_id
  LEFT JOIN application a ON a.drive_id = d.drive_id
 GROUP BY c.company_name
 ORDER BY applications DESC;

-- Q3. Students above the average CGPA (nested query)
SELECT u.name, s.usn, s.cgpa
  FROM student s
  JOIN app_user u ON u.user_id = s.user_id
 WHERE s.cgpa > (SELECT AVG(cgpa) FROM student)
 ORDER BY s.cgpa DESC;

-- Q4. Offered students from the placement status view
SELECT student_name, usn, company_name,
       application_status, offer_status
  FROM v_student_placement_status
 WHERE offer_status IS NOT NULL;

-- Q5. Mentees of teacher 1 (stored procedure call)
CALL sp_get_students_by_teacher(1);

-- Q6. Applicants of drive 1, Google (stored procedure call)
CALL sp_get_drive_applicants(1);
"""
code_table(ORIG_TABLES[20], CODE_QUERIES)

# result of Q1 as a small table after the queries code table
qcap_src = find_para("Table 4.4: Description of app_user Table")
anchor_el = ORIG_TABLES[20]._tbl
new_el = copy.deepcopy(qcap_src._p)
anchor_el.addnext(new_el)
qcap = find_para_by_element(new_el)
set_para(qcap, "Table 5.1: Output of query Q1 (view v_teacher_summary on seed data)")
qcap.alignment = WD_ALIGN_PARAGRAPH.CENTER
res_table = make_table_after(qcap._p, desc_template, 4, 5)
for i, h in enumerate(["Teacher", "Mentees", "Placed (offered)", "Applications", "Average CGPA"]):
    set_cell(res_table.rows[0].cells[i], h, bold=True, size=10)
for r, row in enumerate([
    ["Dr. Meera Kulkarni", "10", "2", "8", "7.63"],
    ["Prof. Arjun Nair", "10", "1", "9", "7.50"],
    ["Dr. Kavitha Reddy", "10", "2", "7", "7.64"],
], start=1):
    for c, val in enumerate(row):
        set_cell(res_table.rows[r].cells[c], val, size=10)

# ------------------------------------------------- 14. Chapter 6
ut = ORIG_TABLES[21]
set_header_row(ut, ["Test ID", "Module", "Test Case / Input", "Expected Result", "Status"], size=10)
rebuild_rows(ut, [
    ["UT-01", "Login", "Enter student1@placetrack.local with the correct password", "Redirected to the student dashboard", "Pass"],
    ["UT-02", "Login", "Enter the same email with a wrong password", "Access denied with the message Invalid email or password", "Pass"],
    ["UT-03", "Registration", "Register with an email that already exists", "Error message stating the record already exists (UNIQUE constraint)", "Pass"],
    ["UT-04", "Eligibility view", "Open the drives page as student1 (already applied to Google)", "Google shows Already applied; eligible drives show Apply", "Pass"],
    ["UT-05", "Apply", "Apply as student9 (CGPA 5.8) to the TCS drive (minimum 6.0)", "Rejected with CGPA below the drive minimum; no row stored", "Pass"],
    ["UT-06", "Apply", "Apply again to a drive already applied to", "Rejected by the UNIQUE(student_id, drive_id) constraint", "Pass"],
    ["UT-07", "Teacher portal", "Log in as teacher1 and open the dashboard", "Exactly the 10 mentees of teacher 1 are listed", "Pass"],
    ["UT-08", "Search", "Search students with the keyword Aarav as admin", "Only the matching student row is shown", "Pass"],
    ["UT-09", "Dashboard charts", "Log in as admin and as teacher1 and read the pie chart legends", "Admin charts cover 30 students (5 placed); teacher charts cover 10 mentees (2 placed)", "Pass"],
], size=10)

st = ORIG_TABLES[22]
set_header_row(st, ["Test ID", "Feature", "Test Case / Input", "Expected Result", "Status"], size=10)
rebuild_rows(st, [
    ["ST-01", "Apply then offer (end to end)", "Student6 applies to Infosys; admin sets status offered", "Offer row created and audit log written by triggers", "Pass"],
    ["ST-02", "Trigger eligibility gate", "Insert an application for an ineligible student directly in SQL", "Insert rejected by trg_before_application_insert with SQLSTATE 45000", "Pass"],
    ["ST-03", "Role access", "Open /admin while logged in as a teacher", "Access denied (HTTP 403)", "Pass"],
    ["ST-04", "Views", "Select from v_teacher_summary and v_student_placement_status", "Mentee counts 10, 10, 10 and exactly 5 offered rows", "Pass"],
    ["ST-05", "Stored procedure", "CALL sp_get_students_by_teacher(1)", "10 rows returned for teacher 1", "Pass"],
    ["ST-06", "Logout", "Log out as admin, then open /admin again", "Redirected to the login page", "Pass"],
], size=10)

p62 = find_para("In integration testing, the modules are combined")
set_para(p62, p62.text +
    " The integration tests were run as automated tests (tests/test_app.py) "
    "against the live MySQL database with the seeded data. Eleven tests pass, "
    "covering login, registration, eligibility, duplicate prevention, the "
    "trigger created offer and audit rows, role access, both views, the "
    "stored procedure and the dashboard pie charts. Two test applications inserted during the run were "
    "deleted by the test cleanup, leaving the seed counts unchanged.")

# ------------------------------------------------- 15. Chapter 7 screenshots
set_para(find_para("[Fig. 7.1 shows the home page"),
         "Fig. 7.1 shows the home page of the application. It states what the "
         "system does and shows the seeded counts (3 teachers, 30 students, "
         "15 companies), the open drives and links to login and registration.")
set_picture(ORIG_TABLES[23].cell(0, 0), os.path.join(SHOT, "01_home.png"), width=5.0)

set_para(find_para("[Fig. 7.2 shows …]"),
         "Fig. 7.2 shows the login page. The three demo account buttons fill "
         "the email of the admin, teacher and student portals (password for "
         "every demo account is placetrack123), so each portal can be opened "
         "at once during a demonstration.")
set_picture(ORIG_TABLES[24].cell(0, 0), os.path.join(SHOT, "02_login.png"), width=5.0)

set_para(find_para("[Explain the screen.]"),
         "Fig. 7.3 shows the student registration page. A new student supplies "
         "name, email, password, USN, mentor teacher, CGPA and active backlogs. "
         "The account is created in app_user with role student and a matching "
         "row in student.")
set_para(find_para("Fig. 7.3: [Screen Name]"), "Fig. 7.3: Student Registration Page")
set_picture(ORIG_TABLES[25].cell(0, 0), os.path.join(SHOT, "03_register.png"), width=5.0)

EXTRA_FIGS = [
    ("04_admin_dashboard.png", "Admin Dashboard",
     "Fig. 7.4 shows the admin dashboard. The two pie charts at the top cover all 30 students: placed versus unplaced, and students by highest selection stage. The teacher summary comes from the view v_teacher_summary and shows 10 mentees per teacher. Recent applications and the latest trigger written audit log entries are listed beside it."),
    ("05_admin_students.png", "Admin – Students Page",
     "Fig. 7.5 shows the admin students page with a search box. Each row joins the student with the login name and the mentor teacher name, and offers Edit and Delete actions."),
    ("06_admin_companies.png", "Admin – Companies Page",
     "Fig. 7.6 shows the companies page. Drive and application counts are computed with a correlated subquery per company, and the form below adds a new company."),
    ("07_admin_drives.png", "Admin – Drives Page",
     "Fig. 7.7 shows the drives page with applicant counts, a status change control for each drive, and the add drive form with CGPA and backlog criteria."),
    ("08_admin_applications.png", "Admin – Applications Page",
     "Fig. 7.8 shows the applications page. The admin filters by status or by drive (the drive filter calls sp_get_drive_applicants) and updates the status of each application in place."),
    ("09_teacher_dashboard.png", "Teacher Dashboard",
     "Fig. 7.9 shows the teacher dashboard for teacher 1. The pie charts above the table are computed only from this teacher's 10 mentees (2 placed and 8 unplaced). The mentee list is returned by sp_get_students_by_teacher and shows CGPA, backlogs, application and offer counts for the 10 mentees."),
    ("10_student_dashboard.png", "Student Dashboard",
     "Fig. 7.10 shows the student dashboard with CGPA, active backlogs, application and offer counts, the student profile including the mentor teacher, and the latest applications."),
    ("11_student_drives.png", "Student – Company Drives and Eligibility",
     "Fig. 7.11 shows the drives page as a student. Each drive carries a verdict (Eligible, Not eligible, Closed or Already applied) with the reason, and Apply is offered only for eligible drives."),
    ("12_student_applications.png", "Student – My Applications",
     "Fig. 7.12 shows My Applications for a student with an offer. The offer status column comes from the offer table created by the update trigger when the admin set the application to offered."),
    ("12_admin_reports.png", "Admin – Reports (Database Views)",
     "Fig. 7.13 shows the reports page: the full v_student_placement_status view, the v_teacher_summary view and the latest audit log entries written by the triggers."),
]

anchor_p = find_para("Fig. 7.3 shows the student registration")
fig_no = 4
for filename, caption, explanation in EXTRA_FIGS:
    fig_table = insert_table_after(anchor_p._p, ORIG_TABLES[25], 0, 0)
    set_picture(fig_table.cell(0, 0), os.path.join(SHOT, filename), width=5.0)
    cap = insert_para_after(anchor_p, f"Fig. 7.{fig_no}: {caption}")
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    # move caption after the inserted table
    cap_el = cap._p
    cap_el.getparent().remove(cap_el)
    fig_table._tbl.addnext(cap_el)
    expl = insert_para_after(cap, explanation)
    anchor_p = expl
    fig_no += 1

# ------------------------------------------------- 16. Chapter 8
set_para(find_para("[The “Project Title” has been successfully"),
         f"{TITLE} has been designed and implemented as a database application "
         "using HTML and CSS templates, Python Flask and MySQL 8. The database "
         "follows an ER model of seven entities plus the audit log table, "
         "normalised up to 3NF. Primary keys, foreign keys with defined delete "
         "actions, unique keys and check constraints keep the data valid, and "
         "the unique key on (student_id, drive_id) stops duplicate applications. "
         "Three triggers enforce eligibility at insert time, maintain the audit "
         "log and create offers. Two stored procedures serve the teacher "
         "dashboard and the admin drive filter, and two views produce the "
         "placement reports. The objectives in Section 1.4 are met: the ER model "
         "and 3NF schema are documented in Chapter 4, the MySQL implementation "
         "with constraints, triggers, procedures and queries is in Chapter 5, "
         "the three portals cover the required insert, update, delete, search "
         "and tracking operations, and login is role based with hashed "
         "passwords. Manual spreadsheet tracking is replaced by one consistent "
         "record per student, drive and application, a stated reason for every "
         "ineligibility verdict, and reports that take one query.")

future = [
    ("[Develop a mobile application", "Develop a mobile application for students to track application status on their phones."),
    ("[Add stronger authentication", "Add stronger authentication such as OTP or two factor login for the admin portal."),
    ("[Deploy the system on a cloud server", "Deploy the system on a cloud server so students and teachers can use it from the hostel or home."),
    ("[Add analytics dashboards", "Add analytics dashboards and automatic email or SMS notifications when an application status changes."),
]
last_future = None
for starts, text in future:
    fp = find_para(starts)
    set_para(fp, text)
    last_future = fp
last_future = insert_para_after(last_future,
    "Add round by round interview tracking with scheduled rounds for each drive, so students can follow every stage of selection.")
insert_para_after(last_future,
    "Add bulk shortlist upload so the placement cell can update many applications from one company sheet.")

# ------------------------------------------------- 17. References
refs = [
    ("R. Elmasri and S. B. Navathe,", "R. Elmasri and S. B. Navathe, Fundamentals of Database Systems, 7th ed. Pearson, 2017."),
    ("R. Ramakrishnan and J. Gehrke,", "R. Ramakrishnan and J. Gehrke, Database Management Systems, 3rd ed. McGraw-Hill, 2014."),
    ("A. Silberschatz, H. F. Korth", "A. Silberschatz, H. F. Korth and S. Sudarshan, Database System Concepts, 7th ed. McGraw-Hill, 2019."),
    ("Oracle Corporation,", "Oracle Corporation, “MySQL 8.4 Reference Manual.” [Online]. Available: https://dev.mysql.com/doc/"),
    ("Pallets Projects,", "Pallets Projects, “Flask Documentation.” [Online]. Available: https://flask.palletsprojects.com/"),
    ("[Author(s),", "PyMySQL Contributors, “PyMySQL Documentation.” [Online]. Available: https://pymysql.readthedocs.io/"),
]
for i, (starts, text) in enumerate(refs, start=1):
    rp = find_para(starts)
    set_para(rp, [(f"[{i}]  ", False, False), (text, False, False)])

# ------------------------------------------------- 18. Lists of figures / tables (page nos. later)
lof = ORIG_TABLES[5]
lof_titles = [
    "System Architecture", "Admin Module", "User Module", "Data Flow Diagram (Level 0)",
    "Entity Relationship Diagram", "Relational Schema Diagram",
    "Home Page", "Login Page", "Student Registration Page", "Admin Dashboard",
    "Admin – Students Page", "Admin – Companies Page", "Admin – Drives Page",
    "Admin – Applications Page", "Teacher Dashboard", "Student Dashboard",
    "Student – Company Drives and Eligibility", "Student – My Applications",
    "Admin – Reports (Database Views)",
]
lof_nos = ["3.1", "3.2", "3.3", "3.4", "4.1", "4.2"] + [f"7.{i}" for i in range(1, 14)]
set_header_row(lof, ["Figure No.", "Title", "Page No."], size=10)
rebuild_rows(lof, [[n, t, "[ ]"] for n, t in zip(lof_nos, lof_titles)], size=10)

lot = ORIG_TABLES[6]
lot_entries = [
    ("2.1", "Hardware Requirements"), ("2.2", "Software Requirements"),
    ("4.1", "Entities and Attributes"),
    ("4.2", "Unnormalized placement record (first draft)"),
    ("4.3", "Decomposition of the draft record"),
    ("4.4", "Description of app_user Table"), ("4.5", "Description of teacher Table"),
    ("4.6", "Description of student Table"), ("4.7", "Description of company Table"),
    ("4.8", "Description of drive Table"), ("4.9", "Description of application Table"),
    ("4.10", "Description of offer Table"), ("4.11", "Description of audit_log Table"),
    ("5.1", "Output of query Q1 (view v_teacher_summary on seed data)"),
    ("6.1", "Unit Test Cases"), ("6.2", "Integration and System Test Cases"),
]
set_header_row(lot, ["Table No.", "Title", "Page No."], size=10)
rebuild_rows(lot, [[n, t, "[ ]"] for n, t in lot_entries], size=10)

# ------------------------------------------------- 19. global highlight removal
for el in doc.element.iter():
    if el.tag.endswith("}highlight"):
        el.getparent().remove(el)

doc.save(DST)
print("saved", DST)
print("paragraphs", len(doc.paragraphs), "tables", len(doc.tables), "sections", len(doc.sections))
