"""Second pass: fill TOC/LOF/LOT page numbers from the Word-exported PDF."""
import os
import re

import docx
import pymupdf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCX = os.path.join(ROOT, "report", "PlaciTrack_Mini_Project_Report.docx")
PDF = os.path.join(ROOT, "report", "PlaciTrack_Mini_Project_Report.pdf")

pdf = pymupdf.open(PDF)
page_texts = [p.get_text() for p in pdf]


def find_page(needle, min_physical=1):
    needle = needle.strip()
    for i in range(min_physical - 1, len(page_texts)):
        if needle in page_texts[i]:
            return i + 1
    raise KeyError(needle)


def roman(n):
    table = [(1000, "m"), (900, "cm"), (500, "d"), (400, "cd"), (100, "c"),
             (90, "xc"), (50, "l"), (40, "xl"), (10, "x"), (9, "ix"),
             (5, "v"), (4, "iv"), (1, "i")]
    out = ""
    for v, s in table:
        while n >= v:
            out += s
            n -= v
    return out


cert_physical = find_page("\nCERTIFICATE\n")
ch1_physical = find_page("CHAPTER 1")
print("cert physical", cert_physical, "ch1 physical", ch1_physical)


def arabic(physical):
    return str(physical - ch1_physical + 1)


def front_roman(physical):
    return roman(physical - cert_physical + 1)


# chapter start pages
chapter_pages = {}
for n in range(1, 9):
    chapter_pages[n] = find_page(f"CHAPTER {n}", min_physical=ch1_physical)

refs_physical = None
for i in range(chapter_pages[8] - 1, len(page_texts)):
    lines = [ln.strip() for ln in page_texts[i].splitlines()]
    if "REFERENCES" in lines:
        refs_physical = i + 1
        break
appendix_physical = find_page("DEPARTMENT VISION, MISSION", min_physical=ch1_physical)
lof_physical = find_page("LIST OF FIGURES")

title_to_page = {
    "Certificate": front_roman(cert_physical),
    "Declaration": front_roman(find_page("\nDECLARATION\n")),
    "Acknowledgement": front_roman(find_page("ACKNOWLEDGEMENT")),
    "Abstract": front_roman(find_page("\nABSTRACT\n")),
    "List of Figures / List of Tables": front_roman(lof_physical),
    "Introduction": arabic(chapter_pages[1]),
    "Requirement Specification": arabic(chapter_pages[2]),
    "System Analysis and Design": arabic(chapter_pages[3]),
    "Database Design": arabic(chapter_pages[4]),
    "Implementation": arabic(chapter_pages[5]),
    "Testing": arabic(chapter_pages[6]),
    "Results and Snapshots": arabic(chapter_pages[7]),
    "Conclusion and Future Enhancements": arabic(chapter_pages[8]),
    "References": arabic(refs_physical),
    "Appendix: Department Vision, Mission, PEOs, POs and PSOs": arabic(appendix_physical),
}

# subsection headings: search the exact heading text from Chapter 1 onward
SUBSECTIONS = [
    "1.1 Overview", "1.2 Motivation", "1.3 Problem Statement", "1.4 Objectives",
    "1.5 Scope and Limitations", "2.1 Functional Requirements",
    "2.2 Non-Functional Requirements", "2.3 Hardware and Software Requirements",
    "3.1 Existing System and Proposed System", "3.2 System Architecture",
    "3.3 Module Description", "3.4 Data Flow Diagram", "4.1 Entity Relationship Diagram",
    "4.2 Entities and Attributes", "4.3 Relational Schema", "4.4 Normalisation",
    "4.5 Constraints", "5.1 Database Tool (Back End)", "5.2 Front End and Connectivity",
    "5.3 Table Creation", "5.4 Triggers, Stored Procedures and Queries",
    "6.1 Unit Testing", "6.2 Integration and System Testing",
]
for sub in SUBSECTIONS:
    title_to_page[sub] = arabic(find_page(sub, min_physical=ch1_physical))

doc = docx.Document(DOCX)


def find_table(header0):
    for t in doc.tables:
        if t.rows and t.rows[0].cells[0].text.strip() == header0:
            return t
    raise KeyError(header0)


def set_cell_text(cell, text):
    if cell.paragraphs:
        para = cell.paragraphs[0]
        # keep first run styling
        if para.runs:
            para.runs[0].text = text
            for r in para.runs[1:]:
                r.text = ""
        else:
            para.add_run(text)
    else:
        cell.text = text


# TOC
toc = find_table("Chapter No.")
for row in toc.rows[1:]:
    title = row.cells[1].text.strip()
    if title in title_to_page:
        set_cell_text(row.cells[2], title_to_page[title])
    else:
        print("TOC unmapped:", repr(title))

# LOF
lof = find_table("Figure No.")
for row in lof.rows[1:]:
    no = row.cells[0].text.strip()
    page = arabic(find_page(f"Fig. {no}:", min_physical=ch1_physical))
    set_cell_text(row.cells[2], page)
    print("LOF", no, page)

# LOT
lot = find_table("Table No.")
for row in lot.rows[1:]:
    no = row.cells[0].text.strip()
    page = arabic(find_page(f"Table {no}:", min_physical=ch1_physical))
    set_cell_text(row.cells[2], page)
    print("LOT", no, page)

doc.save(DOCX)
print("TOC/LOF/LOT page numbers updated")
