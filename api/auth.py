from datetime import datetime, timedelta
from functools import wraps
from uuid import uuid4

from flask import current_app, jsonify, request
from itsdangerous import (
    BadSignature,
    SignatureExpired,
    URLSafeTimedSerializer
)
from werkzeug.security import check_password_hash

from extensions import csrf, db
from models import User, ApiRefreshToken
from extensions import db, limiter


# =========================================================
# ACCESS TOKEN SERIALIZER
# =========================================================

def _access_serializer():
    return URLSafeTimedSerializer(
        current_app.config["SECRET_KEY"],
        salt="kampusx-api-access-v1"
    )


# =========================================================
# REFRESH TOKEN SERIALIZER
# =========================================================

def _refresh_serializer():
    return URLSafeTimedSerializer(
        current_app.config["SECRET_KEY"],
        salt="kampusx-api-refresh-v1"
    )


# =========================================================
# TOKEN SETTINGS
# =========================================================

def _access_token_days():
    return int(
        current_app.config.get(
            "API_ACCESS_TOKEN_DAYS",
            15
        )
    )


def _refresh_token_days():
    return int(
        current_app.config.get(
            "API_REFRESH_TOKEN_DAYS",
            180
        )
    )


# =========================================================
# CREATE ACCESS TOKEN
# =========================================================

def _make_access_token(user):
    return _access_serializer().dumps({
        "type": "access",
        "user_id": user.id,
        "issued_at": datetime.utcnow().isoformat()
    })


# =========================================================
# CREATE REFRESH TOKEN
# =========================================================

def _make_refresh_token(user, token_id):
    return _refresh_serializer().dumps({
        "type": "refresh",
        "user_id": user.id,
        "token_id": token_id,
        "issued_at": datetime.utcnow().isoformat()
    })


# =========================================================
# READ ACCESS TOKEN
# =========================================================

def _get_access_token_user():
    authorization = request.headers.get(
        "Authorization",
        ""
    ).strip()

    if not authorization.lower().startswith("bearer "):
        return None

    token = authorization[7:].strip()

    if not token:
        return None

    max_age = (
        _access_token_days()
        * 24
        * 60
        * 60
    )

    try:
        payload = _access_serializer().loads(
            token,
            max_age=max_age
        )
    except (
        BadSignature,
        SignatureExpired
    ):
        return None

    if payload.get("type") != "access":
        return None

    user_id = payload.get("user_id")

    if not isinstance(user_id, int):
        return None

    return db.session.get(User, user_id)


# =========================================================
# READ REFRESH TOKEN
# =========================================================

def _get_refresh_token_data(refresh_token):
    max_age = (
        _refresh_token_days()
        * 24
        * 60
        * 60
    )

    try:
        payload = _refresh_serializer().loads(
            refresh_token,
            max_age=max_age
        )
    except (
        BadSignature,
        SignatureExpired
    ):
        return None

    if payload.get("type") != "refresh":
        return None

    user_id = payload.get("user_id")
    token_id = payload.get("token_id")

    if not isinstance(user_id, int):
        return None

    if not isinstance(token_id, str):
        return None

    return {
        "user_id": user_id,
        "token_id": token_id
    }


# =========================================================
# API LOGIN REQUIRED
# =========================================================

def api_login_required(view_func):

    @wraps(view_func)
    def wrapped(*args, **kwargs):

        user = _get_access_token_user()

        if user is None:
            return jsonify({
                "success": False,
                "error": "Authentication required."
            }), 401

        return view_func(
            user,
            *args,
            **kwargs
        )

    return wrapped


# =========================================================
# USER RESPONSE
# =========================================================

def _user_payload(user):
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "roll_number": user.roll_number,
        "course": user.course,
        "phone": user.phone,
        "is_admin": bool(user.is_admin)
    }


# =========================================================
# CREATE REFRESH TOKEN RECORD
# =========================================================

def _create_refresh_token_record(user):

    token_id = uuid4().hex

    expires_at = (
        datetime.utcnow()
        + timedelta(
            days=_refresh_token_days()
        )
    )

    refresh_record = ApiRefreshToken(
        token_id=token_id,
        user_id=user.id,
        expires_at=expires_at,
        revoked=False
    )

    db.session.add(refresh_record)

    return token_id


# =========================================================
# TOKEN RESPONSE
# =========================================================

def _token_response(user):

    access_token = _make_access_token(user)

    token_id = _create_refresh_token_record(user)

    refresh_token = _make_refresh_token(
        user,
        token_id
    )

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "Bearer",
        "access_token_expires_in_days": _access_token_days(),
        "refresh_token_expires_in_days": _refresh_token_days()
    }


# =========================================================
# REGISTER API AUTH ROUTES
# =========================================================

def register_api_auth_routes(app):

    # =====================================================
    # LOGIN
    # =====================================================

    @app.post("/api/auth/login")
    @limiter.limit("5 per minute")
    @csrf.exempt
    def api_login():

        data = request.get_json(
            silent=True
        ) or {}

        email = str(
            data.get("email", "")
        ).strip().lower()

        password = str(
            data.get("password", "")
        )

        if not email or not password:
            return jsonify({
                "success": False,
                "error": "Email and password are required."
            }), 400

        user = User.query.filter_by(
            email=email
        ).first()

        if user is None or not user.password_hash:

            return jsonify({
                "success": False,
                "error": "Invalid email or password."
            }), 401

        if not check_password_hash(
            user.password_hash,
            password
        ):

            return jsonify({
                "success": False,
                "error": "Invalid email or password."
            }), 401

        token_data = _token_response(user)

        db.session.commit()

        return jsonify({
            "success": True,
            "message": "Login successful.",
            **token_data,
            "user": _user_payload(user)
        }), 200


    # =====================================================
    # REFRESH TOKEN
    # =====================================================

    @app.post("/api/auth/refresh")
    @limiter.limit("10 per minute")
    @csrf.exempt
    def api_refresh():

        data = request.get_json(
            silent=True
        ) or {}

        refresh_token = str(
            data.get(
                "refresh_token",
                ""
            )
        ).strip()

        if not refresh_token:

            return jsonify({
                "success": False,
                "error": "Refresh token is required."
            }), 400

        token_data = _get_refresh_token_data(
            refresh_token
        )

        if token_data is None:

            return jsonify({
                "success": False,
                "error": "Invalid or expired refresh token."
            }), 401

        old_token_id = token_data["token_id"]
        user_id = token_data["user_id"]

        old_record = ApiRefreshToken.query.filter_by(
            token_id=old_token_id
        ).first()

        if old_record is None:

            return jsonify({
                "success": False,
                "error": "Invalid refresh token."
            }), 401

        if old_record.user_id != user_id:

            return jsonify({
                "success": False,
                "error": "Invalid refresh token."
            }), 401

        if old_record.revoked:

            return jsonify({
                "success": False,
                "error": "Refresh token has already been revoked."
            }), 401

        if old_record.expires_at <= datetime.utcnow():

            old_record.revoked = True

            db.session.commit()

            return jsonify({
                "success": False,
                "error": "Refresh token has expired."
            }), 401

        user = db.session.get(
            User,
            user_id
        )

        if user is None:

            return jsonify({
                "success": False,
                "error": "User account not found."
            }), 401

        # -------------------------------------------------
        # CREATE NEW TOKENS
        # -------------------------------------------------

        new_access_token = _make_access_token(user)

        new_token_id = _create_refresh_token_record(
            user
        )

        new_refresh_token = _make_refresh_token(
            user,
            new_token_id
        )

        # -------------------------------------------------
        # ROTATE OLD TOKEN
        # -------------------------------------------------

        old_record.revoked = True

        old_record.replaced_by_token_id = (
            new_token_id
        )

        db.session.commit()

        return jsonify({
            "success": True,
            "message": "Token refreshed successfully.",
            "access_token": new_access_token,
            "refresh_token": new_refresh_token,
            "token_type": "Bearer",
            "access_token_expires_in_days": (
                _access_token_days()
            ),
            "refresh_token_expires_in_days": (
                _refresh_token_days()
            )
        }), 200


    # =====================================================
    # CURRENT USER
    # =====================================================

    @app.get("/api/auth/me")
    @api_login_required
    def api_me(user):

        return jsonify({
            "success": True,
            "user": _user_payload(user)
        }), 200


    # =====================================================
    # LOGOUT
    # =====================================================

    @app.post("/api/auth/logout")
    @csrf.exempt
    def api_logout():

        data = request.get_json(
            silent=True
        ) or {}

        refresh_token = str(
            data.get(
                "refresh_token",
                ""
            )
        ).strip()

        if refresh_token:

            token_data = _get_refresh_token_data(
                refresh_token
            )

            if token_data:

                token_record = (
                    ApiRefreshToken.query
                    .filter_by(
                        token_id=token_data["token_id"]
                    )
                    .first()
                )

                if token_record:
                    token_record.revoked = True
                    db.session.commit()

        return jsonify({
            "success": True,
            "message": (
                "Logout successful. "
                "Remove the access and refresh "
                "tokens from the client."
            )
        }), 200