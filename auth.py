from flask import (
    app,
    current_app,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)
import os

import json
import urllib.request
import urllib.error

from functools import wraps

import secrets
import hashlib
import smtplib

from email.message import EmailMessage

from datetime import datetime, timedelta

from extensions import db, limiter
from models import User, PasswordResetToken


# =========================================================
# AUTHENTICATION HELPERS
# =========================================================

def is_college_email(email):

    email = (email or "").strip().lower()
    domain = current_app.config["COLLEGE_EMAIL_DOMAIN"]

    if not email or not domain:
        return False

    return email.endswith("@" + domain)


def hash_reset_token(token):

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


def send_password_reset_email(user, reset_url):
    """
    Send a password-reset email through Brevo's HTTPS API.
    Keeps the existing password-reset token and URL logic unchanged.
    """

    api_key = os.environ.get("BREVO_API_KEY", "").strip()

    from_email = os.environ.get(
        "BREVO_FROM_EMAIL",
        "kampusx.notifications@gmail.com"
    ).strip()

    if not api_key or not from_email:
        current_app.logger.error(
            "Brevo configuration is incomplete. "
            "Check BREVO_API_KEY and BREVO_FROM_EMAIL."
        )
        return False

    message_text = (
        f"Hello {user.name or 'there'},\n\n"
        "A password reset was requested for your KampusX account.\n\n"
        "Use the link below to reset your password. "
        f"This link expires in "
        f"{current_app.config['PASSWORD_RESET_MINUTES']} minutes.\n\n"
        f"{reset_url}\n\n"
        "If you did not request this, you can safely ignore this email.\n\n"
        "KampusX"
    )

    payload = {
        "sender": {
            "name": "KampusX",
            "email": from_email
        },
        "to": [
            {
                "email": user.email,
                "name": user.name or "KampusX user"
            }
        ],
        "subject": "KampusX password reset",
        "textContent": message_text
    }

    api_request = urllib.request.Request(
        "https://api.brevo.com/v3/smtp/email",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "accept": "application/json",
            "api-key": api_key,
            "content-type": "application/json",
            "User-Agent": "KampusX/1.0"
        },
        method="POST"
    )

    try:
        current_app.logger.info(
            "Sending KampusX password-reset email through Brevo."
        )

        with urllib.request.urlopen(
            api_request,
            timeout=20
        ) as response:

            if response.status in (200, 201, 202):
                current_app.logger.info(
                    "Brevo accepted the password-reset email request."
                )
                return True

            current_app.logger.error(
                "Brevo returned unexpected HTTP status %s.",
                response.status
            )
            return False

    except urllib.error.HTTPError as error:
        error_body = error.read().decode(
            "utf-8",
            errors="replace"
        )

        current_app.logger.error(
            "Brevo rejected the password-reset email. "
            "HTTP status: %s. Response: %s",
            error.code,
            error_body[:1000]
        )
        return False

    except (urllib.error.URLError, TimeoutError, OSError) as error:
        current_app.logger.error(
            "Could not connect to Brevo: %s",
            error
        )
        return False

    except Exception:
        current_app.logger.exception(
            "Unexpected error while sending a password-reset email."
        )
        return False
        
def get_current_user():

    user_id = session.get("user_id")

    if not user_id:
        return None

    return db.session.get(
        User,
        user_id
    )


def login_required(function):

    @wraps(function)
    def decorated_function(*args, **kwargs):

        if not session.get("user_id"):

            flash(
                "Please login to continue.",
                "warning"
            )

            return redirect(
                url_for(
                    "login",
                    next=request.path
                )
            )

        return function(*args, **kwargs)

    return decorated_function


def admin_required(function):

    @wraps(function)
    def decorated_function(*args, **kwargs):

        user = get_current_user()

        if not user or not user.is_admin:

            flash(
                "Admin access required.",
                "danger"
            )

            return redirect(
                url_for("home")
            )

        return function(*args, **kwargs)

    return decorated_function


def register():

    if session.get("user_id"):

        return redirect(
            url_for("home")
        )

    if request.method == "POST":

        name = request.form.get(
            "name",
            ""
        ).strip()

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        password = request.form.get(
            "password",
            ""
        )

        roll_number = request.form.get(
            "roll_number",
            ""
        ).strip()

        phone = request.form.get(
            "phone",
            ""
        ).strip()

        course = request.form.get(
            "course",
            ""
        ).strip()

        if not name or not email or not password:

            flash(
                "Name, email and password are required.",
                "danger"
            )

            return render_template(
                "register.html"
            )

        if not roll_number:

            flash(
                "Roll number is required.",
                "danger"
            )

            return render_template(
                "register.html"
            )

        if not roll_number.isdigit():

            flash(
                "Please enter a valid roll number.",
                "danger"
            )

            return render_template(
                "register.html"
            )

        if not is_college_email(email):

            flash(
                "Please register using your college email address ( @"
                + current_app.config["COLLEGE_EMAIL_DOMAIN"]
                + " ).",
                "danger"
            )

            return render_template(
                "register.html"
            )

        expected_email = (
            roll_number
            + "@"
            + current_app.config["COLLEGE_EMAIL_DOMAIN"]
        ).lower()

        if email != expected_email:

            flash(
                "Your college email must match your roll number. "
                "For example: "
                + roll_number
                + "@"
                + current_app.config["COLLEGE_EMAIL_DOMAIN"],
                "danger"
            )

            return render_template(
                "register.html"
            )

        if len(password) < 8:

            flash(
                "Password must contain at least 8 characters.",
                "danger"
            )

            return render_template(
                "register.html"
            )

        existing_user = User.query.filter_by(
            email=email
        ).first()

        if existing_user:

            flash(
                "An account with this email already exists.",
                "danger"
            )

            return render_template(
                "register.html"
            )

        existing_roll_number = User.query.filter_by(
            roll_number=roll_number
        ).first()

        if existing_roll_number:

            flash(
                "An account with this roll number already exists.",
                "danger"
            )

            return render_template(
                "register.html"
            )

        user = User(
             name=name,
             email=email,
             password_hash=generate_password_hash(
                 password
            ),
             roll_number=roll_number or None,
             phone=phone or None,
             course=course or None,
             is_admin=False,
             email_verified=True
        )

        db.session.add(user)
        db.session.commit()

        session["user_id"] = user.id

        flash(
            "Account created successfully.",
            "success"
        )

        return redirect(
            url_for("profile")
        )

    return render_template(
        "register.html"
    )


def login():

    if session.get("user_id"):

        return redirect(
            url_for("home")
        )

    if request.method == "POST":

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        password = request.form.get(
            "password",
            ""
        )

        user = User.query.filter_by(
            email=email
        ).first()

        if not user or not check_password_hash(
            user.password_hash,
            password
        ):

            flash(
                "Invalid email or password.",
                "danger"
            )

            return render_template(
                "login.html"
            )

        session["user_id"] = user.id

        next_page = request.args.get(
            "next"
        )

        if (
            next_page
            and next_page.startswith("/")
            and not next_page.startswith("//")
            and not next_page.startswith("/\\")
        ):
            return redirect(next_page)

        return redirect(
            url_for("home")
        )

    return render_template(
        "login.html"
    )

@limiter.limit("3 per 15 minutes")
def forgot_password():

    if request.method == "POST":

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        # Always use the same public response so the page does not
        # reveal whether a particular account exists.
        generic_message = (
            "If a KampusX account exists for that email, a password "
            "reset link has been sent."
        )

        user = User.query.filter_by(
            email=email
        ).first()


        if user and is_college_email(user.email):
            

            PasswordResetToken.query.filter_by(
                user_id=user.id,
                used=False
            ).update({"used": True})

            raw_token = secrets.token_urlsafe(48)

            reset_record = PasswordResetToken(
                user_id=user.id,
                token_hash=hash_reset_token(raw_token),
                expires_at=(
                    datetime.utcnow()
                    + timedelta(
                        minutes=current_app.config["PASSWORD_RESET_MINUTES"]
                    )
                )
            )

            db.session.add(reset_record)
            db.session.commit()

            reset_url = url_for(
                "reset_password",
                token=raw_token,
                _external=True
            )

            if not send_password_reset_email(
                user,
                reset_url
            ):
                current_app.logger.warning(
                    "Password reset email is not configured or could not be sent."
                )

        flash(generic_message, "info")

        return redirect(
            url_for("login")
        )

    return render_template(
        "forgot_password.html"
    )


def reset_password(token):

    token_record = PasswordResetToken.query.filter_by(
        token_hash=hash_reset_token(token),
        used=False
    ).first()

    if (
        not token_record
        or token_record.expires_at < datetime.utcnow()
    ):
        flash(
            "This password reset link is invalid or has expired.",
            "danger"
        )
        return redirect(
            url_for("login")
        )

    user = db.session.get(
        User,
        token_record.user_id
    )

    if not user:
        flash(
            "This password reset link is invalid.",
            "danger"
        )
        return redirect(
            url_for("login")
        )

    if request.method == "POST":

        new_password = request.form.get(
            "password",
            ""
        )
        confirm_password = request.form.get(
            "confirm_password",
            ""
        )

        if len(new_password) < 8:
            flash(
                "Password must contain at least 8 characters.",
                "danger"
            )
            return render_template(
                "reset_password.html"
            )

        if new_password != confirm_password:
            flash(
                "Passwords do not match.",
                "danger"
            )
            return render_template(
                "reset_password.html"
            )

        user.password_hash = generate_password_hash(
            new_password
        )
        token_record.used = True
        db.session.commit()

        flash(
            "Password changed successfully. You can now login.",
            "success"
        )

        return redirect(
            url_for("login")
        )

    return render_template(
        "reset_password.html"
    )


def logout():

    session.clear()

    flash(
        "You have been logged out.",
        "success"
    )

    return redirect(
        url_for("home")
    )


# =========================================================
# AUTHENTICATION ROUTE REGISTRATION
# =========================================================

def register_auth_routes(app):
    """Register all authentication routes without changing endpoint names."""
    app.add_url_rule(
        "/register",
        endpoint="register",
        view_func=register,
        methods=["GET", "POST"]
    )

    app.add_url_rule(
        "/login",
        endpoint="login",
        view_func=login,
        methods=["GET", "POST"]
    )

    app.add_url_rule(
        "/forgot-password",
        endpoint="forgot_password",
        view_func=forgot_password,
        methods=["GET", "POST"]
    )

    app.add_url_rule(
        "/reset-password/<token>",
        endpoint="reset_password",
        view_func=reset_password,
        methods=["GET", "POST"]
    )

    app.add_url_rule(
        "/logout",
        endpoint="logout",
        view_func=logout,
        methods=["GET"]
    )
