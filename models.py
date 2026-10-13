from datetime import datetime

from extensions import db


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
# API REFRESH TOKEN
# =========================================================

class ApiRefreshToken(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    token_id = db.Column(
        db.String(64),
        unique=True,
        nullable=False,
        index=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False,
        index=True
    )

    expires_at = db.Column(
        db.DateTime,
        nullable=False
    )

    revoked = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    replaced_by_token_id = db.Column(
        db.String(64),
        nullable=True
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )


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

    # Optional external recruitment form or application page
    recruitment_url = db.Column(
        db.String(500),
        nullable=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=True
    )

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
