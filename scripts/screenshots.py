"""Capture PlaciTrack screenshots for the report (Chapter 7) using Edge."""
import os

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5000"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "report", "screenshots")
os.makedirs(OUT, exist_ok=True)
PWD = "placetrack123"


def login(page, email):
    page.goto(f"{BASE}/login")
    page.fill("#email", email)
    page.fill("#password", PWD)
    page.get_by_role("button", name="Login").click()
    page.wait_for_load_state("networkidle")


def shot(page, name, full_page=False):
    path = os.path.join(OUT, name)
    page.screenshot(path=path, full_page=full_page)
    print("saved", path)


with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge")
    page = browser.new_page(viewport={"width": 1280, "height": 900})

    page.goto(f"{BASE}/")
    page.wait_for_load_state("networkidle")
    shot(page, "01_home.png", full_page=True)

    page.goto(f"{BASE}/login?demo=admin")
    page.wait_for_load_state("networkidle")
    shot(page, "02_login.png")

    page.goto(f"{BASE}/register")
    page.wait_for_load_state("networkidle")
    shot(page, "03_register.png")

    login(page, "admin@placetrack.local")
    shot(page, "04_admin_dashboard.png")

    page.goto(f"{BASE}/admin/students")
    page.wait_for_load_state("networkidle")
    shot(page, "05_admin_students.png")

    page.goto(f"{BASE}/admin/companies")
    page.wait_for_load_state("networkidle")
    shot(page, "06_admin_companies.png")

    page.goto(f"{BASE}/admin/drives")
    page.wait_for_load_state("networkidle")
    shot(page, "07_admin_drives.png")

    page.goto(f"{BASE}/admin/applications")
    page.wait_for_load_state("networkidle")
    shot(page, "08_admin_applications.png")

    page.goto(f"{BASE}/admin/reports")
    page.wait_for_load_state("networkidle")
    shot(page, "12_admin_reports.png")

    login(page, "teacher1@placetrack.local")
    shot(page, "09_teacher_dashboard.png")

    login(page, "student2@placetrack.local")
    shot(page, "10_student_dashboard.png")

    page.goto(f"{BASE}/student/drives")
    page.wait_for_load_state("networkidle")
    shot(page, "11_student_drives.png")

    page.goto(f"{BASE}/student/applications")
    page.wait_for_load_state("networkidle")
    shot(page, "12_student_applications.png")

    browser.close()
print("done")
