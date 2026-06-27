"""
services/file_validator.py
-----------------------------
Validates uploaded files before they are saved to disk. Checks both the
file extension and the actual binary signature (magic bytes) so a
malicious file can't simply be renamed to bypass extension checks.
"""

import os
import uuid
from werkzeug.utils import secure_filename

PDF_MAGIC_BYTES = b"%PDF-"
MAX_FILENAME_LENGTH = 150


class FileValidationError(Exception):
    """Raised when an uploaded file fails validation."""


def allowed_extension(filename, allowed_extensions):
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in allowed_extensions


def validate_pdf_signature(file_stream):
    """Check the first bytes of the file match the PDF magic number."""
    file_stream.seek(0)
    header = file_stream.read(len(PDF_MAGIC_BYTES))
    file_stream.seek(0)
    return header == PDF_MAGIC_BYTES


def validate_upload(file, allowed_extensions, max_size_bytes):
    """
    Run all validation checks on an incoming werkzeug FileStorage object.
    Raises FileValidationError with a user-friendly message on failure.
    """
    if file is None or file.filename == "":
        raise FileValidationError("No file was selected.")

    if not allowed_extension(file.filename, allowed_extensions):
        raise FileValidationError("Only PDF files are allowed.")

    # Size check
    file.stream.seek(0, os.SEEK_END)
    size = file.stream.tell()
    file.stream.seek(0)
    if size == 0:
        raise FileValidationError("The uploaded file is empty.")
    if size > max_size_bytes:
        max_mb = max_size_bytes / (1024 * 1024)
        raise FileValidationError(f"File is too large. Maximum size is {max_mb:.0f} MB.")

    # Magic-byte check guards against renamed non-PDF files
    if not validate_pdf_signature(file.stream):
        raise FileValidationError("File content does not match a valid PDF.")

    return size


def generate_secure_filename(original_filename):
    """
    Build a safe, unique filename for storage: sanitize the original
    name and prefix it with a UUID to avoid collisions / overwrites.
    """
    safe_name = secure_filename(original_filename)[:MAX_FILENAME_LENGTH]
    if not safe_name:
        safe_name = "resume.pdf"
    unique_prefix = uuid.uuid4().hex[:12]
    return f"{unique_prefix}_{safe_name}"


def build_user_upload_dir(upload_root, user_id):
    """Each user gets their own subfolder under uploads/ for isolation."""
    user_dir = os.path.join(upload_root, str(user_id))
    os.makedirs(user_dir, exist_ok=True)
    return user_dir
