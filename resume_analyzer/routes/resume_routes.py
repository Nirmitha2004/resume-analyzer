"""
routes/resume_routes.py
---------------------------
Handles resume upload, text extraction, ATS analysis, and viewing
previous analysis reports.
"""

import os
import logging

from flask import (
    Blueprint, render_template, request, redirect, url_for, flash,
    current_app, session, jsonify, abort
)

from services.auth_helpers import login_required, current_user_id
from services.file_validator import (
    validate_upload, FileValidationError, generate_secure_filename,
    build_user_upload_dir,
)
from services.pdf_extractor import extract_text_from_pdf, PDFExtractionError
from services.ats_scorer import analyze_resume

from models.resume import create_resume, get_resume_by_id, get_resumes_by_user
from models.analysis import create_analysis_report, get_latest_report_for_resume, link_resume_skills

logger = logging.getLogger(__name__)

resume_bp = Blueprint("resume", __name__)


@resume_bp.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
    if request.method == "POST":
        user_id = current_user_id()
        file = request.files.get("resume_file")

        try:
            validate_upload(
                file,
                current_app.config["ALLOWED_EXTENSIONS"],
                current_app.config["MAX_CONTENT_LENGTH"],
            )
        except FileValidationError as exc:
            flash(str(exc), "danger")
            return render_template("upload.html")

        try:
            stored_filename = generate_secure_filename(file.filename)
            user_dir = build_user_upload_dir(current_app.config["UPLOAD_FOLDER"], user_id)
            file_path = os.path.join(user_dir, stored_filename)
            file.save(file_path)
            file_size_kb = round(os.path.getsize(file_path) / 1024, 2)
        except OSError as exc:
            logger.exception("Failed to save uploaded file")
            flash("Failed to save the uploaded file. Please try again.", "danger")
            return render_template("upload.html")

        try:
            resume_text = extract_text_from_pdf(file_path)
        except PDFExtractionError as exc:
            os.remove(file_path)
            flash(str(exc), "danger")
            return render_template("upload.html")

        resume_id = create_resume(
            user_id=user_id,
            original_filename=file.filename,
            stored_filename=stored_filename,
            file_path=file_path,
            file_size_kb=file_size_kb,
            extracted_text=resume_text,
        )

        # Run AI analysis immediately after upload
        analysis = analyze_resume(resume_text)
        create_analysis_report(
            resume_id=resume_id,
            user_id=user_id,
            ats_score=analysis["ats_score"],
            formatting_score=analysis["formatting_score"],
            skills_score=analysis["skills_score"],
            content_score=analysis["content_score"],
            strengths=analysis["strengths"],
            weaknesses=analysis["weaknesses"],
            missing_skills=analysis["missing_skills"],
            detected_skills=analysis["detected_skills"],
            word_count=analysis["word_count"],
            section_summary=analysis["section_summary"],
        )
        link_resume_skills(resume_id, analysis["detected_skills"])

        flash("Resume uploaded and analyzed successfully!", "success")
        return redirect(url_for("resume.view_report", resume_id=resume_id))

    return render_template("upload.html")


@resume_bp.route("/report/<int:resume_id>")
@login_required
def view_report(resume_id):
    user_id = current_user_id()
    resume = get_resume_by_id(resume_id, user_id=user_id)
    if not resume:
        abort(404)

    report = get_latest_report_for_resume(resume_id)
    if not report:
        flash("No analysis report found for this resume.", "warning")
        return redirect(url_for("dashboard.index"))

    return render_template("report.html", resume=resume, report=report)


@resume_bp.route("/history")
@login_required
def history():
    user_id = current_user_id()
    resumes = get_resumes_by_user(user_id)
    return render_template("history.html", resumes=resumes)


@resume_bp.route("/api/reanalyze/<int:resume_id>", methods=["POST"])
@login_required
def reanalyze(resume_id):
    """Re-run analysis on an already-uploaded resume (AJAX endpoint)."""
    user_id = current_user_id()
    resume = get_resume_by_id(resume_id, user_id=user_id)
    if not resume:
        return jsonify({"error": "Resume not found."}), 404

    analysis = analyze_resume(resume["extracted_text"])
    create_analysis_report(
        resume_id=resume_id,
        user_id=user_id,
        ats_score=analysis["ats_score"],
        formatting_score=analysis["formatting_score"],
        skills_score=analysis["skills_score"],
        content_score=analysis["content_score"],
        strengths=analysis["strengths"],
        weaknesses=analysis["weaknesses"],
        missing_skills=analysis["missing_skills"],
        detected_skills=analysis["detected_skills"],
        word_count=analysis["word_count"],
        section_summary=analysis["section_summary"],
    )
    return jsonify({"success": True, "redirect": url_for("resume.view_report", resume_id=resume_id)})
