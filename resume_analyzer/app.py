"""
app.py
-------
Application entrypoint. Uses the Flask application-factory pattern so
the app can be configured differently for testing/production, and
registers all route blueprints + the MySQL connection pool.
"""

import os
import logging

from flask import Flask, render_template
from werkzeug.exceptions import HTTPException

from config import get_config
from models.db import init_db


def create_app():
    app = Flask(__name__)
    app.config.from_object(get_config())

    logging.basicConfig(
        level=logging.DEBUG if app.config["DEBUG"] else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # --- Database ---
    init_db(app)

    # --- Blueprints ---
    from routes.auth_routes import auth_bp
    from routes.resume_routes import resume_bp
    from routes.dashboard_routes import dashboard_bp
    from routes.job_match_routes import job_match_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(resume_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(job_match_bp)

    # --- Root route ---
    @app.route("/")
    def home():
        from flask import session, redirect, url_for
        if "user_id" in session:
            return redirect(url_for("dashboard.index"))
        return render_template("index.html")

    register_error_handlers(app)

    return app


def register_error_handlers(app):
    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(413)
    def file_too_large(e):
        from flask import flash, redirect, url_for
        flash("Uploaded file is too large. Maximum size is 5 MB.", "danger")
        return redirect(url_for("resume.upload"))

    @app.errorhandler(500)
    def server_error(e):
        logging.getLogger(__name__).exception("Internal server error")
        return render_template("errors/500.html"), 500

    @app.errorhandler(HTTPException)
    def handle_http_exception(e):
        if e.code == 404:
            return render_template("errors/404.html"), 404
        return render_template("errors/500.html"), e.code


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=app.config["DEBUG"])
