from functools import wraps

from flask import current_app, jsonify, request
from itsdangerous import (
    BadSignature,
    SignatureExpired,
    URLSafeTimedSerializer
)
from werkzeug.security import check_password_hash

from extensions import csrf
from models import User


# =========================================================
# API TOKEN SERIALIZER
# =========================================================

def _serializer():

    return URLSafeTimedSerializer(
        current_app.config["SECRET_KEY"],
        salt="kampusx-api-auth-v1"
    )


# =========================================================
# CREATE API TOKEN
# =========================================================

def _make_token(user):

    return _serializer().dumps({
        "user_id": user.id
    })


# =========================================================
# GET USER FROM BEARER TOKEN
# =========================================================

def _get_token_user():

    authorization = request.headers.get(
        "Authorization",
        ""
    ).strip()

    if not authorization.lower().startswith("bearer "):
        return None

    token = authorization[7:].strip()

    if not token:
        return None

    token_days = int(
        current_app.config.get(
            "API_TOKEN_DAYS",
            30
        )
    )

    max_age = (
        token_days
        * 24
        * 60
        * 60
    )

    try:

        payload = _serializer().loads(
            token,
            max_age=max_age
        )

    except (
        BadSignature,
        SignatureExpired
    ):

        return None

    user_id = payload.get(
        "user_id"
    )

    if not user_id:
        return None

    return User.query.get(
        user_id
    )


# =========================================================
# API LOGIN REQUIRED DECORATOR
# =========================================================

def api_login_required(view_func):

    @wraps(view_func)
    def wrapped(*args, **kwargs):

        user = _get_token_user()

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
# USER RESPONSE DATA
# =========================================================

def _user_payload(user):

    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "roll_number": user.roll_number,
        "course": user.course,
        "phone": user.phone,
        "is_admin": bool(
            user.is_admin
        )
    }


# =========================================================
# API AUTHENTICATION ROUTES
# =========================================================

def register_api_auth_routes(app):

    # =====================================================
    # API LOGIN
    # =====================================================

    @app.post("/api/auth/login")
    @csrf.exempt
    def api_login():

        data = request.get_json(
            silent=True
        ) or {}

        email = str(
            data.get(
                "email",
                ""
            )
        ).strip().lower()

        password = str(
            data.get(
                "password",
                ""
            )
        )

        if not email or not password:

            return jsonify({
                "success": False,
                "error": (
                    "Email and password are required."
                )
            }), 400

        user = User.query.filter_by(
            email=email
        ).first()

        if (
            user is None
            or not user.password_hash
        ):

            return jsonify({
                "success": False,
                "error": (
                    "Invalid email or password."
                )
            }), 401

        if not check_password_hash(
            user.password_hash,
            password
        ):

            return jsonify({
                "success": False,
                "error": (
                    "Invalid email or password."
                )
            }), 401

        token = _make_token(
            user
        )

        token_days = int(
            current_app.config.get(
                "API_TOKEN_DAYS",
                30
            )
        )

        return jsonify({

            "success": True,

            "message": (
                "Login successful."
            ),

            "token": token,

            "token_type": "Bearer",

            "expires_in_days": token_days,

            "user": _user_payload(
                user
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

            "user": _user_payload(
                user
            )

        }), 200


    # =====================================================
    # API LOGOUT
    # =====================================================

    @app.post("/api/auth/logout")
    @csrf.exempt
    def api_logout():

        return jsonify({

            "success": True,

            "message": (
                "Logout successful. "
                "Remove the Bearer token from the client."
            )

        }), 200