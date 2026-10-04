from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    send_from_directory,
    session,
    flash
)

from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash

from sqlalchemy import inspect, text

from functools import wraps

import os
from dotenv import load_dotenv

import secrets
import hashlib
import smtplib
from email.message import EmailMessage
from datetime import datetime, timedelta, timezone

load_dotenv()

# =========================================================
# APP CONFIGURATION
# =========================================================

app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///campus.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Secret key must be provided through the environment.
app.config["SECRET_KEY"] = os.environ.get(
    "KAMPUSX_SECRET_KEY"
)

# Enable CSRF protection after SECRET_KEY is configured.
csrf = CSRFProtect(app)

app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

# =========================================================
# ACCOUNT / SECURITY CONFIGURATION
# =========================================================

# KIIT accounts use the kiit.ac.in domain. Keep this in an
# environment variable when deploying so another college can
# use KampusX without changing the source code.
app.config["COLLEGE_EMAIL_DOMAIN"] = os.environ.get(
    "KAMPUSX_COLLEGE_EMAIL_DOMAIN",
    "kiit.ac.in"
).strip().lower().lstrip("@").rstrip(".")

app.config["PASSWORD_RESET_MINUTES"] = int(
    os.environ.get("KAMPUSX_PASSWORD_RESET_MINUTES", "30")
)

app.config["SMTP_HOST"] = os.environ.get("KAMPUSX_SMTP_HOST", "")
app.config["SMTP_PORT"] = int(os.environ.get("KAMPUSX_SMTP_PORT", "587"))
app.config["SMTP_USERNAME"] = os.environ.get("KAMPUSX_SMTP_USERNAME", "")
app.config["SMTP_PASSWORD"] = os.environ.get("KAMPUSX_SMTP_PASSWORD", "")
app.config["SMTP_FROM_EMAIL"] = os.environ.get(
    "KAMPUSX_SMTP_FROM_EMAIL",
    app.config["SMTP_USERNAME"]
)
app.config["SMTP_USE_TLS"] = os.environ.get(
    "KAMPUSX_SMTP_USE_TLS",
    "true"
).lower() == "true"

# Safer browser-side session settings. HTTPS should be enabled
# before setting SESSION_COOKIE_SECURE=true in production.
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = (
    os.environ.get("KAMPUSX_HTTPS", "false").lower() == "true"
)


# =========================================================
# UPLOAD FOLDERS
# =========================================================

app.config["UPLOAD_FOLDER"] = os.path.join(
    app.root_path,
    "uploads",
    "private",
    "resumes"
)

app.config["MARKETPLACE_UPLOAD_FOLDER"] = os.path.join(
    app.root_path,
    "static",
    "uploads",
    "marketplace"
)

app.config["LOST_FOUND_UPLOAD_FOLDER"] = os.path.join(
    app.root_path,
    "static",
    "uploads",
    "lost_found"
)

app.config["SOCIETY_UPLOAD_FOLDER"] = os.path.join(
    app.root_path,
    "static",
    "uploads",
    "societies"
)
app.config["EVENT_PAYMENT_UPLOAD_FOLDER"] = os.path.join(
    app.root_path,
    "static",
    "uploads",
    "event_payments"
)

app.config["ALLOWED_IMAGE_EXTENSIONS"] = {
    "jpg",
    "jpeg",
    "png",
    "webp"
}


def allowed_image(filename):

    if not filename or "." not in filename:
        return False

    extension = filename.rsplit(".", 1)[1].lower()

    return extension in app.config[
        "ALLOWED_IMAGE_EXTENSIONS"
    ]


db = SQLAlchemy(app)


# =========================================================
# USER MODEL
# =========================================================

class User(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    name = db.Column(
        db.String(100),
        nullable=False
    )

    email = db.Column(
        db.String(150),
        unique=True,
        nullable=False
    )

    password_hash = db.Column(
        db.String(255),
        nullable=False
    )

    roll_number = db.Column(
        db.String(50),
        nullable=True
    )

    phone = db.Column(
        db.String(30),
        nullable=True
    )

    course = db.Column(
        db.String(100),
        nullable=True
    )

    is_admin = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    email_verified = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )


# =========================================================
# PASSWORD RESET TOKEN MODEL
# =========================================================

class PasswordResetToken(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    token_hash = db.Column(
        db.String(128),
        unique=True,
        nullable=False
    )

    expires_at = db.Column(
        db.DateTime,
        nullable=False
    )

    used = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )


# =========================================================
# LOST & FOUND MODEL
# =========================================================

class LostFoundItem(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    item_type = db.Column(
        db.String(20),
        nullable=False
    )

    item_name = db.Column(
        db.String(100),
        nullable=False
    )

    description = db.Column(
        db.Text,
        nullable=False
    )

    location = db.Column(
        db.String(100),
        nullable=False
    )

    date = db.Column(
        db.String(20),
        nullable=False
    )

    contact = db.Column(
        db.String(100),
        nullable=False
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="ACTIVE"
    )

    photo = db.Column(
        db.String(255),
        nullable=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=True
    )


# =========================================================
# SOCIETY MODEL
# =========================================================

class Society(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    name = db.Column(
        db.String(100),
        nullable=False
    )

    category = db.Column(
        db.String(50),
        nullable=False
    )

    description = db.Column(
        db.Text,
        nullable=False
    )

    roles = db.Column(
        db.Text,
        nullable=False
    )

    recruitment_status = db.Column(
        db.String(20),
        nullable=False,
        default="OPEN"
    )

    deadline = db.Column(
        db.String(20),
        nullable=False
    )

    contact = db.Column(
        db.String(100),
        nullable=False
    )

    logo_filename = db.Column(
        db.String(255),
        nullable=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=True
    )


# =========================================================
# SOCIETY APPLICATION MODEL
# =========================================================

class SocietyApplication(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    society_id = db.Column(
        db.Integer,
        db.ForeignKey("society.id"),
        nullable=False
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=True
    )

    name = db.Column(
        db.String(100),
        nullable=False
    )

    email = db.Column(
        db.String(120),
        nullable=False
    )

    role = db.Column(
        db.String(500),
        nullable=False
    )

    # -----------------------------------------------------
    # RESUME FILE NAME
    # -----------------------------------------------------

    resume_filename = db.Column(
        db.String(255),
        nullable=True
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="PENDING"
    )
# =========================================================
# SOCIETY RECRUITMENT TEAM MEMBER MODEL
# =========================================================

class SocietyMember(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    society_id = db.Column(
        db.Integer,
        db.ForeignKey("society.id"),
        nullable=False
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    role = db.Column(
        db.String(30),
        nullable=False,
        default="RECRUITER"
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )


# =========================================================
# MARKETPLACE MODEL
# =========================================================

class MarketplaceItem(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    item_name = db.Column(
        db.String(100),
        nullable=False
    )

    category = db.Column(
        db.String(50),
        nullable=False
    )

    price = db.Column(
        db.Float,
        nullable=False
    )

    description = db.Column(
        db.Text,
        nullable=False
    )

    condition = db.Column(
        db.String(30),
        nullable=False
    )

    location = db.Column(
        db.String(100),
        nullable=False
    )

    contact = db.Column(
        db.String(100),
        nullable=False
    )

    date = db.Column(
        db.String(20),
        nullable=False
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="AVAILABLE"
    )

    photo = db.Column(
        db.String(255),
        nullable=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=True
    )


# =========================================================
# EVENT MODEL
# =========================================================

class Event(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    name = db.Column(
        db.String(150),
        nullable=False
    )

    description = db.Column(
        db.Text,
        nullable=False
    )

    category = db.Column(
        db.String(50),
        nullable=False
    )

    organizer_type = db.Column(
        db.String(50),
        nullable=False
    )

    society_id = db.Column(
        db.Integer,
        db.ForeignKey("society.id"),
        nullable=True
    )

    organizer_name = db.Column(
        db.String(150),
        nullable=False
    )

    fest_name = db.Column(
        db.String(150),
        nullable=True
    )

    day = db.Column(
        db.String(30),
        nullable=True
    )

    program_type = db.Column(
        db.String(100),
        nullable=True
    )

    start_date = db.Column(
        db.String(20),
        nullable=False
    )

    end_date = db.Column(
        db.String(20),
        nullable=False
    )

    start_time = db.Column(
        db.String(20),
        nullable=False
    )

    end_time = db.Column(
        db.String(20),
        nullable=False
    )

    venue = db.Column(
        db.String(150),
        nullable=False
    )

    location_details = db.Column(
        db.String(250),
        nullable=True
    )

    guest_name = db.Column(
        db.String(150),
        nullable=True
    )

    guest_designation = db.Column(
        db.String(150),
        nullable=True
    )

    registration_required = db.Column(
        db.Boolean,
        default=False
    )

    registration_link = db.Column(
        db.String(500),
        nullable=True
    )

    registration_deadline = db.Column(
        db.String(20),
        nullable=True
    )

    contact = db.Column(
        db.String(150),
        nullable=False
    )

    status = db.Column(
        db.String(30),
        nullable=False,
        default="UPCOMING"
    )

    duration_days = db.Column(
        db.Integer,
        nullable=False,
        default=1
    )

    unregistered_society = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    event_society_name = db.Column(
        db.String(150),
        nullable=True
    )

    leader_name = db.Column(
        db.String(150),
        nullable=True
    )

    leader_roll = db.Column(
        db.String(50),
        nullable=True
    )

    leader_email = db.Column(
        db.String(150),
        nullable=True
    )

    leader_phone = db.Column(
        db.String(30),
        nullable=True
    )

    faculty_coordinator = db.Column(
        db.String(150),
        nullable=True
    )

    # Optional hackathon information.
    prize_pool = db.Column(
        db.String(100),
        nullable=True
    )

    team_size = db.Column(
        db.String(50),
        nullable=True
    )

    hackathon_mode = db.Column(
        db.String(30),
        nullable=True
    )

    rules_link = db.Column(
        db.String(500),
        nullable=True
    )
    payment_method = db.Column(
        db.String(30),
        nullable=False,
        default="NONE"
    )

    payment_link = db.Column(
        db.String(500),
        nullable=True
    )

    payment_scanner_filename = db.Column(
        db.String(255),
        nullable=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=True
    )


# =========================================================
# EVENT PROGRAM MODEL
# =========================================================

class EventProgram(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    event_id = db.Column(
        db.Integer,
        db.ForeignKey("event.id"),
        nullable=False
    )

    day_number = db.Column(
        db.Integer,
        nullable=False
    )

    program_date = db.Column(
        db.String(20),
        nullable=False
    )

    title = db.Column(
        db.String(150),
        nullable=False
    )

    program_type = db.Column(
        db.String(100),
        nullable=False
    )

    description = db.Column(
        db.Text,
        nullable=True
    )

    start_time = db.Column(
        db.String(20),
        nullable=False
    )

    end_time = db.Column(
        db.String(20),
        nullable=False
    )

    venue = db.Column(
        db.String(150),
        nullable=False
    )

    guest_name = db.Column(
        db.String(150),
        nullable=True
    )

    guest_designation = db.Column(
        db.String(150),
        nullable=True
    )

    registration_required = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    registration_link = db.Column(
        db.String(500),
        nullable=True
    )

    registration_deadline = db.Column(
        db.String(20),
        nullable=True
    )


# =========================================================
# EVENT REGISTRATION MODEL
# =========================================================

class EventRegistration(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    event_id = db.Column(
        db.Integer,
        db.ForeignKey("event.id"),
        nullable=False
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    status = db.Column(
        db.String(30),
        nullable=False,
        default="REGISTERED"
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )


# =========================================================
# NOTIFICATION MODEL
# =========================================================

class Notification(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    sender_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=True
    )

    notification_type = db.Column(
        db.String(50),
        nullable=False
    )

    message = db.Column(
        db.Text,
        nullable=False
    )

    link = db.Column(
        db.String(500),
        nullable=True
    )

    is_read = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )


# =========================================================
# DATABASE MIGRATION HELPER
# =========================================================

def add_column_if_missing(
    table_name,
    column_name,
    column_definition
):

    inspector = inspect(db.engine)

    if table_name not in inspector.get_table_names():
        return

    existing_columns = {
        column["name"]
        for column in inspector.get_columns(table_name)
    }

    if column_name not in existing_columns:

        db.session.execute(
            text(
                f"ALTER TABLE {table_name} "
                f"ADD COLUMN {column_name} "
                f"{column_definition}"
            )
        )


# =========================================================
# LOST & FOUND MIGRATION
# =========================================================

def migrate_lost_found_columns():

    add_column_if_missing(
        "lost_found_item",
        "status",
        "VARCHAR(20) DEFAULT 'ACTIVE'"
    )

    add_column_if_missing(
        "lost_found_item",
        "photo",
        "VARCHAR(255)"
    )

    add_column_if_missing(
        "lost_found_item",
        "user_id",
        "INTEGER"
    )

    db.session.commit()


# =========================================================
# MARKETPLACE MIGRATION
# =========================================================

def migrate_marketplace_columns():

    add_column_if_missing(
        "marketplace_item",
        "photo",
        "VARCHAR(255)"
    )

    add_column_if_missing(
        "marketplace_item",
        "user_id",
        "INTEGER"
    )

    db.session.commit()


# =========================================================
# SOCIETY MIGRATION
# =========================================================

def migrate_society_columns():

    add_column_if_missing(
        "society",
        "user_id",
        "INTEGER"
    )

    add_column_if_missing(
        "society",
        "logo_filename",
        "VARCHAR(255)"
    )

    db.session.commit()


# =========================================================
# SOCIETY APPLICATION MIGRATION
# =========================================================

def migrate_society_application_columns():

    add_column_if_missing(
        "society_application",
        "user_id",
        "INTEGER"
    )

    add_column_if_missing(
        "society_application",
        "resume_filename",
        "VARCHAR(255)"
    )

    db.session.commit()


# =========================================================
# EVENT MIGRATION
# =========================================================

def migrate_event_columns():

    new_columns = {

        "duration_days":
            "INTEGER DEFAULT 1",

        "unregistered_society":
            "BOOLEAN DEFAULT 0",

        "event_society_name":
            "VARCHAR(150)",

        "leader_name":
            "VARCHAR(150)",

        "leader_roll":
            "VARCHAR(50)",

        "leader_email":
            "VARCHAR(150)",

        "leader_phone":
            "VARCHAR(30)",

        "faculty_coordinator":
            "VARCHAR(150)",

        "prize_pool":
            "VARCHAR(100)",

        "team_size":
            "VARCHAR(50)",

        "hackathon_mode":
            "VARCHAR(30)",

       "rules_link":
         "VARCHAR(500)",

        "payment_method":
            "VARCHAR(30) DEFAULT 'NONE'",

        "payment_link":
            "VARCHAR(500)",

        "payment_scanner_filename":
            "VARCHAR(255)",

        "user_id":
            "INTEGER"
    }

    for column_name, definition in new_columns.items():

        add_column_if_missing(
            "event",
            column_name,
            definition
        )

    db.session.commit()


# =========================================================
# COLLEGE EMAIL / PASSWORD RESET HELPERS
# =========================================================

def is_college_email(email):

    email = (email or "").strip().lower()
    domain = app.config["COLLEGE_EMAIL_DOMAIN"]

    if not email or not domain:
        return False

    return email.endswith("@" + domain)


def hash_reset_token(token):

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


def send_password_reset_email(user, reset_url):

    host = app.config["SMTP_HOST"]
    username = app.config["SMTP_USERNAME"]
    password = app.config["SMTP_PASSWORD"]
    from_email = app.config["SMTP_FROM_EMAIL"]

    if not host or not username or not password or not from_email:
        app.logger.error(
            "SMTP configuration is incomplete."
        )
        return False

    message = EmailMessage()

    message["Subject"] = "KampusX password reset"
    message["From"] = from_email
    message["To"] = user.email

    message.set_content(
        "Hello " + user.name + ",\n\n"
        "A password reset was requested for your KampusX account.\n\n"
        "Open this link within "
        + str(app.config["PASSWORD_RESET_MINUTES"])
        + " minutes:\n\n"
        + reset_url
        + "\n\n"
        "If you did not request this, you can safely ignore this email.\n\n"
        "KampusX"
    )

    try:

        app.logger.info(
            "Attempting to send password reset email to %s",
            user.email
        )

        with smtplib.SMTP(
            host,
            app.config["SMTP_PORT"],
            timeout=15
        ) as server:

            server.ehlo()

            if app.config["SMTP_USE_TLS"]:
                server.starttls()
                server.ehlo()

            server.login(
                username,
                password
            )

            server.send_message(
                message
            )

        app.logger.info(
            "Password reset email sent successfully to %s",
            user.email
        )

        return True

    except Exception as error:

        app.logger.exception(
            "KampusX password-reset email failed: %s",
            error
        )

        return False

# =========================================================
# CURRENT USER HELPER
# =========================================================

def get_current_user():

    user_id = session.get("user_id")

    if not user_id:
        return None

    return db.session.get(
        User,
        user_id
    )


# =========================================================
# LOGIN REQUIRED DECORATOR
# =========================================================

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


# =========================================================
# ADMIN REQUIRED DECORATOR
# =========================================================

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


# =========================================================
# TEMPLATE CONTEXT
# =========================================================

@app.context_processor
def inject_global_data():

    user = get_current_user()

    unread_count = 0

    if user:

        unread_count = Notification.query.filter_by(
            user_id=user.id,
            is_read=False
        ).count()

    return {
        "current_user": user,
        "unread_notifications": unread_count
    }


# =========================================================
# HOME
# =========================================================

@app.route("/")
def home():

    return render_template(
        "index.html"
    )


# =========================================================
# REGISTER
# =========================================================

@app.route(
    "/register",
    methods=["GET", "POST"]
)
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
                + app.config["COLLEGE_EMAIL_DOMAIN"]
                + " ).",
                "danger"
            )

            return render_template(
                "register.html"
            )

        expected_email = (
            roll_number
            + "@"
            + app.config["COLLEGE_EMAIL_DOMAIN"]
        ).lower()

        if email != expected_email:

            flash(
                "Your college email must match your roll number. "
                "For example: "
                + roll_number
                + "@"
                + app.config["COLLEGE_EMAIL_DOMAIN"],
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

# =========================================================
# LOGIN
# =========================================================

@app.route(
    "/login",
    methods=["GET", "POST"]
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


# =========================================================
# FORGOT PASSWORD
# =========================================================

@app.route(
    "/forgot-password",
    methods=["GET", "POST"]
)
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
                        minutes=app.config["PASSWORD_RESET_MINUTES"]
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
                app.logger.warning(
                    "Password reset email is not configured or could not be sent."
                )

        flash(generic_message, "info")

        return redirect(
            url_for("login")
        )

    return render_template(
        "forgot_password.html"
    )


# =========================================================
# RESET PASSWORD
# =========================================================

@app.route(
    "/reset-password/<token>",
    methods=["GET", "POST"]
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


# =========================================================
# LOGOUT
# =========================================================

@app.route("/logout")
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
# PROFILE
# =========================================================

@app.route(
    "/profile",
    methods=["GET", "POST"]
)
@login_required
def profile():

    user = get_current_user()

    if request.method == "POST":

        user.name = request.form.get(
            "name",
            user.name
        ).strip()

        user.roll_number = request.form.get(
            "roll_number",
            ""
        ).strip() or None

        user.phone = request.form.get(
            "phone",
            ""
        ).strip() or None

        user.course = request.form.get(
            "course",
            ""
        ).strip() or None

        current_password = request.form.get(
            "current_password",
            ""
        )

        new_password = request.form.get(
            "new_password",
            ""
        )

        confirm_password = request.form.get(
            "confirm_password",
            ""
        )

        if current_password or new_password or confirm_password:

            if not check_password_hash(
                user.password_hash,
                current_password
            ):
                flash(
                    "Current password is incorrect.",
                    "danger"
                )
                return redirect(url_for("profile"))

            if len(new_password) < 8:
                flash(
                    "New password must be at least 8 characters.",
                    "danger"
                )
                return redirect(url_for("profile"))

            if new_password != confirm_password:
                flash(
                    "New password and confirmation do not match.",
                    "danger"
                )
                return redirect(url_for("profile"))

            user.password_hash = generate_password_hash(
                new_password
            )

        db.session.commit()

        flash(
            "Profile updated successfully.",
            "success"
        )

        return redirect(
            url_for("profile")
        )

    return render_template(
        "profile.html",
        user=user
    )


# =========================================================
# MY ACTIVITIES
# =========================================================

@app.route("/my-posts")
@login_required
def my_posts():

    user = get_current_user()

    # -----------------------------------------------------
    # MY MARKETPLACE LISTINGS
    # -----------------------------------------------------

    marketplace_items = MarketplaceItem.query.filter_by(
        user_id=user.id
    ).order_by(
        MarketplaceItem.id.desc()
    ).all()

    # -----------------------------------------------------
    # MY LOST & FOUND POSTS
    # -----------------------------------------------------

    lost_items = LostFoundItem.query.filter_by(
        user_id=user.id
    ).order_by(
        LostFoundItem.id.desc()
    ).all()

    # -----------------------------------------------------
    # MY SOCIETY APPLICATIONS
    # -----------------------------------------------------

    applications = SocietyApplication.query.filter_by(
        user_id=user.id
    ).order_by(
        SocietyApplication.id.desc()
    ).all()

    # Map each application to its society.
    application_societies = {}

    for application in applications:

        society = Society.query.get(
            application.society_id
        )

        if society:
            application_societies[
                application.id
            ] = society

    # -----------------------------------------------------
    # MY EVENT REGISTRATIONS
    # -----------------------------------------------------

    registrations = EventRegistration.query.filter_by(
        user_id=user.id
    ).order_by(
        EventRegistration.id.desc()
    ).all()

    # Map each registration to its event.
    registration_events = {}

    for registration in registrations:

        event = Event.query.get(
            registration.event_id
        )

        if event:
            registration_events[
                registration.id
            ] = event

    # -----------------------------------------------------
    # SOCIETIES CREATED / OWNED BY ME
    # -----------------------------------------------------

    owned_societies = Society.query.filter_by(
        user_id=user.id
    ).order_by(
        Society.id.desc()
    ).all()

    # -----------------------------------------------------
    # EVENTS CREATED / OWNED BY ME
    # -----------------------------------------------------

    owned_events = Event.query.filter_by(
        user_id=user.id
    ).order_by(
        Event.id.desc()
    ).all()

    # -----------------------------------------------------
    # UNREAD NOTIFICATIONS
    # -----------------------------------------------------

    unread_count = Notification.query.filter_by(
        user_id=user.id,
        is_read=False
    ).count()

    return render_template(
        "my_posts.html",

        marketplace_items=marketplace_items,

        lost_items=lost_items,

        applications=applications,

        application_societies=application_societies,

        registrations=registrations,

        registration_events=registration_events,

        owned_societies=owned_societies,

        owned_events=owned_events,

        unread_count=unread_count
    )

# =========================================================
# NOTIFICATIONS
# =========================================================

@app.route("/notifications")
@login_required
def notifications():

    current_user = get_current_user()

    personal_notifications = Notification.query.filter_by(
        user_id=current_user.id
    ).order_by(
        Notification.created_at.desc()
    ).all()

    upcoming_events = Event.query.filter_by(
        status="UPCOMING"
    ).order_by(
        Event.start_date.asc(),
        Event.start_time.asc()
    ).all()

    open_recruitments = Society.query.filter_by(
        recruitment_status="OPEN"
    ).order_by(
        Society.deadline.asc()
    ).all()

    return render_template(
        "notifications.html",
        notifications=personal_notifications,
        personal_notifications=personal_notifications,
        upcoming_events=upcoming_events,
        open_recruitments=open_recruitments
    )


@app.route(
    "/notifications/<int:notification_id>/read",
    methods=["POST"]
)
@login_required
def mark_notification_read(notification_id):

    notification = Notification.query.filter_by(
        id=notification_id,
        user_id=get_current_user().id
    ).first_or_404()

    notification.is_read = True
    db.session.commit()

    return redirect(
        url_for("notifications")
    )


@app.route(
    "/notifications/read-all",
    methods=["POST"]
)
@login_required
def mark_all_notifications_read():

    Notification.query.filter_by(
        user_id=get_current_user().id,
        is_read=False
    ).update(
        {"is_read": True}
    )

    db.session.commit()

    return redirect(
        url_for("notifications")
    )


# =========================================================
# LOST & FOUND
# =========================================================

@app.route(
    "/lost-found",
    methods=["GET", "POST"]
)
def lost_found():

    if request.method == "POST":

        current_user = get_current_user()

        if not current_user:
            return redirect(
                url_for("login")
            )

        item = LostFoundItem(
            item_type=request.form["item_type"],
            item_name=request.form["item_name"],
            description=request.form["description"],
            location=request.form["location"],
            date=request.form["date"],
            contact=request.form["contact"],
            status="ACTIVE",
            user_id=current_user.id
        )

        db.session.add(item)
        db.session.commit()

        photo = request.files.get(
            "photo"
        )

        if photo and photo.filename:

            extension = os.path.splitext(
                photo.filename
            )[1].lower().replace(
                ".",
                ""
            )

            if extension not in app.config[
                "ALLOWED_IMAGE_EXTENSIONS"
            ]:

                db.session.delete(item)
                db.session.commit()

                return (
                    "Only JPG, JPEG, PNG and WEBP images are allowed.",
                    400
                )

            os.makedirs(
                app.config[
                    "LOST_FOUND_UPLOAD_FOLDER"
                ],
                exist_ok=True
            )

            safe_name = secure_filename(
                photo.filename
            )

            filename = (
                f"lost_found_{item.id}_"
                f"{safe_name}"
            )

            photo.save(
                os.path.join(
                    app.config[
                        "LOST_FOUND_UPLOAD_FOLDER"
                    ],
                    filename
                )
            )

            item.photo = filename

            db.session.commit()

        return redirect(
            url_for("lost_found")
        )

    search = request.args.get(
        "search",
        ""
    ).strip()

    item_type = request.args.get(
        "type",
        "ALL"
    )

    query = LostFoundItem.query

    if search:

        query = query.filter(
            db.or_(
                LostFoundItem.item_name.ilike(
                    f"%{search}%"
                ),
                LostFoundItem.location.ilike(
                    f"%{search}%"
                ),
                LostFoundItem.description.ilike(
                    f"%{search}%"
                )
            )
        )

    if item_type != "ALL":

        query = query.filter(
            LostFoundItem.item_type == item_type
        )

    items = query.order_by(
        LostFoundItem.id.desc()
    ).all()

    return render_template(
        "lost_found.html",
        items=items,
        search=search,
        item_type=item_type
    )


# =========================================================
# LOST & FOUND DETAILS
# =========================================================

@app.route(
    "/lost-found/<int:item_id>"
)
def lost_found_details(item_id):

    item = LostFoundItem.query.get_or_404(
        item_id
    )

    owner = None

    if item.user_id:

        owner = db.session.get(
            User,
            item.user_id
        )

    return render_template(
        "lost_found_details.html",
        item=item,
        owner=owner
    )


# =========================================================
# EDIT LOST & FOUND
# =========================================================

@app.route(
    "/edit-item/<int:item_id>",
    methods=["GET", "POST"]
)
@login_required
def edit_item(item_id):

    item = LostFoundItem.query.get_or_404(
        item_id
    )

    current_user = get_current_user()

    # -----------------------------------------------------
    # OWNERSHIP CHECK
    # -----------------------------------------------------
    # Admin can manage any post.
    # Normal students can manage only their own posts.
    # Old/unlinked posts with no user_id cannot be edited
    # by normal students.
    # -----------------------------------------------------

    if not current_user.is_admin:

        if (
            item.user_id is None
            or item.user_id != current_user.id
        ):

            flash(
                "You can only edit your own post.",
                "danger"
            )

            return redirect(
                url_for("lost_found")
            )

    # -----------------------------------------------------
    # UPDATE POST
    # -----------------------------------------------------

    if request.method == "POST":

        item.item_name = request.form[
            "item_name"
        ]

        item.item_type = request.form[
            "item_type"
        ]

        item.description = request.form[
            "description"
        ]

        item.location = request.form[
            "location"
        ]

        item.date = request.form[
            "date"
        ]

        item.contact = request.form[
            "contact"
        ]

        # -------------------------------------------------
        # OPTIONAL PHOTO REPLACEMENT
        # -------------------------------------------------

        photo = request.files.get(
            "photo"
        )

        if photo and photo.filename:

            extension = os.path.splitext(
                photo.filename
            )[1].lower().replace(
                ".",
                ""
            )

            if extension not in app.config[
                "ALLOWED_IMAGE_EXTENSIONS"
            ]:

                return (
                    "Only JPG, JPEG, PNG and WEBP images are allowed.",
                    400
                )

            os.makedirs(
                app.config[
                    "LOST_FOUND_UPLOAD_FOLDER"
                ],
                exist_ok=True
            )

            old_photo = item.photo

            safe_name = secure_filename(
                photo.filename
            )

            filename = (
                f"lost_found_{item.id}_"
                f"{safe_name}"
            )

            photo.save(
                os.path.join(
                    app.config[
                        "LOST_FOUND_UPLOAD_FOLDER"
                    ],
                    filename
                )
            )

            item.photo = filename

            # Delete the previous photo after
            # successfully saving the new one.
            if old_photo:

                old_path = os.path.join(
                    app.config[
                        "LOST_FOUND_UPLOAD_FOLDER"
                    ],
                    old_photo
                )

                if os.path.exists(old_path):
                    os.remove(old_path)

        db.session.commit()

        flash(
            "Lost & Found post updated successfully.",
            "success"
        )

        return redirect(
            url_for("lost_found")
        )

    return render_template(
        "edit_item.html",
        item=item
    )

# =========================================================
# DELETE LOST & FOUND
# =========================================================

@app.route(
    "/delete-item/<int:item_id>",
    methods=["POST"]
)
@login_required
def delete_item(item_id):

    item = LostFoundItem.query.get_or_404(
        item_id
    )

    current_user = get_current_user()

    # -----------------------------------------------------
    # OWNERSHIP CHECK
    # -----------------------------------------------------
    # Admin can delete any post.
    # Normal students can delete only their own posts.
    # Old/unlinked posts cannot be deleted by students.
    # -----------------------------------------------------

    if not current_user.is_admin:

        if (
            item.user_id is None
            or item.user_id != current_user.id
        ):

            flash(
                "You can only delete your own post.",
                "danger"
            )

            return redirect(
                url_for("lost_found")
            )

    # -----------------------------------------------------
    # DELETE PHOTO
    # -----------------------------------------------------

    if item.photo:

        photo_path = os.path.join(
            app.config[
                "LOST_FOUND_UPLOAD_FOLDER"
            ],
            item.photo
        )

        if os.path.exists(photo_path):

            os.remove(
                photo_path
            )

    # -----------------------------------------------------
    # DELETE DATABASE RECORD
    # -----------------------------------------------------

    db.session.delete(
        item
    )

    db.session.commit()

    flash(
        "Lost & Found post deleted successfully.",
        "success"
    )

    return redirect(
        url_for("lost_found")
    )

# =========================================================
# CONTACT LOST & FOUND USER
# =========================================================

@app.route(
    "/lost-found/<int:item_id>/contact",
    methods=["POST"]
)
@login_required
def contact_lost_found(item_id):

    item = LostFoundItem.query.get_or_404(
        item_id
    )

    current_user = get_current_user()

    if not item.user_id:

        flash(
            "This older post does not have a linked account.",
            "warning"
        )

        return redirect(
            url_for(
                "lost_found_details",
                item_id=item.id
            )
        )

    if item.user_id == current_user.id:

        flash(
            "This is your own post.",
            "warning"
        )

        return redirect(
            url_for(
                "lost_found_details",
                item_id=item.id
            )
        )

    message = request.form.get(
        "message",
        ""
    ).strip()

    if not message:

        message = (
            f"{current_user.name} is interested "
            f"in your Lost & Found post: "
            f"{item.item_name}"
        )

    notification = Notification(
        user_id=item.user_id,
        sender_id=current_user.id,
        notification_type="LOST_FOUND_CONTACT",
        message=message,
        link=url_for(
            "lost_found_details",
            item_id=item.id
        )
    )

    db.session.add(notification)
    db.session.commit()

    flash(
        "Your message has been sent to the post owner.",
        "success"
    )

    return redirect(
        url_for(
            "lost_found_details",
            item_id=item.id
        )
    )


# =========================================================
# SOCIETY RECRUITMENT ACCESS HELPERS
# =========================================================

def can_manage_society_recruitment(society, user):

    if not user:
        return False

    if user.is_admin or society.user_id == user.id:
        return True

    return SocietyMember.query.filter_by(
        society_id=society.id,
        user_id=user.id
    ).first() is not None


def can_manage_society_team(society, user):

    return bool(
        user
        and (
            user.is_admin
            or society.user_id == user.id
        )
    )
def can_manage_society_events(society, user):

    return bool(
        user
        and (
            user.is_admin
            or society.user_id == user.id
        )
    )


# =========================================================
# SOCIETIES
# =========================================================

@app.route("/societies")
def societies():

    search = request.args.get(
        "search",
        ""
    ).strip()

    category = request.args.get(
        "category",
        "ALL"
    )

    status = request.args.get(
        "status",
        "ALL"
    )

    query = Society.query

    if search:

        query = query.filter(
            db.or_(
                Society.name.ilike(
                    f"%{search}%"
                ),
                Society.description.ilike(
                    f"%{search}%"
                ),
                Society.roles.ilike(
                    f"%{search}%"
                )
            )
        )

    if category != "ALL":

        query = query.filter(
            Society.category == category
        )

    if status != "ALL":

        query = query.filter(
            Society.recruitment_status == status
        )

    societies_list = query.order_by(
        Society.id.desc()
    ).all()

    return render_template(
        "societies.html",
        societies=societies_list,
        search=search,
        category=category,
        status=status
    )


# =========================================================
# SOCIETY DETAILS
# =========================================================

@app.route(
    "/society/<int:society_id>"
)
def society_details(society_id):

    society = Society.query.get_or_404(
        society_id
    )

    society_events = Event.query.filter_by(
        society_id=society.id
    ).order_by(
        Event.id.desc()
    ).all()

    current_user = get_current_user()

    can_manage_recruitment = can_manage_society_recruitment(
        society,
        current_user
    )

    return render_template(
        "society_details.html",
        society=society,
        society_events=society_events,
        can_manage_recruitment=can_manage_recruitment
    )


# =========================================================
# ADD SOCIETY
# =========================================================

@app.route(
    "/add-society",
    methods=["POST"]
)
@login_required
def add_society():

    current_user = get_current_user()

    logo = request.files.get("logo")

    logo_filename = None

    if logo and logo.filename:

        if not allowed_image(logo.filename):
            return (
                "Only JPG, JPEG, PNG and WEBP society logos are allowed.",
                400
            )

        os.makedirs(
            app.config["SOCIETY_UPLOAD_FOLDER"],
            exist_ok=True
        )

        logo_filename = (
            f"society_{secrets.token_hex(8)}_"
            f"{secure_filename(logo.filename)}"
        )

        logo.save(
            os.path.join(
                app.config["SOCIETY_UPLOAD_FOLDER"],
                logo_filename
            )
        )

    society = Society(
        name=request.form["name"],
        category=request.form["category"],
        description=request.form["description"],
        roles=request.form["roles"],
        recruitment_status=request.form[
            "recruitment_status"
        ],
        deadline=request.form["deadline"],
        contact=request.form["contact"],
        logo_filename=logo_filename,
        user_id=(
            current_user.id
            if current_user
            else None
        )
    )

    db.session.add(society)
    db.session.commit()

    return redirect(
        url_for("societies")
    )


# =========================================================
# SOCIETY LOGO
# =========================================================

@app.route("/society-logo/<path:filename>")
def society_logo(filename):

    return send_from_directory(
        app.config["SOCIETY_UPLOAD_FOLDER"],
        filename
    )


# =========================================================
# APPLY TO SOCIETY
# =========================================================

# =========================================================
# APPLY TO SOCIETY
# =========================================================

@app.route(
    "/apply-society/<int:society_id>",
    methods=["GET", "POST"]
)
@login_required
def apply_society(society_id):

    society = Society.query.get_or_404(society_id)
    current_user = get_current_user()

    if request.method == "POST":

        account_email = (
            current_user.email or ""
        ).strip().lower()

        existing_application = SocietyApplication.query.filter(
            SocietyApplication.society_id == society.id,
            db.or_(
                SocietyApplication.user_id == current_user.id,
                db.func.lower(SocietyApplication.email) == account_email
            )
        ).first()

        if existing_application:
            flash(
                "You can apply to this society only once. "
                "Your application has already been submitted.",
                "warning"
            )
            return redirect(
                url_for(
                    "society_details",
                    society_id=society.id
                )
            )

        name = request.form.get(
            "name",
            ""
        ).strip()

        selected_roles = request.form.getlist("role")

        if not selected_roles:
            selected_roles = request.form.getlist("roles")

        if not selected_roles:
            single_role = request.form.get(
                "role",
                ""
            ).strip()
            if single_role:
                selected_roles = [single_role]

        role_text = ", ".join(
            role.strip()
            for role in selected_roles
            if role.strip()
        )

        if not name:
            return ("Full name is required.", 400)

        if not role_text:
            return (
                "Please select at least one recruitment domain.",
                400
            )

        resume = request.files.get("resume")

        if not resume or not resume.filename:
            return ("Resume is required.", 400)

        extension = os.path.splitext(
            resume.filename
        )[1].lower()

        if extension != ".pdf":
            return ("Only PDF resumes are allowed.", 400)

        application = SocietyApplication(
            society_id=society.id,
            user_id=current_user.id,
            name=name,
            email=account_email,
            role=role_text,
            resume_filename=None,
            status="PENDING"
        )

        db.session.add(application)
        db.session.commit()

        os.makedirs(
            app.config["UPLOAD_FOLDER"],
            exist_ok=True
        )

        safe_name = secure_filename(
            resume.filename
        )

        filename = (
            f"resume_{secrets.token_hex(16)}_"
            f"{safe_name}"
        )

        resume.save(
            os.path.join(
                app.config["UPLOAD_FOLDER"],
                filename
            )
        )

        application.resume_filename = filename
        db.session.commit()

        return render_template(
            "application_success.html",
            society=society,
            name=name,
            email=account_email,
            role=role_text
        )

    roles = [
        role.strip()
        for role in society.roles.split(",")
        if role.strip()
    ]

    return render_template(
        "apply_society.html",
        society=society,
        roles=roles
    )

# =========================================================
# SOCIETY APPLICATIONS
# =========================================================

@app.route(
    "/society/<int:society_id>/applications"
)
@login_required
def society_applications(society_id):

    society = Society.query.get_or_404(
        society_id
    )

    current_user = get_current_user()

    if not can_manage_society_recruitment(
        society,
        current_user
    ):
        return "You are not authorized to view these applications.", 403

    applications = SocietyApplication.query.filter_by(
        society_id=society.id
    ).order_by(
        SocietyApplication.id.desc()
    ).all()

    return render_template(
        "society_applications.html",
        society=society,
        applications=applications
    )


# =========================================================
# APPLICATION STATUS
# =========================================================

@app.route(
    "/application/<int:application_id>/accept",
    methods=["POST"]
)
@login_required
def accept_application(application_id):

    application = SocietyApplication.query.get_or_404(
        application_id
    )

    society = Society.query.get_or_404(
        application.society_id
    )

    current_user = get_current_user()

    if not can_manage_society_recruitment(
        society,
        current_user
    ):
        return "You are not authorized to manage this application.", 403

    application.status = "ACCEPTED"

    db.session.commit()

    # No applicant notification.
    # The society can communicate with applicants
    # through its official channel.

    return redirect(
        url_for(
            "society_applications",
            society_id=application.society_id
        )
    )


@app.route(
    "/application/<int:application_id>/reject",
    methods=["POST"]
)
@login_required
def reject_application(application_id):

    application = SocietyApplication.query.get_or_404(
        application_id
    )

    society = Society.query.get_or_404(
        application.society_id
    )

    current_user = get_current_user()

    if not can_manage_society_recruitment(
        society,
        current_user
    ):
        return "You are not authorized to manage this application.", 403

    application.status = "REJECTED"

    db.session.commit()

    # No applicant notification.
    # The society can communicate with applicants
    # through its official channel.

    return redirect(
        url_for(
            "society_applications",
            society_id=application.society_id
        )
    )


# =========================================================
# PRIVATE SOCIETY RECRUITMENT DASHBOARD
# =========================================================

@app.route(
    "/society/<int:society_id>/recruitment"
)
@login_required
def society_recruitment_dashboard(society_id):

    society = Society.query.get_or_404(
        society_id
    )

    current_user = get_current_user()

    if not can_manage_society_recruitment(
        society,
        current_user
    ):
        return "You are not authorized to view this recruitment dashboard.", 403

    applications = SocietyApplication.query.filter_by(
        society_id=society.id
    ).order_by(
        SocietyApplication.id.desc()
    ).all()

    total = len(applications)
    pending = sum(1 for item in applications if item.status == "PENDING")
    accepted = sum(1 for item in applications if item.status == "ACCEPTED")
    rejected = sum(1 for item in applications if item.status == "REJECTED")

    domain_counts = {}

    for application in applications:
        domains = [
            role.strip()
            for role in application.role.split(",")
            if role.strip()
        ]

        for domain in domains:
            domain_counts[domain] = domain_counts.get(domain, 0) + 1

    applicant_rows = []

    for application in applications:
        applicant = None

        if application.user_id:
            applicant = db.session.get(
                User,
                application.user_id
            )

        applicant_rows.append({
            "application": application,
            "user": applicant
        })

    team_members = SocietyMember.query.filter_by(
        society_id=society.id
    ).order_by(
        SocietyMember.id.asc()
    ).all()

    team_users = []

    for member in team_members:
        member_user = db.session.get(
            User,
            member.user_id
        )

        if member_user:
            team_users.append({
                "member": member,
                "user": member_user
            })

    return render_template(
        "society_recruitment_dashboard.html",
        society=society,
        applications=applications,
        applicant_rows=applicant_rows,
        total=total,
        pending=pending,
        accepted=accepted,
        rejected=rejected,
        domain_counts=domain_counts,
        team_users=team_users,
        can_manage_team=can_manage_society_team(
            society,
            current_user
        )
    )


# =========================================================
# ADD RECRUITMENT TEAM MEMBER
# =========================================================

@app.route(
    "/society/<int:society_id>/team/add",
    methods=["POST"]
)
@login_required
def add_society_team_member(society_id):

    society = Society.query.get_or_404(
        society_id
    )

    current_user = get_current_user()

    if not can_manage_society_team(
        society,
        current_user
    ):
        return "Only the society owner or admin can manage the recruitment team.", 403

    email = request.form.get(
        "email",
        ""
    ).strip().lower()

    if not email:
        flash("Enter the registered email of the recruiter.", "warning")
        return redirect(
            url_for(
                "society_recruitment_dashboard",
                society_id=society.id
            )
        )

    member_user = User.query.filter(
        db.func.lower(User.email) == email
    ).first()

    if not member_user:
        flash("No KampusX account was found with that email.", "danger")
        return redirect(
            url_for(
                "society_recruitment_dashboard",
                society_id=society.id
            )
        )

    if member_user.id == society.user_id:
        flash("The society owner already has recruiter access.", "warning")
        return redirect(
            url_for(
                "society_recruitment_dashboard",
                society_id=society.id
            )
        )

    existing = SocietyMember.query.filter_by(
        society_id=society.id,
        user_id=member_user.id
    ).first()

    if existing:
        flash("This user is already on the recruitment team.", "warning")
        return redirect(
            url_for(
                "society_recruitment_dashboard",
                society_id=society.id
            )
        )

    member = SocietyMember(
        society_id=society.id,
        user_id=member_user.id,
        role="RECRUITER"
    )

    db.session.add(member)
    db.session.commit()

    flash(
        f"{member_user.name} was added to the recruitment team.",
        "success"
    )

    return redirect(
        url_for(
            "society_recruitment_dashboard",
            society_id=society.id
        )
    )


# =========================================================
# REMOVE RECRUITMENT TEAM MEMBER
# =========================================================

@app.route(
    "/society/<int:society_id>/team/<int:member_id>/remove",
    methods=["POST"]
)
@login_required
def remove_society_team_member(society_id, member_id):

    society = Society.query.get_or_404(
        society_id
    )

    current_user = get_current_user()

    if not can_manage_society_team(
        society,
        current_user
    ):
        return "Only the society owner or admin can manage the recruitment team.", 403

    member = SocietyMember.query.filter_by(
        id=member_id,
        society_id=society.id
    ).first_or_404()

    db.session.delete(member)
    db.session.commit()

    flash("Recruitment team member removed.", "success")

    return redirect(
        url_for(
            "society_recruitment_dashboard",
            society_id=society.id
        )
    )


# =========================================================
# RESUME DOWNLOAD / VIEW
# =========================================================

@app.route(
    "/resume/<path:filename>"
)
@login_required
def download_resume(filename):

    application = SocietyApplication.query.filter_by(
        resume_filename=filename
    ).first_or_404()

    society = Society.query.get_or_404(
        application.society_id
    )

    current_user = get_current_user()

    if not can_manage_society_recruitment(
        society,
        current_user
    ):
        return "You are not authorized to view this resume.", 403

    resume_path = os.path.join(
        app.config["UPLOAD_FOLDER"],
        filename
    )

    if not os.path.isfile(resume_path):
        return "Resume file not found.", 404

    return send_from_directory(
        app.config["UPLOAD_FOLDER"],
        filename,
        as_attachment=False
    )


# =========================================================
# MARKETPLACE OWNERSHIP HELPER
# =========================================================

def can_manage_marketplace_item(item, user):

    if not user:
        return False

    if user.is_admin:
        return True

    return item.user_id is not None and item.user_id == user.id


# =========================================================
# BUY & SELL
# =========================================================

@app.route(
    "/buy-sell",
    methods=["GET", "POST"]
)
@login_required
def buy_sell():

    if request.method == "POST":

        current_user = get_current_user()

        try:

            price = float(
                request.form["price"]
            )

        except ValueError:

            return (
                "Invalid price.",
                400
            )

        item = MarketplaceItem(
            item_name=request.form["item_name"],
            category=request.form["category"],
            price=price,
            description=request.form["description"],
            condition=request.form["condition"],
            location=request.form["location"],
            contact=request.form["contact"],
            date=request.form["date"],
            status="AVAILABLE",
            user_id=(
                current_user.id
                if current_user
                else None
            )
        )

        db.session.add(item)
        db.session.commit()

        photo = request.files.get(
            "photo"
        )

        if photo and photo.filename:

            extension = os.path.splitext(
                photo.filename
            )[1].lower().replace(
                ".",
                ""
            )

            if extension not in app.config[
                "ALLOWED_IMAGE_EXTENSIONS"
            ]:

                db.session.delete(item)
                db.session.commit()

                return (
                    "Only JPG, JPEG, PNG and WEBP images are allowed.",
                    400
                )

            os.makedirs(
                app.config[
                    "MARKETPLACE_UPLOAD_FOLDER"
                ],
                exist_ok=True
            )

            safe_name = secure_filename(
                photo.filename
            )

            filename = (
                f"marketplace_{item.id}_"
                f"{safe_name}"
            )

            photo.save(
                os.path.join(
                    app.config[
                        "MARKETPLACE_UPLOAD_FOLDER"
                    ],
                    filename
                )
            )

            item.photo = filename

            db.session.commit()

        return redirect(
            url_for("buy_sell")
        )

    search = request.args.get(
        "search",
        ""
    ).strip()

    category = request.args.get(
        "category",
        "ALL"
    )

    status = request.args.get(
        "status",
        "ALL"
    )

    query = MarketplaceItem.query

    if search:

        query = query.filter(
            db.or_(
                MarketplaceItem.item_name.ilike(
                    f"%{search}%"
                ),
                MarketplaceItem.description.ilike(
                    f"%{search}%"
                ),
                MarketplaceItem.location.ilike(
                    f"%{search}%"
                )
            )
        )

    if category != "ALL":

        query = query.filter(
            MarketplaceItem.category == category
        )

    if status != "ALL":

        query = query.filter(
            MarketplaceItem.status == status
        )

    items = query.order_by(
        MarketplaceItem.id.desc()
    ).all()

    return render_template(
        "buy_sell.html",
        items=items,
        search=search,
        category=category,
        status=status
    )


# =========================================================
# MARKETPLACE DETAILS
# =========================================================

@app.route(
    "/marketplace/<int:item_id>"
)
def marketplace_details(item_id):

    item = MarketplaceItem.query.get_or_404(
        item_id
    )

    owner = None

    if item.user_id:

        owner = db.session.get(
            User,
            item.user_id
        )

    return render_template(
        "marketplace_details.html",
        item=item,
        owner=owner
    )


# =========================================================
# CONTACT MARKETPLACE SELLER
# =========================================================

@app.route(
    "/marketplace/<int:item_id>/contact",
    methods=["POST"]
)
@login_required
def contact_seller(item_id):

    item = MarketplaceItem.query.get_or_404(
        item_id
    )

    current_user = get_current_user()

    if not item.user_id:

        flash(
            "This older listing does not have a linked account.",
            "warning"
        )

        return redirect(
            url_for(
                "marketplace_details",
                item_id=item.id
            )
        )

    if item.user_id == current_user.id:

        flash(
            "This is your own listing.",
            "warning"
        )

        return redirect(
            url_for(
                "marketplace_details",
                item_id=item.id
            )
        )

    message = request.form.get(
        "message",
        ""
    ).strip()

    if not message:

        message = (
            f"{current_user.name} is interested "
            f"in your marketplace item: "
            f"{item.item_name}"
        )

    notification = Notification(
        user_id=item.user_id,
        sender_id=current_user.id,
        notification_type="MARKETPLACE_CONTACT",
        message=message,
        link=url_for(
            "marketplace_details",
            item_id=item.id
        )
    )

    db.session.add(
        notification
    )

    db.session.commit()

    flash(
        "Your message has been sent to the seller.",
        "success"
    )

    return redirect(
        url_for(
            "marketplace_details",
            item_id=item.id
        )
    )


# =========================================================
# EDIT MARKETPLACE
# =========================================================

@app.route(
    "/edit-marketplace/<int:item_id>",
    methods=["GET", "POST"]
)
@login_required
def edit_marketplace(item_id):

    item = MarketplaceItem.query.get_or_404(
        item_id
    )

    current_user = get_current_user()

    if not can_manage_marketplace_item(
        item,
        current_user
    ):

        flash(
            "You can only edit your own listing.",
            "danger"
        )

        return redirect(
            url_for("buy_sell")
        )

    if request.method == "POST":

        try:

            item.price = float(
                request.form["price"]
            )

        except ValueError:

            return (
                "Invalid price.",
                400
            )

        item.item_name = request.form[
            "item_name"
        ]

        item.category = request.form[
            "category"
        ]

        item.description = request.form[
            "description"
        ]

        item.condition = request.form[
            "condition"
        ]

        item.location = request.form[
            "location"
        ]

        item.contact = request.form[
            "contact"
        ]

        item.date = request.form[
            "date"
        ]

        photo = request.files.get(
            "photo"
        )

        if photo and photo.filename:

            extension = os.path.splitext(
                photo.filename
            )[1].lower().replace(
                ".",
                ""
            )

            if extension not in app.config[
                "ALLOWED_IMAGE_EXTENSIONS"
            ]:

                return (
                    "Only JPG, JPEG, PNG and WEBP images are allowed.",
                    400
                )

            os.makedirs(
                app.config[
                    "MARKETPLACE_UPLOAD_FOLDER"
                ],
                exist_ok=True
            )

            old_photo = item.photo

            safe_name = secure_filename(
                photo.filename
            )

            filename = (
                f"marketplace_{item.id}_"
                f"{safe_name}"
            )

            photo.save(
                os.path.join(
                    app.config[
                        "MARKETPLACE_UPLOAD_FOLDER"
                    ],
                    filename
                )
            )

            item.photo = filename

            if old_photo:

                old_path = os.path.join(
                    app.config[
                        "MARKETPLACE_UPLOAD_FOLDER"
                    ],
                    old_photo
                )

                if os.path.exists(old_path):
                    os.remove(old_path)

        db.session.commit()

        return redirect(
            url_for("buy_sell")
        )

    return render_template(
        "edit_marketplace.html",
        item=item
    )


# =========================================================
# DELETE MARKETPLACE
# =========================================================

@app.route(
    "/delete-marketplace/<int:item_id>",
    methods=["POST"]
)
@login_required
def delete_marketplace(item_id):

    item = MarketplaceItem.query.get_or_404(
        item_id
    )

    current_user = get_current_user()

    if not can_manage_marketplace_item(
        item,
        current_user
    ):

        flash(
            "You can only delete your own listing.",
            "danger"
        )

        return redirect(
            url_for("buy_sell")
        )

    if item.photo:

        photo_path = os.path.join(
            app.config[
                "MARKETPLACE_UPLOAD_FOLDER"
            ],
            item.photo
        )

        if os.path.exists(photo_path):
            os.remove(photo_path)

    db.session.delete(item)
    db.session.commit()

    return redirect(
        url_for("buy_sell")
    )


# =========================================================
# MARK SOLD
# =========================================================

@app.route(
    "/mark-sold/<int:item_id>",
    methods=["POST"]
)
@login_required
def mark_sold(item_id):

    item = MarketplaceItem.query.get_or_404(
        item_id
    )

    current_user = get_current_user()

    if not can_manage_marketplace_item(
        item,
        current_user
    ):

        flash(
            "You can only update your own listing.",
            "danger"
        )

        return redirect(
            url_for("buy_sell")
        )

    item.status = "SOLD"

    db.session.commit()

    return redirect(
        url_for("buy_sell")
    )


# =========================================================
# MARKETPLACE PHOTO
# =========================================================

@app.route(
    "/marketplace-image/<path:filename>"
)
def marketplace_image(filename):

    return send_from_directory(
        app.config[
            "MARKETPLACE_UPLOAD_FOLDER"
        ],
        filename
    )


# =========================================================
# EVENTS
# =========================================================

@app.route(
    "/events",
    methods=["GET", "POST"]
)
def events():

    if request.method == "POST":

        current_user = get_current_user()

        if not current_user:
            return redirect(
                 url_for("login")
            )

        name = request.form[
            "name"
        ].strip()

        description = request.form[
            "description"
        ].strip()

        category = request.form[
            "category"
        ]

        organizer_type = request.form[
            "organizer_type"
        ]

        start_date = request.form[
            "start_date"
        ]

        end_date = request.form[
            "end_date"
        ]

        start_time = request.form[
            "start_time"
        ]

        end_time = request.form[
            "end_time"
        ]

        venue = request.form[
            "venue"
        ].strip()

        location_details = request.form.get(
            "location_details",
            ""
        ).strip()

        contact = request.form[
            "contact"
        ].strip()

        try:

            duration_days = int(
                request.form.get(
                    "duration_days",
                    "1"
                )
            )

        except ValueError:

            duration_days = 1

        duration_days = max(
            1,
            min(duration_days, 30)
        )

        unregistered_society = (
            organizer_type == "NEW"
        )

        society_id = None

        if not unregistered_society:

            society_value = request.form.get(
                "society_id",
                ""
        ).strip()

        if society_value:

            society_id = int(
                society_value
            )

            society = Society.query.get_or_404(
                society_id
            )

            if not can_manage_society_events(
                society,
                current_user
            ):
                flash(
                    "You are not authorized to create an event for this society.",
                    "danger"
                )

                return redirect(
                    url_for("events")
                )
            
        if unregistered_society:

            event_society_name = request.form.get(
                "new_society_name",
                ""
            ).strip()

            leader_name = request.form.get(
                "leader_name",
                ""
            ).strip()

            leader_roll = request.form.get(
                "leader_roll",
                ""
            ).strip()

            leader_email = request.form.get(
                "leader_email",
                ""
            ).strip()

            leader_phone = request.form.get(
                "leader_phone",
                ""
            ).strip()

            faculty_coordinator = request.form.get(
                "faculty_coordinator",
                ""
            ).strip()

            organizer_name = event_society_name

        else:

            event_society_name = None
            leader_name = None
            leader_roll = None
            leader_email = None
            leader_phone = None
            faculty_coordinator = None

            if society_id:

                society = Society.query.get_or_404(
                    society_id
                )

                organizer_name = society.name

            else:

                organizer_name = request.form.get(
                    "organizer_name",
                    ""
                ).strip()

        fest_name = request.form.get(
            "fest_name",
            ""
        ).strip()

        day = request.form.get(
            "day",
            ""
        ).strip()

        program_type = request.form.get(
            "program_type",
            ""
        ).strip()

        guest_name = request.form.get(
            "guest_name",
            ""
        ).strip()

        guest_designation = request.form.get(
            "guest_designation",
            ""
        ).strip()

        registration_required = (
            request.form.get(
                "registration_required",
                "NO"
            ).upper()
            in {"YES", "TRUE", "1", "ON"}
        )

        registration_link = request.form.get(
            "registration_link",
            ""
        ).strip() or None

        payment_method = request.form.get(
            "payment_method",
            "NONE"
        ).strip().upper()

        if payment_method not in {
            "NONE",
            "GOOGLE_FORM",
            "PAYMENT_SCANNER"
        }:
            payment_method = "NONE"

        payment_link = request.form.get(
            "payment_link",
            ""
        ).strip() or None

        scanner_registration_link = request.form.get(
            "scanner_registration_link",
            ""
        ).strip() or None

        payment_scanner_filename = None

        payment_scanner = request.files.get(
            "payment_scanner"
        )

        if payment_method == "PAYMENT_SCANNER":

            if not payment_scanner or not payment_scanner.filename:
                flash(
                    "Please upload the payment scanner / QR image.",
                    "danger"
                )

                return redirect(
                    url_for("events")
                )

            if not allowed_image(
                payment_scanner.filename
            ):
                flash(
                    "Only JPG, JPEG, PNG and WEBP scanner images are allowed.",
                    "danger"
                )

                return redirect(
                    url_for("events")
                )

            os.makedirs(
                app.config["EVENT_PAYMENT_UPLOAD_FOLDER"],
                exist_ok=True
            )

            payment_scanner_filename = (
                f"payment_{secrets.token_hex(8)}_"
                f"{secure_filename(payment_scanner.filename)}"
            )

            payment_scanner.save(
                os.path.join(
                    app.config["EVENT_PAYMENT_UPLOAD_FOLDER"],
                    payment_scanner_filename
                )
            )

            # For a scanner-based event, payment_link is only the
            # optional registration Google Form shown after payment.
            payment_link = scanner_registration_link

        elif payment_method == "GOOGLE_FORM":

            if not payment_link:
                flash(
                    "Please provide the Google Form link.",
                    "danger"
                )

                return redirect(
                    url_for("events")
                )

        registration_deadline = request.form.get(
            "registration_deadline",
            ""
        ).strip() or None

        prize_pool = request.form.get(
            "prize_pool",
            ""
        ).strip() or None

        team_size = request.form.get(
            "team_size",
            ""
        ).strip() or None

        hackathon_mode = request.form.get(
            "hackathon_mode",
            ""
        ).strip() or None

        rules_link = request.form.get(
            "rules_link",
            ""
        ).strip() or None

        event = Event(

            name=name,

            description=description,

            category=category,

            organizer_type=organizer_type,

            society_id=society_id,

            organizer_name=organizer_name,

            fest_name=fest_name or None,

            day=day or None,

            program_type=program_type or None,

            start_date=start_date,

            end_date=end_date,

            start_time=start_time,

            end_time=end_time,

            venue=venue,

            location_details=(
                location_details or None
            ),

            guest_name=(
                guest_name or None
            ),

            guest_designation=(
                guest_designation or None
            ),

            registration_required=registration_required,

            registration_link=registration_link,

            registration_deadline=registration_deadline,

            contact=contact,

            status="UPCOMING",

            duration_days=duration_days,

            unregistered_society=(
                unregistered_society
            ),

            event_society_name=(
                event_society_name
            ),

            leader_name=leader_name,

            leader_roll=leader_roll,

            leader_email=leader_email,

            leader_phone=leader_phone,

            faculty_coordinator=(
                faculty_coordinator
            ),

            prize_pool=prize_pool,

            team_size=team_size,

            hackathon_mode=hackathon_mode,

            rules_link=rules_link,

            payment_method=payment_method,

            payment_link=payment_link,

            payment_scanner_filename=payment_scanner_filename,

            user_id=(
                current_user.id
                if current_user
                else None
            )
        )

        db.session.add(
            event
        )

        db.session.flush()

        day_numbers = request.form.getlist(
            "program_day_number[]"
        )

        program_dates = request.form.getlist(
            "program_date[]"
        )

        titles = request.form.getlist(
            "program_title[]"
        )

        program_types = request.form.getlist(
            "program_type_day[]"
        )

        descriptions = request.form.getlist(
            "program_description[]"
        )

        program_start_times = request.form.getlist(
            "program_start_time[]"
        )

        program_end_times = request.form.getlist(
            "program_end_time[]"
        )

        program_venues = request.form.getlist(
            "program_venue[]"
        )

        program_guest_names = request.form.getlist(
            "program_guest_name[]"
        )

        program_guest_designations = request.form.getlist(
            "program_guest_designation[]"
        )

        registration_required_values = (
            request.form.getlist(
                "program_registration_required[]"
            )
        )

        registration_links = request.form.getlist(
            "program_registration_link[]"
        )

        registration_deadlines = request.form.getlist(
            "program_registration_deadline[]"
        )

        number_of_programs = len(
            titles
        )

        for i in range(
            number_of_programs
        ):

            try:

                day_number = int(
                    day_numbers[i]
                )

            except (
                ValueError,
                IndexError
            ):

                day_number = 1

            registration_required = (

                registration_required_values[i].upper()
                == "YES"

                if i < len(
                    registration_required_values
                )

                else False
            )

            program = EventProgram(

                event_id=event.id,

                day_number=day_number,

                program_date=(
                    program_dates[i]
                    if i < len(program_dates)
                    else start_date
                ),

                title=titles[i].strip(),

                program_type=(

                    program_types[i].strip()

                    if i < len(
                        program_types
                    )

                    else "OTHER"
                ),

                description=(

                    descriptions[i].strip()

                    if i < len(
                        descriptions
                    )

                    else ""
                ),

                start_time=(

                    program_start_times[i]

                    if i < len(
                        program_start_times
                    )

                    else start_time
                ),

                end_time=(

                    program_end_times[i]

                    if i < len(
                        program_end_times
                    )

                    else end_time
                ),

                venue=(

                    program_venues[i].strip()

                    if i < len(
                        program_venues
                    )

                    else venue
                ),

                guest_name=(

                    program_guest_names[i].strip()

                    if i < len(
                        program_guest_names
                    )

                    else ""
                ),

                guest_designation=(

                    program_guest_designations[i].strip()

                    if i < len(
                        program_guest_designations
                    )

                    else ""
                ),

                registration_required=(
                    registration_required
                ),

                registration_link=(

                    registration_links[i].strip()

                    if i < len(
                        registration_links
                    )

                    else ""
                ),

                registration_deadline=(

                    registration_deadlines[i]

                    if i < len(
                        registration_deadlines
                    )
                    and registration_deadlines[i]

                    else None
                )
            )

            db.session.add(
                program
            )

        db.session.commit()

        return redirect(
            url_for("events")
        )

    search = request.args.get(
        "search",
        ""
    ).strip()

    category = request.args.get(
        "category",
        "ALL"
    )

    status = request.args.get(
        "status",
        "ALL"
    )

    query = Event.query

    if search:

        query = query.filter(
            db.or_(
                Event.name.ilike(
                    f"%{search}%"
                ),
                Event.description.ilike(
                    f"%{search}%"
                ),
                Event.organizer_name.ilike(
                    f"%{search}%"
                ),
                Event.event_society_name.ilike(
                    f"%{search}%"
                )
            )
        )

    if category != "ALL":

        query = query.filter(
            Event.category == category
        )

    if status != "ALL":

        query = query.filter(
            Event.status == status
        )

    event_list = query.order_by(
        Event.id.desc()
    ).all()

    event_programs = {}

    for event in event_list:

        event_programs[
            event.id
        ] = EventProgram.query.filter_by(
            event_id=event.id
        ).order_by(
            EventProgram.day_number.asc(),
            EventProgram.program_date.asc(),
            EventProgram.start_time.asc()
        ).all()

    societies_list = Society.query.order_by(
        Society.name.asc()
    ).all()

    current_user = get_current_user()

    registered_event_ids = []
    
    if current_user:
        registered_event_ids = [
            registration.event_id
            for registration in EventRegistration.query.filter_by(
                user_id=current_user.id
            ).all()
        ]

    return render_template(
        "events.html",

        events=event_list,

        event_programs=event_programs,

        societies=societies_list,

        search=search,

        category=category,

        status=status
    )


# =========================================================
# EVENT PAYMENT SCANNER
# =========================================================

@app.route(
    "/event-payment-scanner/<path:filename>"
)
def event_payment_scanner(filename):

    return send_from_directory(
        app.config["EVENT_PAYMENT_UPLOAD_FOLDER"],
        filename
    )


# =========================================================
# EVENT DETAILS
# =========================================================

@app.route(
    "/event/<int:event_id>"
)
def event_details(event_id):

    event = Event.query.get_or_404(
        event_id
    )

    programs = EventProgram.query.filter_by(
        event_id=event.id
    ).order_by(
        EventProgram.day_number.asc(),
        EventProgram.program_date.asc(),
        EventProgram.start_time.asc()
    ).all()

    registrations = EventRegistration.query.filter_by(
        event_id=event.id
    ).count()

    current_user = get_current_user()

    already_registered = False

    if current_user:

        already_registered = (
            EventRegistration.query.filter_by(
                event_id=event.id,
                user_id=current_user.id
            ).first()
            is not None
        )

    return render_template(
        "event_details.html",
        event=event,
        programs=programs,
        registration_count=registrations,
        already_registered=already_registered
    )


# =========================================================
# EVENT REGISTRATION
# =========================================================

@app.route(
    "/event/<int:event_id>/register",
    methods=["POST"]
)
@login_required
def register_event(event_id):

    event = Event.query.get_or_404(
        event_id
    )

    current_user = get_current_user()

    existing = EventRegistration.query.filter_by(
        event_id=event.id,
        user_id=current_user.id
    ).first()

    if existing:

        flash(
            "You can register for this event only once. "
            "You are already registered.",
            "warning"
        )

        return redirect(
            url_for(
                "event_details",
                event_id=event.id
            )
        )   
            

    return redirect(
        url_for(
            "event_details",
            event_id=event.id
        )
    )

    registration = EventRegistration(
        event_id=event.id,
        user_id=current_user.id,
        status="REGISTERED"
    )

    db.session.add(
        registration
    )

    if event.user_id and event.user_id != current_user.id:

        notification = Notification(
            user_id=event.user_id,
            sender_id=current_user.id,
            notification_type="EVENT_REGISTRATION",
            message=(
                f"{current_user.name} registered "
                f"for your event: {event.name}"
            ),
            link=url_for(
                "event_details",
                event_id=event.id
            )
        )

        db.session.add(
            notification
        )

    db.session.commit()

    flash(
        "Event registration successful.",
        "success"
    )

    return redirect(
        url_for(
            "event_details",
            event_id=event.id
        )
    )


# =========================================================
# CANCEL EVENT REGISTRATION
# =========================================================

@app.route(
    "/event/<int:event_id>/cancel-registration",
    methods=["POST"]
)
@login_required
def cancel_event_registration(event_id):

    current_user = get_current_user()

    registration = EventRegistration.query.filter_by(
        event_id=event_id,
        user_id=current_user.id
    ).first()

    if registration:

        db.session.delete(
            registration
        )

        db.session.commit()

        flash(
            "Event registration cancelled.",
            "success"
        )

    return redirect(
        url_for(
            "event_details",
            event_id=event_id
        )
    )


# =========================================================
# ADMIN DASHBOARD
# =========================================================

@app.route("/admin")
@admin_required
def admin():

    users_count = User.query.count()

    marketplace_count = MarketplaceItem.query.count()

    lost_found_count = LostFoundItem.query.count()

    society_count = Society.query.count()

    event_count = Event.query.count()

    application_count = SocietyApplication.query.count()

    registration_count = EventRegistration.query.count()

    users = User.query.order_by(
        User.id.desc()
    ).all()

    marketplace_items = MarketplaceItem.query.order_by(
        MarketplaceItem.id.desc()
    ).all()

    lost_items = LostFoundItem.query.order_by(
        LostFoundItem.id.desc()
    ).all()

    societies = Society.query.order_by(
        Society.id.desc()
    ).all()

    events_list = Event.query.order_by(
        Event.id.desc()
    ).all()

    applications = SocietyApplication.query.order_by(
        SocietyApplication.id.desc()
    ).all()

    registrations = EventRegistration.query.order_by(
        EventRegistration.id.desc()
    ).all()

    return render_template(
        "admin.html",
        users=users,
        marketplace_items=marketplace_items,
        lost_items=lost_items,
        societies=societies,
        events=events_list,
        applications=applications,
        registrations=registrations,
        users_count=users_count,
        marketplace_count=marketplace_count,
        lost_found_count=lost_found_count,
        society_count=society_count,
        event_count=event_count,
        application_count=application_count,
        registration_count=registration_count
    )


# =========================================================
# ADMIN DELETE USER
# =========================================================

@app.route(
    "/admin/user/<int:user_id>/delete",
    methods=["POST"]
)
@admin_required
def admin_delete_user(user_id):

    user = User.query.get_or_404(
        user_id
    )

    current_user = get_current_user()

    if user.id == current_user.id:

        flash(
            "You cannot delete your own admin account.",
            "danger"
        )

        return redirect(
            url_for("admin")
        )

    db.session.delete(
        user
    )

    db.session.commit()

    flash(
        "User deleted.",
        "success"
    )

    return redirect(
        url_for("admin")
    )


# =========================================================
# ADMIN DELETE MARKETPLACE ITEM
# =========================================================

@app.route(
    "/admin/marketplace/<int:item_id>/delete",
    methods=["POST"]
)
@admin_required
def admin_delete_marketplace(item_id):

    item = MarketplaceItem.query.get_or_404(
        item_id
    )

    if item.photo:

        path = os.path.join(
            app.config[
                "MARKETPLACE_UPLOAD_FOLDER"
            ],
            item.photo
        )

        if os.path.exists(path):
            os.remove(path)

    db.session.delete(
        item
    )

    db.session.commit()

    return redirect(
        url_for("admin")
    )


# =========================================================
# ADMIN DELETE LOST & FOUND
# =========================================================

@app.route(
    "/admin/lost-found/<int:item_id>/delete",
    methods=["POST"]
)
@admin_required
def admin_delete_lost_found(item_id):

    item = LostFoundItem.query.get_or_404(
        item_id
    )

    if item.photo:

        path = os.path.join(
            app.config[
                "LOST_FOUND_UPLOAD_FOLDER"
            ],
            item.photo
        )

        if os.path.exists(path):
            os.remove(path)

    db.session.delete(
        item
    )

    db.session.commit()

    return redirect(
        url_for("admin")
    )


# =========================================================
# ADMIN DELETE SOCIETY
# =========================================================

@app.route(
    "/admin/society/<int:society_id>/delete",
    methods=["POST"]
)
@admin_required
def admin_delete_society(society_id):

    society = Society.query.get_or_404(
        society_id
    )

    if society.logo_filename:

        logo_path = os.path.join(
            app.config["SOCIETY_UPLOAD_FOLDER"],
            society.logo_filename
        )

        if os.path.exists(logo_path):
            os.remove(logo_path)

    SocietyApplication.query.filter_by(
        society_id=society.id
    ).delete(
        synchronize_session=False
    )

    Event.query.filter_by(
        society_id=society.id
    ).update(
        {"society_id": None},
        synchronize_session=False
    )

    db.session.delete(
        society
    )

    db.session.commit()

    flash(
        "Society deleted.",
        "success"
    )

    return redirect(
        url_for("admin")
    )


# =========================================================
# ADMIN DELETE EVENT
# =========================================================

@app.route(
    "/admin/event/<int:event_id>/delete",
    methods=["POST"]
)
@admin_required
def admin_delete_event(event_id):

    event = Event.query.get_or_404(
        event_id
    )

    EventProgram.query.filter_by(
        event_id=event.id
    ).delete(
        synchronize_session=False
    )

    EventRegistration.query.filter_by(
        event_id=event.id
    ).delete(
        synchronize_session=False
    )

    db.session.delete(
        event
    )

    db.session.commit()

    flash(
        "Event deleted.",
        "success"
    )

    return redirect(
        url_for("admin")
    )


# =========================================================
# ADMIN DELETE APPLICATION
# =========================================================

@app.route(
    "/admin/application/<int:application_id>/delete",
    methods=["POST"]
)
@admin_required
def admin_delete_application(application_id):

    application = SocietyApplication.query.get_or_404(
        application_id
    )

    if application.resume_filename:

        resume_path = os.path.join(
            app.config["UPLOAD_FOLDER"],
            application.resume_filename
        )

        if os.path.exists(resume_path):
            os.remove(resume_path)

    db.session.delete(
        application
    )

    db.session.commit()

    flash(
        "Society application deleted.",
        "success"
    )

    return redirect(
        url_for("admin")
    )


# =========================================================
# ADMIN DELETE EVENT REGISTRATION
# =========================================================

@app.route(
    "/admin/registration/<int:registration_id>/delete",
    methods=["POST"]
)
@admin_required
def admin_delete_registration(registration_id):

    registration = EventRegistration.query.get_or_404(
        registration_id
    )

    db.session.delete(
        registration
    )

    db.session.commit()

    flash(
        "Event registration removed.",
        "success"
    )

    return redirect(
        url_for("admin")
    )


# =========================================================
# DATABASE INITIALIZATION
# =========================================================

with app.app_context():

    os.makedirs(
        app.config[
            "UPLOAD_FOLDER"
        ],
        exist_ok=True
    )

    os.makedirs(
        app.config[
            "LOST_FOUND_UPLOAD_FOLDER"
        ],
        exist_ok=True
    )

    os.makedirs(
        app.config[
            "MARKETPLACE_UPLOAD_FOLDER"
        ],
        exist_ok=True
    )

    os.makedirs(
        app.config[
            "SOCIETY_UPLOAD_FOLDER"
        ],
        exist_ok=True
    )

    os.makedirs(
        app.config[
            "EVENT_PAYMENT_UPLOAD_FOLDER"
        ],
        exist_ok=True
    )

    db.create_all()

    migrate_lost_found_columns()

    migrate_marketplace_columns()

    migrate_society_columns()

    migrate_society_application_columns()

    add_column_if_missing(
        "user",
        "email_verified",
        "BOOLEAN DEFAULT 0"
    )

    db.session.commit()

    migrate_event_columns()


# =========================================================
# AUTOMATIC DATABASE CLEANUP
# =========================================================

def cleanup_expired_events():

    today = datetime.now(timezone.utc).date()

    events = Event.query.all()

    deleted_count = 0

    for event in events:

        try:
            end_date = datetime.strptime(
                event.end_date,
                "%Y-%m-%d"
            ).date()

        except (TypeError, ValueError):
            # Ignore old/invalid date values instead of
            # accidentally deleting an event.
            continue

        # Keep the event for 7 days after its end date.
        delete_after = end_date + timedelta(days=7)

        if today >= delete_after:

            # -------------------------------------------------
            # Delete event registrations first
            # -------------------------------------------------

            EventRegistration.query.filter_by(
                event_id=event.id
            ).delete(
                synchronize_session=False
            )

            # -------------------------------------------------
            # Delete day-wise event programs
            # -------------------------------------------------

            EventProgram.query.filter_by(
                event_id=event.id
            ).delete(
                synchronize_session=False
            )

            # -------------------------------------------------
            # Delete uploaded payment scanner / QR file
            # -------------------------------------------------

            if event.payment_scanner_filename:

                payment_file = os.path.join(
                    app.config["EVENT_PAYMENT_UPLOAD_FOLDER"],
                    event.payment_scanner_filename
                )

                if os.path.exists(payment_file):

                    try:
                        os.remove(payment_file)

                    except OSError:
                        pass

            # -------------------------------------------------
            # Delete the event itself
            # -------------------------------------------------

            db.session.delete(event)

            deleted_count += 1

    if deleted_count > 0:

        db.session.commit()

        print(
            f"KampusX cleanup: deleted "
            f"{deleted_count} expired event(s)."
        )

# =========================================================
# AUTOMATIC RECRUITMENT CLEANUP
# =========================================================

def cleanup_expired_recruitment():

    today = datetime.now(timezone.utc).date()

    societies = Society.query.all()

    deleted_count = 0
    changed = False

    for society in societies:

        try:
            deadline = datetime.strptime(
                society.deadline,
                "%Y-%m-%d"
            ).date()

        except (TypeError, ValueError):
            # Ignore invalid date values safely.
            continue

        # Keep recruitment applications for
        # 30 days after the recruitment deadline.
        delete_after = deadline + timedelta(days=30)

        if today >= delete_after:

            applications = SocietyApplication.query.filter_by(
                society_id=society.id
            ).all()

            for application in applications:

                # ---------------------------------------------
                # Delete uploaded resume
                # ---------------------------------------------

                if application.resume_filename:

                    resume_file = os.path.join(
                        app.config["UPLOAD_FOLDER"],
                        application.resume_filename
                    )

                    if os.path.exists(resume_file):

                        try:
                            os.remove(resume_file)

                        except OSError:
                            pass

                # ---------------------------------------------
                # Delete application
                # ---------------------------------------------

                db.session.delete(application)

                deleted_count += 1
                changed = True

            # ---------------------------------------------
            # Close expired recruitment
            # ---------------------------------------------

            if society.recruitment_status != "CLOSED":

                society.recruitment_status = "CLOSED"
                changed = True

    # Commit if either applications were deleted
    # OR recruitment status was changed.
    if changed:

        db.session.commit()

    if deleted_count > 0:

        print(
            f"KampusX cleanup: deleted "
            f"{deleted_count} expired recruitment application(s)."
        )


# =========================================================
# AUTOMATIC LOST & FOUND CLEANUP
# =========================================================

def cleanup_expired_lost_found():

    today = datetime.now(timezone.utc).date()

    items = LostFoundItem.query.all()

    deleted_count = 0

    for item in items:

        try:
            item_date = datetime.strptime(
                item.date,
                "%Y-%m-%d"
            ).date()

        except (TypeError, ValueError):
            # Ignore invalid date values safely.
            continue

        # Keep Lost & Found posts for 90 days.
        delete_after = item_date + timedelta(days=90)

        if today >= delete_after:

            # ---------------------------------------------
            # Delete uploaded photo
            # ---------------------------------------------

            if item.photo:

                photo_file = os.path.join(
                    app.config["LOST_FOUND_UPLOAD_FOLDER"],
                    item.photo
                )

                if os.path.exists(photo_file):

                    try:
                        os.remove(photo_file)

                    except OSError:
                        pass

            # ---------------------------------------------
            # Delete Lost & Found database record
            # ---------------------------------------------

            db.session.delete(item)

            deleted_count += 1

    if deleted_count > 0:

        db.session.commit()

        print(
            f"KampusX cleanup: deleted "
            f"{deleted_count} expired Lost & Found item(s)."
        )


# =========================================================
# AUTOMATIC BUY & SELL CLEANUP
# =========================================================

def cleanup_expired_marketplace():

    today = datetime.now(timezone.utc).date()

    items = MarketplaceItem.query.all()

    deleted_count = 0

    for item in items:

        try:
            item_date = datetime.strptime(
                item.date,
                "%Y-%m-%d"
            ).date()

        except (TypeError, ValueError):
            # Ignore invalid date values safely.
            continue

        # Keep Buy & Sell posts for 90 days.
        delete_after = item_date + timedelta(days=90)

        if today >= delete_after:

            # ---------------------------------------------
            # Delete uploaded marketplace photo
            # ---------------------------------------------

            if item.photo:

                photo_file = os.path.join(
                    app.config["MARKETPLACE_UPLOAD_FOLDER"],
                    item.photo
                )

                if os.path.exists(photo_file):

                    try:
                        os.remove(photo_file)

                    except OSError:
                        pass

            # ---------------------------------------------
            # Delete Buy & Sell database record
            # ---------------------------------------------

            db.session.delete(item)

            deleted_count += 1

    if deleted_count > 0:

        db.session.commit()

        print(
            f"KampusX cleanup: deleted "
            f"{deleted_count} expired Buy & Sell item(s)."
        )

# =========================================================
# RUN APPLICATION
# =========================================================

if __name__ == "__main__":

    with app.app_context():

        cleanup_expired_events()
        cleanup_expired_recruitment()
        cleanup_expired_lost_found()
        cleanup_expired_marketplace()
    app.run(
        debug=(
            os.environ.get(
                "KAMPUSX_DEBUG",
                "true"
            ).lower() == "true"
        )
    )