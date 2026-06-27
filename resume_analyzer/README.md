# ResumeIQ — AI Resume Analyzer

A production-ready, full-stack web application that analyzes resumes for ATS (Applicant
Tracking System) compatibility, extracts technical skills, scores resumes 0–100, and
compares resumes against job descriptions to surface missing keywords.

Built with **Flask**, **MySQL**, vanilla **HTML/CSS/JS**, and rule-based **NLP/ML**
(scikit-learn TF-IDF + curated skill-matching) — no external AI API required.

---

## Features

- **Authentication** — registration, login, logout, hashed passwords (PBKDF2/scrypt via Werkzeug)
- **Resume upload** — secure PDF upload with extension + magic-byte validation, 5MB limit
- **Resume analysis**
  - Text extraction (pdfplumber, with pypdf fallback)
  - Skill detection across 75+ technical/soft skills, categorized
  - ATS score (0–100) = weighted blend of skills, formatting, content, contact-info sub-scores
  - Strengths / weaknesses feedback
  - Missing-skill recommendations (category-aware)
- **Job description matching** — paste a JD, get a match % (TF-IDF cosine similarity +
  keyword coverage), matched keywords, missing keywords
- **Dashboard** — profile summary, upload history, recent reports, ATS score trend chart
- **Responsive UI** — dark "scanning" themed design, mobile nav, client-side form validation

---

## Project Structure

```
resume_analyzer/
├── app.py                  # Flask app factory + entrypoint
├── config.py                # Config (env-based: DB, secret key, upload limits)
├── requirements.txt
├── .env.example              # Copy to .env and fill in
├── database/
│   └── schema.sql            # Full MySQL schema + seed data (75 skills)
├── models/                   # Data-access layer (raw SQL, parameterized)
│   ├── db.py                  # Connection pool
│   ├── user.py
│   ├── resume.py
│   ├── analysis.py
│   └── job_match.py
├── routes/                   # Flask blueprints
│   ├── auth_routes.py          # /register /login /logout
│   ├── resume_routes.py         # /upload /report/<id> /history
│   ├── dashboard_routes.py      # /dashboard /profile
│   └── job_match_routes.py      # /job-match
├── services/                 # Business logic / "AI" layer
│   ├── pdf_extractor.py        # PDF -> text
│   ├── skill_extractor.py       # Skill dictionary + regex matching
│   ├── ats_scorer.py            # ATS scoring + feedback engine
│   ├── jd_matcher.py            # TF-IDF job-description matching
│   ├── file_validator.py        # Upload security
│   └── auth_helpers.py          # @login_required decorator
├── templates/                 # Jinja2 HTML
├── static/{css,js,images}/
└── uploads/                   # Per-user uploaded PDFs (gitignored)
```

---

## Setup

### 1. Prerequisites
- Python 3.10+
- MySQL 8.0+ (or MariaDB 10.6+)

### 2. Clone & install dependencies
```bash
cd resume_analyzer
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Set up the database
```bash
mysql -u root -p < database/schema.sql
```
This creates the `resume_analyzer` database, all 6 tables, and seeds 75 common skills.

### 4. Configure environment
```bash
cp .env.example .env
```
Edit `.env` with your MySQL credentials and a real secret key:
```
FLASK_ENV=development
FLASK_DEBUG=True
SECRET_KEY=replace-with-a-long-random-string

MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_mysql_password
MYSQL_DATABASE=resume_analyzer
```

### 5. Run
```bash
python3 app.py
```
Visit `http://localhost:5000`.

For production, use a WSGI server instead of the Flask dev server:
```bash
gunicorn -w 4 -b 0.0.0.0:8000 app:app
```
and set `FLASK_ENV=production` / `FLASK_DEBUG=False` in `.env`.

---

## Database Schema

| Table | Purpose |
|---|---|
| `users` | Accounts, hashed passwords, profile info |
| `resumes` | Uploaded file metadata + extracted text |
| `skills` | Master dictionary of 75 technical/soft skills, categorized, weighted |
| `resume_skills` | Many-to-many: skills detected in a given resume |
| `analysis_reports` | ATS score, sub-scores, strengths/weaknesses/missing-skills (JSON) |
| `job_matches` | JD text, match %, matched/missing keywords (JSON) per resume |

See `database/schema.sql` for full DDL with foreign keys, indexes, and seed data.

---

## How the "AI" works

This project deliberately avoids requiring an external LLM/AI API, so it runs fully
offline and deterministically:

- **Skill extraction**: a curated dictionary of 75+ skills (languages, frameworks,
  databases, cloud/DevOps, data science, tools, soft skills) matched against resume
  text with word-boundary-safe regex (correctly handles symbols like `C++`, `C#`).
- **ATS score**: a weighted composite —
  `35% skills coverage + 25% content quality + 25% formatting/sections + 15% contact info`.
  Content quality considers resume length, action-verb usage, and quantified
  achievements (e.g. "increased X by 40%").
- **Missing-skill recommendations**: prioritizes skill categories the resume is
  already engaging with (e.g. if it has MySQL, it suggests other databases first)
  rather than generic suggestions.
- **JD matching**: blends TF-IDF cosine similarity (scikit-learn) with literal
  keyword-coverage of the JD's important terms, so the score reacts clearly and
  explainably to what's actually missing.

---

## Security Notes

- Passwords hashed with Werkzeug's `generate_password_hash` (PBKDF2/scrypt) — never stored in plaintext.
- File uploads validated by both extension **and** binary magic-bytes (prevents renamed non-PDFs).
- Uploaded files stored in per-user subfolders with UUID-prefixed filenames (prevents path traversal / overwrite).
- All SQL is parameterized (no string-built queries) — protected against SQL injection.
- Resume/report/job-match access is always scoped by `user_id` ownership checks — one user cannot view another's data.
- Session cookies are `HttpOnly`, `SameSite=Lax`, with an 8-hour expiry.

---

## Tech Stack Summary

| Layer | Technology |
|---|---|
| Backend | Flask 3.x, Blueprints, application factory pattern |
| Database | MySQL 8 / MariaDB, `mysql-connector-python` with connection pooling |
| PDF parsing | `pdfplumber` (primary), `pypdf` (fallback) |
| ML/NLP | `scikit-learn` (TF-IDF + cosine similarity), regex-based skill matching |
| Frontend | HTML5, CSS3 (custom design system, no framework), vanilla JS |
| Charts | Chart.js (ATS score trend on dashboard) |
