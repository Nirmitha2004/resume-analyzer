-- =====================================================================
-- AI Resume Analyzer - MySQL Database Schema
-- =====================================================================
-- Run with: mysql -u root -p < schema.sql
-- =====================================================================

CREATE DATABASE IF NOT EXISTS resume_analyzer
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE resume_analyzer;

-- ---------------------------------------------------------------------
-- Table: users
-- Stores registered user accounts. Passwords are hashed (never plain).
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    full_name       VARCHAR(120)    NOT NULL,
    email           VARCHAR(150)    NOT NULL UNIQUE,
    password_hash   VARCHAR(255)    NOT NULL,
    phone           VARCHAR(20)     DEFAULT NULL,
    profile_image   VARCHAR(255)    DEFAULT NULL,
    created_at      TIMESTAMP       DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP       DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    last_login_at   TIMESTAMP       NULL DEFAULT NULL,
    is_active       BOOLEAN         DEFAULT TRUE,

    INDEX idx_users_email (email)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- Table: resumes
-- Stores metadata about each uploaded resume file (the file itself
-- lives on disk under /uploads/<user_id>/<filename>).
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS resumes (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    user_id         INT             NOT NULL,
    original_filename VARCHAR(255) NOT NULL,
    stored_filename VARCHAR(255)    NOT NULL,
    file_path       VARCHAR(500)    NOT NULL,
    file_size_kb    INT             DEFAULT 0,
    extracted_text  LONGTEXT,
    upload_date     TIMESTAMP       DEFAULT CURRENT_TIMESTAMP,
    is_active        BOOLEAN        DEFAULT TRUE,

    CONSTRAINT fk_resumes_user
        FOREIGN KEY (user_id) REFERENCES users(id)
        ON DELETE CASCADE,

    INDEX idx_resumes_user (user_id)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- Table: skills
-- Master dictionary of known technical / soft skills used for
-- extraction and gap analysis. Categorized for better reporting.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS skills (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    skill_name      VARCHAR(100)    NOT NULL UNIQUE,
    category        VARCHAR(50)     NOT NULL,   -- e.g. 'Programming Language', 'Framework', 'Database', 'Cloud', 'Soft Skill'
    weight          DECIMAL(3,2)    DEFAULT 1.00, -- relative importance for scoring
    created_at      TIMESTAMP       DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_skills_category (category)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- Table: resume_skills (mapping table)
-- Skills detected within a specific resume (many-to-many).
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS resume_skills (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    resume_id       INT             NOT NULL,
    skill_id        INT             NOT NULL,
    occurrences     INT             DEFAULT 1,

    CONSTRAINT fk_resume_skills_resume
        FOREIGN KEY (resume_id) REFERENCES resumes(id)
        ON DELETE CASCADE,
    CONSTRAINT fk_resume_skills_skill
        FOREIGN KEY (skill_id) REFERENCES skills(id)
        ON DELETE CASCADE,

    UNIQUE KEY uq_resume_skill (resume_id, skill_id),
    INDEX idx_resume_skills_resume (resume_id)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- Table: analysis_reports
-- Stores the result of running the AI analysis on a resume:
-- ATS score, strengths, weaknesses, missing skills, etc.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS analysis_reports (
    id                  INT AUTO_INCREMENT PRIMARY KEY,
    resume_id           INT             NOT NULL,
    user_id             INT             NOT NULL,
    ats_score           DECIMAL(5,2)    NOT NULL DEFAULT 0.00,
    formatting_score    DECIMAL(5,2)    DEFAULT 0.00,
    skills_score        DECIMAL(5,2)    DEFAULT 0.00,
    content_score       DECIMAL(5,2)    DEFAULT 0.00,
    strengths           JSON,
    weaknesses          JSON,
    missing_skills      JSON,
    detected_skills      JSON,
    word_count          INT             DEFAULT 0,
    section_summary     JSON,          -- which standard sections were detected
    created_at          TIMESTAMP       DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_analysis_resume
        FOREIGN KEY (resume_id) REFERENCES resumes(id)
        ON DELETE CASCADE,
    CONSTRAINT fk_analysis_user
        FOREIGN KEY (user_id) REFERENCES users(id)
        ON DELETE CASCADE,

    INDEX idx_analysis_user (user_id),
    INDEX idx_analysis_resume (resume_id)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- Table: job_matches
-- Stores job-description matching results for a resume.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS job_matches (
    id                  INT AUTO_INCREMENT PRIMARY KEY,
    resume_id           INT             NOT NULL,
    user_id             INT             NOT NULL,
    job_title           VARCHAR(150)    DEFAULT NULL,
    job_description     LONGTEXT        NOT NULL,
    match_percentage    DECIMAL(5,2)    NOT NULL DEFAULT 0.00,
    matched_keywords    JSON,
    missing_keywords    JSON,
    created_at          TIMESTAMP       DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_jobmatch_resume
        FOREIGN KEY (resume_id) REFERENCES resumes(id)
        ON DELETE CASCADE,
    CONSTRAINT fk_jobmatch_user
        FOREIGN KEY (user_id) REFERENCES users(id)
        ON DELETE CASCADE,

    INDEX idx_jobmatch_user (user_id),
    INDEX idx_jobmatch_resume (resume_id)
) ENGINE=InnoDB;

-- =====================================================================
-- Seed data: common technical & soft skills
-- =====================================================================
INSERT INTO skills (skill_name, category, weight) VALUES
-- Programming Languages
('Python', 'Programming Language', 1.00),
('Java', 'Programming Language', 1.00),
('JavaScript', 'Programming Language', 1.00),
('TypeScript', 'Programming Language', 0.90),
('C++', 'Programming Language', 0.90),
('C#', 'Programming Language', 0.90),
('Go', 'Programming Language', 0.85),
('Rust', 'Programming Language', 0.80),
('PHP', 'Programming Language', 0.75),
('Ruby', 'Programming Language', 0.75),
('Swift', 'Programming Language', 0.75),
('Kotlin', 'Programming Language', 0.75),
('R', 'Programming Language', 0.75),
('SQL', 'Programming Language', 1.00),
('Scala', 'Programming Language', 0.70),
-- Frameworks
('Flask', 'Framework', 0.90),
('Django', 'Framework', 0.90),
('FastAPI', 'Framework', 0.85),
('React', 'Framework', 1.00),
('Angular', 'Framework', 0.90),
('Vue.js', 'Framework', 0.85),
('Node.js', 'Framework', 1.00),
('Express.js', 'Framework', 0.85),
('Spring Boot', 'Framework', 0.90),
('Laravel', 'Framework', 0.75),
('Next.js', 'Framework', 0.85),
('Bootstrap', 'Framework', 0.70),
('Tailwind CSS', 'Framework', 0.75),
-- Databases
('MySQL', 'Database', 0.95),
('PostgreSQL', 'Database', 0.95),
('MongoDB', 'Database', 0.90),
('SQLite', 'Database', 0.70),
('Redis', 'Database', 0.85),
('Oracle', 'Database', 0.80),
('Cassandra', 'Database', 0.70),
('DynamoDB', 'Database', 0.75),
-- Cloud / DevOps
('AWS', 'Cloud/DevOps', 1.00),
('Azure', 'Cloud/DevOps', 0.95),
('Google Cloud Platform', 'Cloud/DevOps', 0.90),
('Docker', 'Cloud/DevOps', 1.00),
('Kubernetes', 'Cloud/DevOps', 0.95),
('Jenkins', 'Cloud/DevOps', 0.80),
('CI/CD', 'Cloud/DevOps', 0.90),
('Terraform', 'Cloud/DevOps', 0.80),
('Ansible', 'Cloud/DevOps', 0.70),
('Git', 'Cloud/DevOps', 1.00),
('GitHub', 'Cloud/DevOps', 0.85),
('Linux', 'Cloud/DevOps', 0.85),
-- Data Science / AI
('Machine Learning', 'Data Science/AI', 1.00),
('Deep Learning', 'Data Science/AI', 0.95),
('TensorFlow', 'Data Science/AI', 0.90),
('PyTorch', 'Data Science/AI', 0.90),
('NLP', 'Data Science/AI', 0.85),
('Pandas', 'Data Science/AI', 0.90),
('NumPy', 'Data Science/AI', 0.85),
('Scikit-learn', 'Data Science/AI', 0.85),
('Data Analysis', 'Data Science/AI', 0.90),
('Data Visualization', 'Data Science/AI', 0.80),
('Tableau', 'Data Science/AI', 0.75),
('Power BI', 'Data Science/AI', 0.75),
-- Tools
('Jira', 'Tool', 0.70),
('Postman', 'Tool', 0.70),
('VS Code', 'Tool', 0.60),
('Figma', 'Tool', 0.65),
('Excel', 'Tool', 0.70),
-- Soft Skills
('Communication', 'Soft Skill', 0.60),
('Leadership', 'Soft Skill', 0.65),
('Teamwork', 'Soft Skill', 0.60),
('Problem Solving', 'Soft Skill', 0.70),
('Time Management', 'Soft Skill', 0.55),
('Project Management', 'Soft Skill', 0.70),
('Agile', 'Soft Skill', 0.75),
('Scrum', 'Soft Skill', 0.70),
('Critical Thinking', 'Soft Skill', 0.60),
('Adaptability', 'Soft Skill', 0.55)
ON DUPLICATE KEY UPDATE skill_name = skill_name;
