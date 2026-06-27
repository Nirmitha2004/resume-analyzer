"""
models/resume.py
------------------
Data-access functions for the `resumes` table.
"""

from models.db import DBCursor


def create_resume(user_id, original_filename, stored_filename, file_path,
                   file_size_kb, extracted_text):
    with DBCursor(commit=True) as (conn, cursor):
        cursor.execute(
            """
            INSERT INTO resumes
                (user_id, original_filename, stored_filename, file_path,
                 file_size_kb, extracted_text)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (user_id, original_filename, stored_filename, file_path,
             file_size_kb, extracted_text),
        )
        return cursor.lastrowid


def get_resume_by_id(resume_id, user_id=None):
    """Fetch a resume by id. If user_id is given, enforces ownership."""
    with DBCursor() as (conn, cursor):
        if user_id is not None:
            cursor.execute(
                "SELECT * FROM resumes WHERE id = %s AND user_id = %s",
                (resume_id, user_id),
            )
        else:
            cursor.execute("SELECT * FROM resumes WHERE id = %s", (resume_id,))
        return cursor.fetchone()


def get_resumes_by_user(user_id, limit=50):
    with DBCursor() as (conn, cursor):
        cursor.execute(
            """
            SELECT id, original_filename, file_size_kb, upload_date
            FROM resumes
            WHERE user_id = %s AND is_active = TRUE
            ORDER BY upload_date DESC
            LIMIT %s
            """,
            (user_id, limit),
        )
        return cursor.fetchall()


def count_resumes_by_user(user_id):
    with DBCursor() as (conn, cursor):
        cursor.execute(
            "SELECT COUNT(*) AS total FROM resumes WHERE user_id = %s AND is_active = TRUE",
            (user_id,),
        )
        row = cursor.fetchone()
        return row["total"] if row else 0


def delete_resume(resume_id, user_id):
    """Soft-delete a resume (keeps history but hides it from listings)."""
    with DBCursor(commit=True) as (conn, cursor):
        cursor.execute(
            "UPDATE resumes SET is_active = FALSE WHERE id = %s AND user_id = %s",
            (resume_id, user_id),
        )
        return cursor.rowcount > 0
