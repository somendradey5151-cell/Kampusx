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

from extensions import db, csrf, limiter

from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash

from sqlalchemy import inspect, text

from functools import wraps
from flask_cors import CORS

import os
import secrets
import hashlib
import smtplib
from email.message import EmailMessage
from datetime import datetime, timedelta, timezone

app = Flask(__name__)

from config import configure_app

configure_app(app)

@app.after_request
def add_security_headers(response):

    response.headers["X-Content-Type-Options"] = "nosniff"

    response.headers["X-Frame-Options"] = "SAMEORIGIN"

    response.headers["Referrer-Policy"] = (
        "strict-origin-when-cross-origin"
    )

    response.headers["Permissions-Policy"] = (
        "camera=(), "
        "microphone=(), "
        "geolocation=()"
    )

    return response


def allowed_image(filename):

    if not filename or "." not in filename:
        return False

    extension = filename.rsplit(".", 1)[1].lower()

    return extension in app.config[
        "ALLOWED_IMAGE_EXTENSIONS"
    ]


db.init_app(app)
csrf.init_app(app)
limiter.init_app(app)

CORS(
    app,
    resources={
        r"/api/*": {
            "origins": app.config["CORS_ORIGINS"]
        }
    }
)

from models import (
    User, PasswordResetToken, LostFoundItem, Society, SocietyApplication,
    SocietyMember, MarketplaceItem, Event, EventProgram, EventRegistration,
    Notification
)

from auth import (
    get_current_user,
    login_required,
    admin_required,
    register_auth_routes
)

from routes.profile import register_profile_routes
from routes.lost_found import (
    register_lost_found_routes,
    cleanup_expired_lost_found
)
from routes.marketplace import (
    register_marketplace_routes,
    cleanup_expired_marketplace
)

from routes.societies import (
    register_society_routes,
    can_manage_society_events,
    cleanup_expired_recruitment
)
from routes.events import (
    register_event_routes,
    cleanup_expired_events
)
from routes.notifications import register_notification_routes
from routes.admin import register_admin_routes
from api import register_api_routes

register_auth_routes(app)
register_profile_routes(app)
register_lost_found_routes(app)
register_marketplace_routes(app)
register_society_routes(app)
register_event_routes(app)
register_notification_routes(app)
register_admin_routes(app)
register_api_routes(app)


# =========================================================
# USER MODEL
# =========================================================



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
    add_column_if_missing(
        "society",
        "recruitment_url",
        "VARCHAR(500)"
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
# SOCIETY RECRUITMENT ACCESS HELPERS
# =========================================================





# =========================================================
# SOCIETIES
# =========================================================



# =========================================================
# SOCIETY DETAILS
# =========================================================



# =========================================================
# ADD SOCIETY
# =========================================================



# =========================================================
# SOCIETY LOGO
# =========================================================



# =========================================================
# APPLY TO SOCIETY
# =========================================================

# =========================================================
# APPLY TO SOCIETY
# =========================================================


# =========================================================
# SOCIETY APPLICATIONS
# =========================================================



# =========================================================
# APPLICATION STATUS
# =========================================================





# =========================================================
# PRIVATE SOCIETY RECRUITMENT DASHBOARD
# =========================================================



# =========================================================
# ADD RECRUITMENT TEAM MEMBER
# =========================================================



# =========================================================
# REMOVE RECRUITMENT TEAM MEMBER
# =========================================================



# =========================================================
# RESUME DOWNLOAD / VIEW
# =========================================================



# =========================================================
# EVENTS
# =========================================================



# =========================================================
# EVENT PAYMENT SCANNER
# =========================================================



# =========================================================
# EVENT DETAILS
# =========================================================



# =========================================================
# EVENT REGISTRATION
# =========================================================



# =========================================================
# CANCEL EVENT REGISTRATION
# =========================================================



# =========================================================
# ADMIN DASHBOARD
# =========================================================



# =========================================================
# ADMIN DELETE USER
# =========================================================



# =========================================================
# ADMIN DELETE MARKETPLACE ITEM
# =========================================================



# =========================================================
# ADMIN DELETE LOST & FOUND
# =========================================================



# =========================================================
# ADMIN DELETE SOCIETY
# =========================================================



# =========================================================
# ADMIN DELETE EVENT
# =========================================================



# =========================================================
# ADMIN DELETE APPLICATION
# =========================================================



# =========================================================
# ADMIN DELETE EVENT REGISTRATION
# =========================================================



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

    with app.app_context():

        cleanup_expired_events()
        cleanup_expired_recruitment()
        cleanup_expired_lost_found()
        cleanup_expired_marketplace()
    if __name__ == "__main__":
        app.run(
            debug=app.config["DEBUG"]
        )
