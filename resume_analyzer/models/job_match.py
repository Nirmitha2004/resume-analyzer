"""
models/job_match.py
---------------------
Data-access functions for the `job_matches` table.
"""

import json
from models.db import DBCursor


def create_job_match(resume_id, user_id, job_title, job_description,
                      match_percentage, matched_keywords, missing_keywords):
    with DBCursor(commit=True) as (conn, cursor):
        cursor.execute(
            """
            INSERT INTO job_matches
                (resume_id, user_id, job_title, job_description,
                 match_percentage, matched_keywords, missing_keywords)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                resume_id, user_id, job_title, job_description,
                match_percentage, json.dumps(matched_keywords),
                json.dumps(missing_keywords),
            ),
        )
        return cursor.lastrowid


def get_job_match_by_id(match_id, user_id=None):
    with DBCursor() as (conn, cursor):
        if user_id is not None:
            cursor.execute(
                "SELECT * FROM job_matches WHERE id = %s AND user_id = %s",
                (match_id, user_id),
            )
        else:
            cursor.execute("SELECT * FROM job_matches WHERE id = %s", (match_id,))
        row = cursor.fetchone()
        return _deserialize(row)


def get_job_matches_by_user(user_id, limit=50):
    with DBCursor() as (conn, cursor):
        cursor.execute(
            """
            SELECT jm.id, jm.job_title, jm.match_percentage, jm.created_at,
                   r.original_filename
            FROM job_matches jm
            JOIN resumes r ON r.id = jm.resume_id
            WHERE jm.user_id = %s
            ORDER BY jm.created_at DESC
            LIMIT %s
            """,
            (user_id, limit),
        )
        return cursor.fetchall()


def _deserialize(row):
    if not row:
        return None
    for field in ("matched_keywords", "missing_keywords"):
        if row.get(field):
            try:
                row[field] = json.loads(row[field])
            except (TypeError, ValueError):
                pass
    return row
