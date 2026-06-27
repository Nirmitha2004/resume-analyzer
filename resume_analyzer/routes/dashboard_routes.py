"""
routes/dashboard_routes.py
------------------------------
Main dashboard: profile summary, upload history, previous analysis
reports, and ATS score trend over time.
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash

from services.auth_helpers import login_required, current_user_id

from models.user import get_user_by_id, update_profile, change_password, verify_password
from models.resume import get_resumes_by_user, count_resumes_by_user
from models.analysis import get_reports_by_user, get_score_trend

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
@login_required
def index():
    user_id = current_user_id()
    user = get_user_by_id(user_id)
    resumes = get_resumes_by_user(user_id, limit=5)
    reports = get_reports_by_user(user_id, limit=5)
    total_resumes = count_resumes_by_user(user_id)

    trend_rows = get_score_trend(user_id, limit=10)
    trend_labels = [row["created_at"].strftime("%b %d") for row in trend_rows]
    trend_scores = [float(row["ats_score"]) for row in trend_rows]

    latest_score = trend_scores[-1] if trend_scores else None
    average_score = round(sum(trend_scores) / len(trend_scores), 2) if trend_scores else None

    return render_template(
        "dashboard.html",
        user=user,
        resumes=resumes,
        reports=reports,
        total_resumes=total_resumes,
        trend_labels=trend_labels,
        trend_scores=trend_scores,
        latest_score=latest_score,
        average_score=average_score,
    )


@dashboard_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    user_id = current_user_id()
    user = get_user_by_id(user_id)

    if request.method == "POST":
        action = request.form.get("action")

        if action == "update_profile":
            full_name = (request.form.get("full_name") or "").strip()
            phone = (request.form.get("phone") or "").strip() or None
            if not full_name:
                flash("Full name cannot be empty.", "danger")
            else:
                update_profile(user_id, full_name, phone)
                flash("Profile updated successfully.", "success")
            return redirect(url_for("dashboard.profile"))

        if action == "change_password":
            current_password = request.form.get("current_password") or ""
            new_password = request.form.get("new_password") or ""
            confirm_password = request.form.get("confirm_new_password") or ""

            if not verify_password(user["password_hash"], current_password):
                flash("Current password is incorrect.", "danger")
            elif len(new_password) < 8:
                flash("New password must be at least 8 characters.", "danger")
            elif new_password != confirm_password:
                flash("New passwords do not match.", "danger")
            else:
                change_password(user_id, new_password)
                flash("Password changed successfully.", "success")
            return redirect(url_for("dashboard.profile"))

    return render_template("profile.html", user=user)
