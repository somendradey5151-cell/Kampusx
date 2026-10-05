from dotenv import load_dotenv
import os


def configure_app(app):
    load_dotenv()

    # =========================================================
    # APP CONFIGURATION
    # =========================================================


    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///campus.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # Secret key must be provided through the environment.
    app.config["SECRET_KEY"] = os.environ.get(
        "KAMPUSX_SECRET_KEY"
    )

    # Enable CSRF protection after SECRET_KEY is configured.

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
