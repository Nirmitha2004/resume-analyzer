"""
routes/auth_routes.py
------------------------
Handles user registration, login, and logout.
Passwords are hashed via werkzeug (see models/user.py); raw passwords
are never stored or logged.
"""

import re
import logging

from flask import Blueprint, render_template, request, redirect, url_for, session, flash

from models.user import create_user, get_user_by_email, verify_password, update_last_login

logger = logging.getLogger(__name__)

auth_bp = Blueprint("auth", __name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        full_name = (request.form.get("full_name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        confirm_password = request.form.get("confirm_password") or ""
        phone = (request.form.get("phone") or "").strip() or None

        errors = _validate_registration(full_name, email, password, confirm_password)

        if not errors:
            try:
                user_id = create_user(full_name, email, password, phone)
            except Exception as exc:  # noqa: BLE001
                logger.exception("Error creating user")
                flash("Something went wrong while creating your account. Please try again.", "danger")
                return render_template("register.html", form=request.form)

            if user_id is None:
                errors.append("An account with this email already exists.")
            else:
                flash("Account created successfully! Please log in.", "success")
                return redirect(url_for("auth.login"))

        for err in errors:
            flash(err, "danger")
        return render_template("register.html", form=request.form)

    return render_template("register.html", form={})


def _validate_registration(full_name, email, password, confirm_password):
    errors = []
    if not full_name or len(full_name) < 2:
        errors.append("Please enter your full name.")
    if not email or not EMAIL_RE.match(email):
        errors.append("Please enter a valid email address.")
    if not password or len(password) < 8:
        errors.append("Password must be at least 8 characters long.")
    if password != confirm_password:
        errors.append("Passwords do not match.")
    return errors


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""

        user = get_user_by_email(email)
        if user and verify_password(user["password_hash"], password):
            if not user.get("is_active", True):
                flash("This account has been deactivated.", "danger")
                return render_template("login.html")

            session.clear()
            session.permanent = True
            session["user_id"] = user["id"]
            session["user_name"] = user["full_name"]
            update_last_login(user["id"])

            next_url = request.args.get("next")
            flash(f"Welcome back, {user['full_name']}!", "success")
            return redirect(next_url or url_for("dashboard.index"))

        flash("Invalid email or password.", "danger")
        return render_template("login.html")

    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
