from dotenv import load_dotenv
from sqlalchemy.engine import URL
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

    # ---------------------------------------------------------
    # Environment
    # ---------------------------------------------------------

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

    # ---------------------------------------------------------
    # Database
    # ---------------------------------------------------------

    db_user = os.environ.get(
        "KAMPUSX_DB_USER",
        "postgres"
    )

    db_password = os.environ.get(
        "KAMPUSX_DB_PASSWORD",
        ""
    )

    db_host = os.environ.get(
        "KAMPUSX_DB_HOST",
        "localhost"
    )

    db_port = int(
        os.environ.get(
            "KAMPUSX_DB_PORT",
            "5432"
        )
    )

    db_name = os.environ.get(
        "KAMPUSX_DB_NAME",
        "kampusx"
    )

    # Build the PostgreSQL URL safely.
    # This avoids problems if the password contains
    # characters such as @, #, :, /, etc.

    # ---------------------------------------------------------
    # Database configuration
    # ---------------------------------------------------------

    if db_password:
        app.config["SQLALCHEMY_DATABASE_URI"] = URL.create(
            drivername="postgresql+psycopg",
            username=db_user,
            password=db_password,
            host=db_host,
            port=db_port,
            database=db_name
        )

        # Help detect stale database connections and avoid
        # reusing connections that have been idle too long.
        app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
            "pool_pre_ping": True,
            "pool_recycle": 300,
            "pool_timeout": 30,
            "pool_size": 3,
            "max_overflow": 2
        }

    else:
        if environment == "production":
            raise RuntimeError(
                "KAMPUSX_DB_PASSWORD must be configured "
                "when KAMPUSX_ENV=production."
            )

        # SQLite fallback is for local development/testing only.
        app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///campus.db"

    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # ---------------------------------------------------------
    # Secret key
    # ---------------------------------------------------------

    secret_key = os.environ.get(
        "KAMPUSX_SECRET_KEY"
    )

    if not secret_key:

        if environment == "production":
            raise RuntimeError(
                "KAMPUSX_SECRET_KEY must be configured "
                "when KAMPUSX_ENV=production."
            )

        secret_key = (
            "development-only-change-this-secret"
        )

    app.config["SECRET_KEY"] = secret_key

    # ---------------------------------------------------------
    # Debug
    # ---------------------------------------------------------

    if environment == "production":

        app.config["DEBUG"] = False

    else:

        app.config["DEBUG"] = _get_bool(
            "KAMPUSX_DEBUG",
            True
        )

    # ---------------------------------------------------------
    # Upload limit
    # ---------------------------------------------------------

    app.config["MAX_CONTENT_LENGTH"] = int(
        os.environ.get(
            "KAMPUSX_MAX_CONTENT_LENGTH",
            str(5 * 1024 * 1024)
        )
    )

    # ---------------------------------------------------------
    # College email
    # ---------------------------------------------------------

    app.config["COLLEGE_EMAIL_DOMAIN"] = os.environ.get(
        "KAMPUSX_COLLEGE_EMAIL_DOMAIN",
        "kiit.ac.in"
    ).strip().lower().lstrip("@").rstrip(".")

    # ---------------------------------------------------------
    # Password reset
    # ---------------------------------------------------------

    app.config["PASSWORD_RESET_MINUTES"] = int(
        os.environ.get(
            "KAMPUSX_PASSWORD_RESET_MINUTES",
            "30"
        )
    )

    # ---------------------------------------------------------
    # API token
    # ---------------------------------------------------------

    app.config["API_ACCESS_TOKEN_DAYS"] = int(
        os.environ.get(
            "KAMPUSX_API_ACCESS_TOKEN_DAYS",
            "15"
        )
    )

    app.config["API_REFRESH_TOKEN_DAYS"] = int(
        os.environ.get(
            "KAMPUSX_API_REFRESH_TOKEN_DAYS",
            "180"
        )
    )

    app.config["API_RATE_LIMIT"] = os.environ.get(
        "KAMPUSX_API_RATE_LIMIT",
        "120 per minute"
    )

    # ---------------------------------------------------------
    # SMTP
    # ---------------------------------------------------------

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

    # ---------------------------------------------------------
    # RESEND EMAIL API
    # ---------------------------------------------------------
    
    app.config["RESEND_API_KEY"] = os.environ.get(
        "RESEND_API_KEY",
        ""
    ).strip()
    
    app.config["RESEND_FROM_EMAIL"] = os.environ.get(
        "RESEND_FROM_EMAIL",
        ""
    ).strip()

    # ---------------------------------------------------------
    # Session security
    # ---------------------------------------------------------

    app.config["SESSION_COOKIE_HTTPONLY"] = True

    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    app.config["SESSION_COOKIE_SECURE"] = _get_bool(
        "KAMPUSX_HTTPS",
        environment == "production"
    )

    # ---------------------------------------------------------
    # Upload folders
    # ---------------------------------------------------------

    # =========================================================
    # FILE STORAGE
    # =========================================================

    storage_root = os.environ.get(
        "KAMPUSX_STORAGE_ROOT",
        "uploads"
    ).strip()

    public_storage_root = os.environ.get(
        "KAMPUSX_PUBLIC_STORAGE_ROOT",
        "static/uploads"
    ).strip()

    private_storage_root = os.environ.get(
        "KAMPUSX_PRIVATE_STORAGE_ROOT",
        "uploads/private"
    ).strip()

    app.config["STORAGE_ROOT"] = os.path.join(
        app.root_path,
        storage_root
    )

    app.config["PUBLIC_STORAGE_ROOT"] = os.path.join(
        app.root_path,
        public_storage_root
    )

    app.config["PRIVATE_STORAGE_ROOT"] = os.path.join(
        app.root_path,
        private_storage_root
    )

    # Private files
    app.config["UPLOAD_FOLDER"] = os.path.join(
        app.config["PRIVATE_STORAGE_ROOT"],
        "resumes"
    )

    # Public files
    app.config["MARKETPLACE_UPLOAD_FOLDER"] = os.path.join(
        app.config["PUBLIC_STORAGE_ROOT"],
        "marketplace"
    )

    app.config["LOST_FOUND_UPLOAD_FOLDER"] = os.path.join(
        app.config["PUBLIC_STORAGE_ROOT"],
        "lost_found"
    )

    app.config["SOCIETY_UPLOAD_FOLDER"] = os.path.join(
        app.config["PUBLIC_STORAGE_ROOT"],
        "societies"
    )

    app.config["EVENT_PAYMENT_UPLOAD_FOLDER"] = os.path.join(
        app.config["PUBLIC_STORAGE_ROOT"],
        "event_payments"
    )

    # ---------------------------------------------------------
    # Allowed image extensions
    # ---------------------------------------------------------

    app.config["ALLOWED_IMAGE_EXTENSIONS"] = {
        "jpg",
        "jpeg",
        "png",
        "webp"
    }

    # ---------------------------------------------------------
    # CORS
    # ---------------------------------------------------------

    app.config["CORS_ORIGINS"] = [
        origin.strip()
        for origin in os.environ.get(
            "KAMPUSX_CORS_ORIGINS",
            ""
        ).split(",")
        if origin.strip()
    ]