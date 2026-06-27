"""
models/user.py
----------------
Data-access functions for the `users` table. Passwords are always
hashed with werkzeug's PBKDF2-based helpers; plain-text passwords are
never stored or logged.
"""

from werkzeug.security import generate_password_hash, check_password_hash
from models.db import DBCursor


def create_user(full_name, email, password, phone=None):
    """
    Insert a new user with a securely hashed password.
    Returns the new user's id, or None if the email already exists.
    """
    password_hash = generate_password_hash(password)
    with DBCursor(commit=True) as (conn, cursor):
        cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
        if cursor.fetchone():
            return None

        cursor.execute(
            """
            INSERT INTO users (full_name, email, password_hash, phone)
            VALUES (%s, %s, %s, %s)
            """,
            (full_name, email, password_hash, phone),
        )
        return cursor.lastrowid


def get_user_by_email(email):
    with DBCursor() as (conn, cursor):
        cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
        return cursor.fetchone()


def get_user_by_id(user_id):
    with DBCursor() as (conn, cursor):
        cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))
        return cursor.fetchone()


def verify_password(stored_hash, password):
    return check_password_hash(stored_hash, password)


def update_last_login(user_id):
    with DBCursor(commit=True) as (conn, cursor):
        cursor.execute(
            "UPDATE users SET last_login_at = NOW() WHERE id = %s", (user_id,)
        )


def update_profile(user_id, full_name, phone):
    with DBCursor(commit=True) as (conn, cursor):
        cursor.execute(
            "UPDATE users SET full_name = %s, phone = %s WHERE id = %s",
            (full_name, phone, user_id),
        )


def change_password(user_id, new_password):
    password_hash = generate_password_hash(new_password)
    with DBCursor(commit=True) as (conn, cursor):
        cursor.execute(
            "UPDATE users SET password_hash = %s WHERE id = %s",
            (password_hash, user_id),
        )
