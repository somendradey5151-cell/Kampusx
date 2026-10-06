from flask import jsonify, request

from extensions import csrf
from models import User

from api.auth import api_login_required


def _user_profile_payload(user):
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "roll_number": user.roll_number,
        "phone": user.phone,
        "course": user.course,
        "is_admin": bool(user.is_admin),
        "email_verified": bool(user.email_verified),
        "created_at": (
            user.created_at.isoformat()
            if user.created_at
            else None
        )
    }


def register_user_routes(app):

    # =========================================================
    # GET CURRENT USER PROFILE
    # =========================================================

    @app.get("/api/users/me")
    @api_login_required
    def api_current_user(user):

        return jsonify({
            "success": True,
            "user": _user_profile_payload(user)
        }), 200


    # =========================================================
    # UPDATE CURRENT USER PROFILE
    # =========================================================

    @app.put("/api/users/me")
    @csrf.exempt
    @api_login_required
    def api_update_current_user(user):

        data = request.get_json(silent=True) or {}

        # -----------------------------------------------------
        # NAME
        # -----------------------------------------------------

        if "name" in data:

            name = str(
                data.get("name", "")
            ).strip()

            if not name:

                return jsonify({
                    "success": False,
                    "error": "Name cannot be empty."
                }), 400

            user.name = name


        # -----------------------------------------------------
        # ROLL NUMBER
        # -----------------------------------------------------

        if "roll_number" in data:

            roll_number = str(
                data.get("roll_number", "")
            ).strip()

            if roll_number:

                existing_user = User.query.filter(
                    User.roll_number == roll_number,
                    User.id != user.id
                ).first()

                if existing_user:

                    return jsonify({
                        "success": False,
                        "error": (
                            "This roll number is already "
                            "associated with another account."
                        )
                    }), 409

                user.roll_number = roll_number

            else:

                user.roll_number = None


        # -----------------------------------------------------
        # PHONE
        # -----------------------------------------------------

        if "phone" in data:

            phone = str(
                data.get("phone", "")
            ).strip()

            user.phone = phone or None


        # -----------------------------------------------------
        # COURSE
        # -----------------------------------------------------

        if "course" in data:

            course = str(
                data.get("course", "")
            ).strip()

            user.course = course or None


        # -----------------------------------------------------
        # PROTECTED FIELDS
        # -----------------------------------------------------

        protected_fields = {
            "email",
            "password",
            "password_hash",
            "is_admin",
            "email_verified",
            "id"
        }

        attempted_protected_fields = (
            protected_fields.intersection(data.keys())
        )

        if attempted_protected_fields:

            return jsonify({
                "success": False,
                "error": (
                    "Email, password, account ID, admin status "
                    "and email verification status cannot be "
                    "changed through this endpoint."
                )
            }), 400


        # -----------------------------------------------------
        # SAVE
        # -----------------------------------------------------

        try:

            from extensions import db

            db.session.commit()

        except Exception:

            from extensions import db

            db.session.rollback()

            return jsonify({
                "success": False,
                "error": "Unable to update profile."
            }), 500


        return jsonify({
            "success": True,
            "message": "Profile updated successfully.",
            "user": _user_profile_payload(user)
        }), 200