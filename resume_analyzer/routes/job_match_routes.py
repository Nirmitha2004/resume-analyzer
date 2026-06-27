"""
routes/job_match_routes.py
------------------------------
Lets a user paste a job description and compare it against one of
their uploaded resumes to get a match percentage and missing keywords.
"""

import logging

from flask import (
    Blueprint, render_template, request, redirect, url_for, flash, abort
)

from services.auth_helpers import login_required, current_user_id
from services.jd_matcher import calculate_match

from models.resume import get_resumes_by_user, get_resume_by_id
from models.job_match import create_job_match, get_job_match_by_id, get_job_matches_by_user

logger = logging.getLogger(__name__)

job_match_bp = Blueprint("job_match", __name__)


@job_match_bp.route("/job-match", methods=["GET", "POST"])
@login_required
def match():
    user_id = current_user_id()
    resumes = get_resumes_by_user(user_id)

    if request.method == "POST":
        resume_id = request.form.get("resume_id", type=int)
        job_title = (request.form.get("job_title") or "").strip()
        job_description = (request.form.get("job_description") or "").strip()

        if not resume_id:
            flash("Please select a resume.", "danger")
            return render_template("job_match.html", resumes=resumes)

        if not job_description or len(job_description) < 30:
            flash("Please paste a more complete job description (at least 30 characters).", "danger")
            return render_template("job_match.html", resumes=resumes)

        resume = get_resume_by_id(resume_id, user_id=user_id)
        if not resume:
            abort(404)

        result = calculate_match(resume["extracted_text"], job_description)

        match_id = create_job_match(
            resume_id=resume_id,
            user_id=user_id,
            job_title=job_title or None,
            job_description=job_description,
            match_percentage=result["match_percentage"],
            matched_keywords=result["matched_keywords"],
            missing_keywords=result["missing_keywords"],
        )

        return redirect(url_for("job_match.view_match", match_id=match_id))

    return render_template("job_match.html", resumes=resumes)


@job_match_bp.route("/job-match/<int:match_id>")
@login_required
def view_match(match_id):
    user_id = current_user_id()
    job_match = get_job_match_by_id(match_id, user_id=user_id)
    if not job_match:
        abort(404)
    return render_template("job_match_result.html", match=job_match)


@job_match_bp.route("/job-match/history")
@login_required
def history():
    user_id = current_user_id()
    matches = get_job_matches_by_user(user_id)
    return render_template("job_match_history.html", matches=matches)
