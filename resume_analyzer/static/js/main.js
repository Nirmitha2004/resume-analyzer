/* =====================================================================
   ResumeIQ — main.js
   Handles: mobile nav toggle, client-side form validation, and the
   file-upload dropzone interactions.
   ===================================================================== */

document.addEventListener('DOMContentLoaded', function () {
    initNavToggle();
    initFlashAutoDismiss();
    initRegisterValidation();
    initLoginValidation();
    initUploadDropzone();
    initJobMatchValidation();
    initProfileValidation();
});

/* ---------------------------------------------------------------------
   Mobile nav toggle
   --------------------------------------------------------------------- */
function initNavToggle() {
    const toggle = document.getElementById('navToggle');
    const links = document.getElementById('navLinks');
    if (!toggle || !links) return;

    toggle.addEventListener('click', function () {
        links.classList.toggle('open');
    });
}

/* ---------------------------------------------------------------------
   Auto-dismiss flash messages after a few seconds
   --------------------------------------------------------------------- */
function initFlashAutoDismiss() {
    const flashes = document.querySelectorAll('.flash');
    flashes.forEach(function (flash) {
        setTimeout(function () {
            flash.style.transition = 'opacity 0.3s ease';
            flash.style.opacity = '0';
            setTimeout(function () { flash.remove(); }, 300);
        }, 6000);
    });
}

/* ---------------------------------------------------------------------
   Shared validation helpers
   --------------------------------------------------------------------- */
function showFieldError(input, message) {
    clearFieldError(input);
    const error = document.createElement('div');
    error.className = 'form-error';
    error.textContent = message;
    error.setAttribute('data-js-error', 'true');
    input.insertAdjacentElement('afterend', error);
    input.style.borderColor = 'var(--danger)';
}

function clearFieldError(input) {
    input.style.borderColor = '';
    const next = input.nextElementSibling;
    if (next && next.getAttribute('data-js-error') === 'true') {
        next.remove();
    }
}

function isValidEmail(value) {
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value);
}

/* ---------------------------------------------------------------------
   Registration form validation
   --------------------------------------------------------------------- */
function initRegisterValidation() {
    const form = document.getElementById('registerForm');
    if (!form) return;

    form.addEventListener('submit', function (e) {
        let valid = true;

        const fullName = form.querySelector('#full_name');
        const email = form.querySelector('#email');
        const password = form.querySelector('#password');
        const confirmPassword = form.querySelector('#confirm_password');

        [fullName, email, password, confirmPassword].forEach(clearFieldError);

        if (fullName.value.trim().length < 2) {
            showFieldError(fullName, 'Please enter your full name.');
            valid = false;
        }

        if (!isValidEmail(email.value.trim())) {
            showFieldError(email, 'Please enter a valid email address.');
            valid = false;
        }

        if (password.value.length < 8) {
            showFieldError(password, 'Password must be at least 8 characters.');
            valid = false;
        }

        if (password.value !== confirmPassword.value) {
            showFieldError(confirmPassword, 'Passwords do not match.');
            valid = false;
        }

        if (!valid) e.preventDefault();
    });
}

/* ---------------------------------------------------------------------
   Login form validation
   --------------------------------------------------------------------- */
function initLoginValidation() {
    const form = document.getElementById('loginForm');
    if (!form) return;

    form.addEventListener('submit', function (e) {
        let valid = true;
        const email = form.querySelector('#email');
        const password = form.querySelector('#password');

        clearFieldError(email);
        clearFieldError(password);

        if (!isValidEmail(email.value.trim())) {
            showFieldError(email, 'Please enter a valid email address.');
            valid = false;
        }
        if (password.value.length === 0) {
            showFieldError(password, 'Please enter your password.');
            valid = false;
        }
        if (!valid) e.preventDefault();
    });
}

/* ---------------------------------------------------------------------
   Profile / password change validation
   --------------------------------------------------------------------- */
function initProfileValidation() {
    const form = document.getElementById('passwordChangeForm');
    if (!form) return;

    form.addEventListener('submit', function (e) {
        let valid = true;
        const newPassword = form.querySelector('#new_password');
        const confirmNewPassword = form.querySelector('#confirm_new_password');

        clearFieldError(newPassword);
        clearFieldError(confirmNewPassword);

        if (newPassword.value.length < 8) {
            showFieldError(newPassword, 'New password must be at least 8 characters.');
            valid = false;
        }
        if (newPassword.value !== confirmNewPassword.value) {
            showFieldError(confirmNewPassword, 'Passwords do not match.');
            valid = false;
        }
        if (!valid) e.preventDefault();
    });
}

/* ---------------------------------------------------------------------
   Job description matching form validation
   --------------------------------------------------------------------- */
function initJobMatchValidation() {
    const form = document.getElementById('jobMatchForm');
    if (!form) return;

    form.addEventListener('submit', function (e) {
        let valid = true;
        const resumeSelect = form.querySelector('#resume_id');
        const jobDescription = form.querySelector('#job_description');

        clearFieldError(jobDescription);

        if (resumeSelect && !resumeSelect.value) {
            alert('Please select a resume to compare.');
            valid = false;
        }

        if (jobDescription.value.trim().length < 30) {
            showFieldError(jobDescription, 'Please paste a more complete job description (30+ characters).');
            valid = false;
        }

        if (!valid) e.preventDefault();
    });

    const charCount = document.getElementById('jdCharCount');
    const textarea = document.getElementById('job_description');
    if (charCount && textarea) {
        textarea.addEventListener('input', function () {
            charCount.textContent = textarea.value.length + ' characters';
        });
    }
}

/* ---------------------------------------------------------------------
   Upload dropzone: drag & drop + click-to-browse + filename preview
   --------------------------------------------------------------------- */
function initUploadDropzone() {
    const dropzone = document.getElementById('dropzone');
    const fileInput = document.getElementById('resume_file');
    const filenameLabel = document.getElementById('dropzoneFilename');
    const uploadForm = document.getElementById('uploadForm');
    const submitBtn = document.getElementById('uploadSubmitBtn');

    if (!dropzone || !fileInput) return;

    dropzone.addEventListener('click', function () {
        fileInput.click();
    });

    dropzone.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            fileInput.click();
        }
    });

    ['dragenter', 'dragover'].forEach(function (eventName) {
        dropzone.addEventListener(eventName, function (e) {
            e.preventDefault();
            dropzone.classList.add('dragover');
        });
    });

    ['dragleave', 'drop'].forEach(function (eventName) {
        dropzone.addEventListener(eventName, function (e) {
            e.preventDefault();
            dropzone.classList.remove('dragover');
        });
    });

    dropzone.addEventListener('drop', function (e) {
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            fileInput.files = files;
            updateFilenamePreview(files[0]);
        }
    });

    fileInput.addEventListener('change', function () {
        if (fileInput.files.length > 0) {
            updateFilenamePreview(fileInput.files[0]);
        }
    });

    function updateFilenamePreview(file) {
        if (!filenameLabel) return;

        if (!file.name.toLowerCase().endsWith('.pdf')) {
            filenameLabel.textContent = 'Only PDF files are supported.';
            filenameLabel.style.color = 'var(--danger)';
            filenameLabel.style.display = 'block';
            fileInput.value = '';
            return;
        }

        const sizeMb = (file.size / (1024 * 1024)).toFixed(2);
        if (file.size > 5 * 1024 * 1024) {
            filenameLabel.textContent = 'File exceeds 5 MB limit (' + sizeMb + ' MB).';
            filenameLabel.style.color = 'var(--danger)';
            filenameLabel.style.display = 'block';
            fileInput.value = '';
            return;
        }

        filenameLabel.textContent = '✓ ' + file.name + ' (' + sizeMb + ' MB)';
        filenameLabel.style.color = 'var(--signal)';
        filenameLabel.style.display = 'block';
    }

    if (uploadForm && submitBtn) {
        uploadForm.addEventListener('submit', function (e) {
            if (!fileInput.files || fileInput.files.length === 0) {
                e.preventDefault();
                alert('Please choose a PDF resume to upload.');
                return;
            }
            submitBtn.disabled = true;
            submitBtn.textContent = 'Analyzing resume...';
        });
    }
}
