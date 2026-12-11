-- PlaciTrack DBMS mini project - MySQL 8 schema
-- Import: mysql -u root -p < schema.sql   (or run in MySQL Workbench)

DROP DATABASE IF EXISTS placetrack_db;
CREATE DATABASE placetrack_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE placetrack_db;

CREATE TABLE app_user (
    user_id       INT NOT NULL AUTO_INCREMENT,
    name          VARCHAR(60)  NOT NULL,
    email         VARCHAR(100) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role          ENUM('admin','teacher','student') NOT NULL,
    created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id),
    UNIQUE KEY uq_user_email (email),
    CONSTRAINT chk_user_role CHECK (role IN ('admin','teacher','student'))
) ENGINE = InnoDB;

CREATE TABLE teacher (
    teacher_id   INT NOT NULL AUTO_INCREMENT,
    user_id      INT NOT NULL,
    employee_id  VARCHAR(20) NOT NULL,
    qualification VARCHAR(80),
    expertise    VARCHAR(80),
    phone        VARCHAR(15),
    PRIMARY KEY (teacher_id),
    UNIQUE KEY uq_teacher_user (user_id),
    UNIQUE KEY uq_teacher_employee (employee_id),
    CONSTRAINT fk_teacher_user FOREIGN KEY (user_id)
        REFERENCES app_user(user_id) ON DELETE CASCADE
) ENGINE = InnoDB;

CREATE TABLE student (
    student_id      INT NOT NULL AUTO_INCREMENT,
    user_id         INT NOT NULL,
    usn             VARCHAR(20) NOT NULL,
    teacher_id      INT NULL,
    branch          VARCHAR(50) NOT NULL DEFAULT 'CSE',
    cgpa            DECIMAL(4,2) NOT NULL,
    active_backlogs INT NOT NULL DEFAULT 0,
    phone           VARCHAR(15),
    admission_year  INT NOT NULL DEFAULT 2022,
    PRIMARY KEY (student_id),
    UNIQUE KEY uq_student_user (user_id),
    UNIQUE KEY uq_student_usn (usn),
    KEY idx_student_teacher (teacher_id),
    CONSTRAINT fk_student_user FOREIGN KEY (user_id)
        REFERENCES app_user(user_id) ON DELETE CASCADE,
    CONSTRAINT fk_student_teacher FOREIGN KEY (teacher_id)
        REFERENCES teacher(teacher_id) ON DELETE SET NULL,
    CONSTRAINT chk_student_cgpa CHECK (cgpa >= 0 AND cgpa <= 10),
    CONSTRAINT chk_student_backlogs CHECK (active_backlogs >= 0),
    CONSTRAINT chk_student_year CHECK (admission_year >= 2000 AND admission_year <= 2100)
) ENGINE = InnoDB;

CREATE TABLE company (
    company_id   INT NOT NULL AUTO_INCREMENT,
    company_name VARCHAR(80) NOT NULL,
    sector       VARCHAR(60),
    location     VARCHAR(60),
    website      VARCHAR(120),
    PRIMARY KEY (company_id),
    UNIQUE KEY uq_company_name (company_name)
) ENGINE = InnoDB;

CREATE TABLE drive (
    drive_id     INT NOT NULL AUTO_INCREMENT,
    company_id   INT NOT NULL,
    role_title   VARCHAR(80) NOT NULL,
    ctc_lpa      DECIMAL(6,2) NOT NULL,
    drive_date   DATE NOT NULL,
    deadline     DATE NOT NULL,
    min_cgpa     DECIMAL(4,2) NOT NULL DEFAULT 6.00,
    max_backlogs INT NOT NULL DEFAULT 0,
    status       ENUM('open','closed','completed') NOT NULL DEFAULT 'open',
    description  VARCHAR(300),
    PRIMARY KEY (drive_id),
    KEY idx_drive_company (company_id),
    KEY idx_drive_status (status),
    CONSTRAINT fk_drive_company FOREIGN KEY (company_id)
        REFERENCES company(company_id) ON DELETE RESTRICT,
    CONSTRAINT chk_drive_ctc CHECK (ctc_lpa > 0),
    CONSTRAINT chk_drive_cgpa CHECK (min_cgpa >= 0 AND min_cgpa <= 10),
    CONSTRAINT chk_drive_backlogs CHECK (max_backlogs >= 0),
    CONSTRAINT chk_drive_dates CHECK (deadline <= drive_date)
) ENGINE = InnoDB;

CREATE TABLE application (
    application_id INT NOT NULL AUTO_INCREMENT,
    student_id     INT NOT NULL,
    drive_id       INT NOT NULL,
    status         ENUM('applied','shortlisted','selected','offered','rejected')
                   NOT NULL DEFAULT 'applied',
    applied_at     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (application_id),
    UNIQUE KEY uq_application_student_drive (student_id, drive_id),
    KEY idx_application_drive (drive_id),
    KEY idx_application_status (status),
    CONSTRAINT fk_application_student FOREIGN KEY (student_id)
        REFERENCES student(student_id) ON DELETE CASCADE,
    CONSTRAINT fk_application_drive FOREIGN KEY (drive_id)
        REFERENCES drive(drive_id) ON DELETE CASCADE
) ENGINE = InnoDB;

CREATE TABLE offer (
    offer_id       INT NOT NULL AUTO_INCREMENT,
    application_id INT NOT NULL,
    offered_at     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status         ENUM('offered','accepted','declined') NOT NULL DEFAULT 'offered',
    PRIMARY KEY (offer_id),
    UNIQUE KEY uq_offer_application (application_id),
    CONSTRAINT fk_offer_application FOREIGN KEY (application_id)
        REFERENCES application(application_id) ON DELETE CASCADE
) ENGINE = InnoDB;

CREATE TABLE audit_log (
    log_id         INT NOT NULL AUTO_INCREMENT,
    application_id INT NULL,
    student_id     INT NULL,
    action         VARCHAR(20) NOT NULL,
    old_status     VARCHAR(20) NULL,
    new_status     VARCHAR(20) NULL,
    action_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (log_id),
    KEY idx_audit_application (application_id),
    CONSTRAINT fk_audit_application FOREIGN KEY (application_id)
        REFERENCES application(application_id) ON DELETE SET NULL,
    CONSTRAINT fk_audit_student FOREIGN KEY (student_id)
        REFERENCES student(student_id) ON DELETE SET NULL
) ENGINE = InnoDB;

-- ---------------- Triggers ----------------

DELIMITER //

-- 1. Eligibility gate: no application is stored unless the drive is open and
--    the student's CGPA/backlogs satisfy the drive criteria.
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
    SELECT min_cgpa, max_backlogs, status INTO v_min_cgpa, v_max_backlogs, v_drive_status
      FROM drive WHERE drive_id = NEW.drive_id;

    IF v_drive_status <> 'open' THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Drive is not open for applications';
    END IF;
    IF v_cgpa < v_min_cgpa THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Student CGPA is below the drive minimum';
    END IF;
    IF v_backlogs > v_max_backlogs THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Student active backlogs exceed the drive limit';
    END IF;
END //

-- 2. Every new application is written to the audit log automatically.
CREATE TRIGGER trg_after_application_insert
AFTER INSERT ON application
FOR EACH ROW
BEGIN
    INSERT INTO audit_log (application_id, student_id, action, old_status, new_status)
    VALUES (NEW.application_id, NEW.student_id, 'INSERT', NULL, NEW.status);
END //

-- 3. Every status change is logged; reaching 'offered' creates the offer row.
CREATE TRIGGER trg_after_application_update
AFTER UPDATE ON application
FOR EACH ROW
BEGIN
    IF NEW.status <> OLD.status THEN
        INSERT INTO audit_log (application_id, student_id, action, old_status, new_status)
        VALUES (NEW.application_id, NEW.student_id, 'UPDATE', OLD.status, NEW.status);
    END IF;

    IF NEW.status = 'offered' AND OLD.status <> 'offered' THEN
        INSERT INTO offer (application_id, status)
        VALUES (NEW.application_id, 'offered')
        ON DUPLICATE KEY UPDATE status = 'offered';
    END IF;
END //

-- ---------------- Stored procedures ----------------

CREATE PROCEDURE sp_get_students_by_teacher(IN p_teacher_id INT)
BEGIN
    SELECT s.student_id, u.name AS student_name, s.usn, s.cgpa,
           s.active_backlogs,
           COUNT(a.application_id) AS total_applications,
           SUM(CASE WHEN a.status = 'offered' THEN 1 ELSE 0 END) AS offers
      FROM student s
      JOIN app_user u ON u.user_id = s.user_id
      LEFT JOIN application a ON a.student_id = s.student_id
     WHERE s.teacher_id = p_teacher_id
     GROUP BY s.student_id, u.name, s.usn, s.cgpa, s.active_backlogs
     ORDER BY u.name;
END //

CREATE PROCEDURE sp_get_drive_applicants(IN p_drive_id INT)
BEGIN
    SELECT c.company_name, d.role_title, u.name AS student_name, s.usn,
           s.cgpa, a.status, a.applied_at
      FROM application a
      JOIN student s   ON s.student_id = a.student_id
      JOIN app_user u  ON u.user_id = s.user_id
      JOIN drive d     ON d.drive_id = a.drive_id
      JOIN company c   ON c.company_id = d.company_id
     WHERE a.drive_id = p_drive_id
     ORDER BY a.applied_at;
END //

DELIMITER ;

-- ---------------- Views ----------------

CREATE VIEW v_student_placement_status AS
SELECT s.student_id,
       u.name AS student_name,
       s.usn,
       tu.name AS teacher_name,
       c.company_name,
       d.role_title,
       a.status AS application_status,
       o.status AS offer_status
  FROM application a
  JOIN student s      ON s.student_id = a.student_id
  JOIN app_user u     ON u.user_id = s.user_id
  LEFT JOIN teacher t ON t.teacher_id = s.teacher_id
  LEFT JOIN app_user tu ON tu.user_id = t.user_id
  JOIN drive d        ON d.drive_id = a.drive_id
  JOIN company c      ON c.company_id = d.company_id
  LEFT JOIN offer o   ON o.application_id = a.application_id;

CREATE VIEW v_teacher_summary AS
SELECT t.teacher_id,
       u.name AS teacher_name,
       COUNT(DISTINCT s.student_id) AS mentee_count,
       COUNT(DISTINCT CASE WHEN a.status = 'offered' THEN s.student_id END) AS placed_count,
       COUNT(a.application_id) AS total_applications,
       AVG(s.cgpa) AS average_cgpa
  FROM teacher t
  JOIN app_user u ON u.user_id = t.user_id
  LEFT JOIN student s   ON s.teacher_id = t.teacher_id
  LEFT JOIN application a ON a.student_id = s.student_id
 GROUP BY t.teacher_id, u.name;
