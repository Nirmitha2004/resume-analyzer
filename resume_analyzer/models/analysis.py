"""
models/analysis.py
--------------------
Data-access functions for the `analysis_reports` table, plus helpers
for the `skills` / `resume_skills` mapping tables.
"""

import json
from models.db import DBCursor


def create_analysis_report(resume_id, user_id, ats_score, formatting_score,
                            skills_score, content_score, strengths,
                            weaknesses, missing_skills, detected_skills,
                            word_count, section_summary):
    with DBCursor(commit=True) as (conn, cursor):
        cursor.execute(
            """
            INSERT INTO analysis_reports
                (resume_id, user_id, ats_score, formatting_score, skills_score,
                 content_score, strengths, weaknesses, missing_skills,
                 detected_skills, word_count, section_summary)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                resume_id, user_id, ats_score, formatting_score, skills_score,
                content_score, json.dumps(strengths), json.dumps(weaknesses),
                json.dumps(missing_skills), json.dumps(detected_skills),
                word_count, json.dumps(section_summary),
            ),
        )
        return cursor.lastrowid


def get_report_by_id(report_id, user_id=None):
    with DBCursor() as (conn, cursor):
        if user_id is not None:
            cursor.execute(
                "SELECT * FROM analysis_reports WHERE id = %s AND user_id = %s",
                (report_id, user_id),
            )
        else:
            cursor.execute(
                "SELECT * FROM analysis_reports WHERE id = %s", (report_id,)
            )
        row = cursor.fetchone()
        return _deserialize_report(row)


def get_latest_report_for_resume(resume_id):
    with DBCursor() as (conn, cursor):
        cursor.execute(
            """
            SELECT * FROM analysis_reports
            WHERE resume_id = %s
            ORDER BY created_at DESC LIMIT 1
            """,
            (resume_id,),
        )
        row = cursor.fetchone()
        return _deserialize_report(row)


def get_reports_by_user(user_id, limit=50):
    with DBCursor() as (conn, cursor):
        cursor.execute(
            """
            SELECT ar.id, ar.resume_id, ar.ats_score, ar.created_at,
                   r.original_filename
            FROM analysis_reports ar
            JOIN resumes r ON r.id = ar.resume_id
            WHERE ar.user_id = %s
            ORDER BY ar.created_at DESC
            LIMIT %s
            """,
            (user_id, limit),
        )
        return cursor.fetchall()


def get_score_trend(user_id, limit=10):
    """Return chronological list of (date, ats_score) for trend charting."""
    with DBCursor() as (conn, cursor):
        cursor.execute(
            """
            SELECT ats_score, created_at
            FROM analysis_reports
            WHERE user_id = %s
            ORDER BY created_at ASC
            LIMIT %s
            """,
            (user_id, limit),
        )
        return cursor.fetchall()


def _deserialize_report(row):
    if not row:
        return None
    for field in ("strengths", "weaknesses", "missing_skills",
                   "detected_skills", "section_summary"):
        if row.get(field):
            try:
                row[field] = json.loads(row[field])
            except (TypeError, ValueError):
                pass
    return row


# ---------------------------------------------------------------------
# Skills dictionary helpers
# ---------------------------------------------------------------------

def get_all_skills():
    with DBCursor() as (conn, cursor):
        cursor.execute("SELECT id, skill_name, category, weight FROM skills")
        return cursor.fetchall()


def link_resume_skills(resume_id, skill_names):
    """Link detected skill names to a resume in the resume_skills table."""
    if not skill_names:
        return
    with DBCursor(commit=True) as (conn, cursor):
        cursor.execute(
            "SELECT id, skill_name FROM skills WHERE skill_name IN ({})".format(
                ",".join(["%s"] * len(skill_names))
            ),
            tuple(skill_names),
        )
        rows = cursor.fetchall()
        for row in rows:
            cursor.execute(
                """
                INSERT INTO resume_skills (resume_id, skill_id)
                VALUES (%s, %s)
                ON DUPLICATE KEY UPDATE occurrences = occurrences + 1
                """,
                (resume_id, row["id"]),
            )
