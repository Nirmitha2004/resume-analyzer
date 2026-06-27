"""
services/auth_helpers.py
---------------------------
Shared authentication helpers used across route blueprints.
"""

from functools import wraps
from flask import session, redirect, url_for, flash, request


def login_required(view_func):
    """Redirect to login page if no authenticated user is in the session."""

    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return view_func(*args, **kwargs)

    return wrapped_view


def current_user_id():
    return session.get("user_id")
