from dotenv import load_dotenv
import os


def _get_bool(name, default=False):
    value = os.environ.get(name)

    if value is None:
        return default

    return value.strip().lower() in {
        "1",
        "true",
        "yes",
        "on"
    }


def configure_app(app):

    load_dotenv()

    # =========================================================
    # ENVIRONMENT
    # =========================================================

    environment = os.environ.get(
        "KAMPUSX_ENV",
        "development"
    ).strip().lower()

    if environment not in {
        "development",
        "production",
        "testing"
    }:
        environment = "development"

    app.config["KAMPUSX_ENV"] = environment

    # =========================================================
    # DATABASE
    # =========================================================

    # Keep SQLite as the default for now.
    #
    # Phase 6B will allow us to move KampusX to PostgreSQL
    # without changing the application code.

    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
        "KAMPUSX_DATABASE_URL",
        "sqlite:///campus.db"
    )

    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # =========================================================
    # SECRET KEY
    # =========================================================

    secret_key = os.environ.get(
        "KAMPUSX_SECRET_KEY"
    )

    if not secret_key:
        if environment == "production":
            raise RuntimeError(
                "KAMPUSX_SECRET_KEY must be configured "
                "when KAMPUSX_ENV=production."
            )

        # Development fallback.
        #
        # IMPORTANT:
        # This fallback is only for local development.
        # Production must always provide a real secret key.
        secret_key = "development-only-change-this-secret"

    app.config["SECRET_KEY"] = secret_key

    # =========================================================
    # DEBUG
    # =========================================================

    if environment == "production":

        # Production must never accidentally run with
        # Flask's interactive debugger enabled.

        app.config["DEBUG"] = False

    else:

        app.config["DEBUG"] = _get_bool(
            "KAMPUSX_DEBUG",
            True
        )

    # =========================================================
    # REQUEST / UPLOAD LIMITS
    # =========================================================

    app.config["MAX_CONTENT_LENGTH"] = int(
        os.environ.get(
            "KAMPUSX_MAX_CONTENT_LENGTH",
            str(5 * 1024 * 1024)
        )
    )

    # =========================================================
    # ACCOUNT / SECURITY CONFIGURATION
    # =========================================================

    app.config["COLLEGE_EMAIL_DOMAIN"] = os.environ.get(
        "KAMPUSX_COLLEGE_EMAIL_DOMAIN",
        "kiit.ac.in"
    ).strip().lower().lstrip("@").rstrip(".")

    app.config["PASSWORD_RESET_MINUTES"] = int(
        os.environ.get(
            "KAMPUSX_PASSWORD_RESET_MINUTES",
            "30"
        )
    )

    # API authentication token lifetime.
    app.config["API_TOKEN_DAYS"] = int(
        os.environ.get(
            "KAMPUSX_API_TOKEN_DAYS",
            "30"
        )
    )

    # =========================================================
    # SMTP
    # =========================================================

    app.config["SMTP_HOST"] = os.environ.get(
        "KAMPUSX_SMTP_HOST",
        ""
    )

    app.config["SMTP_PORT"] = int(
        os.environ.get(
            "KAMPUSX_SMTP_PORT",
            "587"
        )
    )

    app.config["SMTP_USERNAME"] = os.environ.get(
        "KAMPUSX_SMTP_USERNAME",
        ""
    )

    app.config["SMTP_PASSWORD"] = os.environ.get(
        "KAMPUSX_SMTP_PASSWORD",
        ""
    )

    app.config["SMTP_FROM_EMAIL"] = os.environ.get(
        "KAMPUSX_SMTP_FROM_EMAIL",
        app.config["SMTP_USERNAME"]
    )

    app.config["SMTP_USE_TLS"] = _get_bool(
        "KAMPUSX_SMTP_USE_TLS",
        True
    )

    # =========================================================
    # SESSION SECURITY
    # =========================================================

    app.config["SESSION_COOKIE_HTTPONLY"] = True

    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    app.config["SESSION_COOKIE_SECURE"] = _get_bool(
        "KAMPUSX_HTTPS",
        False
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

    # =========================================================
    # ALLOWED IMAGE EXTENSIONS
    # =========================================================

    app.config["ALLOWED_IMAGE_EXTENSIONS"] = {
        "jpg",
        "jpeg",
        "png",
        "webp"
    }