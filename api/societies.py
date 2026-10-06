from flask import jsonify, request, current_app

from extensions import db, csrf
from models import Society, SocietyApplication

from api.auth import api_login_required

import os
import secrets

from werkzeug.utils import secure_filename


def _society_payload(society):

    return {
        "id": society.id,
        "name": society.name,
        "category": society.category,
        "description": society.description,
        "roles": society.roles,
        "recruitment_status": society.recruitment_status,
        "deadline": society.deadline,
        "contact": society.contact,
        "logo_filename": society.logo_filename,
        "user_id": society.user_id
    }


def _application_payload(application):

    return {
        "id": application.id,
        "society_id": application.society_id,
        "user_id": application.user_id,
        "name": application.name,
        "email": application.email,
        "role": application.role,
        "status": application.status,
        "resume_uploaded": bool(
            application.resume_filename
        )
    }


def register_society_api_routes(app):

    @app.get("/api/societies")
    def api_societies():

        societies = (
            Society.query
            .order_by(Society.id.desc())
            .all()
        )

        return jsonify({
            "success": True,
            "count": len(societies),
            "societies": [
                _society_payload(society)
                for society in societies
            ]
        }), 200


    @app.get("/api/societies/<int:society_id>")
    def api_society_details(society_id):

        society = Society.query.get(society_id)

        if society is None:
            return jsonify({
                "success": False,
                "error": "Society not found."
            }), 404

        return jsonify({
            "success": True,
            "society": _society_payload(society)
        }), 200


    @app.post("/api/societies/<int:society_id>/apply")
    @csrf.exempt
    @api_login_required
    def api_apply_society(user, society_id):

        society = Society.query.get(society_id)

        if society is None:
            return jsonify({
                "success": False,
                "error": "Society not found."
            }), 404

        if society.recruitment_status != "OPEN":
            return jsonify({
                "success": False,
                "error": "Recruitment for this society is closed."
            }), 400

        account_email = (
            user.email or ""
        ).strip().lower()

        existing_application = (
            SocietyApplication.query
            .filter(
                SocietyApplication.society_id == society.id,
                db.or_(
                    SocietyApplication.user_id == user.id,
                    db.func.lower(
                        SocietyApplication.email
                    ) == account_email
                )
            )
            .first()
        )

        if existing_application:

            return jsonify({
                "success": False,
                "error": (
                    "You can apply to this society only once. "
                    "Your application has already been submitted."
                )
            }), 409

        name = request.form.get(
            "name",
            ""
        ).strip()

        if not name:
            return jsonify({
                "success": False,
                "error": "Full name is required."
            }), 400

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

        if not role_text:
            return jsonify({
                "success": False,
                "error": (
                    "Please select at least one "
                    "recruitment domain."
                )
            }), 400

        resume = request.files.get("resume")

        if not resume or not resume.filename:
            return jsonify({
                "success": False,
                "error": "Resume is required."
            }), 400

        extension = os.path.splitext(
            resume.filename
        )[1].lower()

        if extension != ".pdf":
            return jsonify({
                "success": False,
                "error": "Only PDF resumes are allowed."
            }), 400

        application = SocietyApplication(
            society_id=society.id,
            user_id=user.id,
            name=name,
            email=account_email,
            role=role_text,
            resume_filename=None,
            status="PENDING"
        )

        db.session.add(application)
        db.session.commit()

        try:

            os.makedirs(
                current_app.config["UPLOAD_FOLDER"],
                exist_ok=True
            )

            safe_name = secure_filename(
                resume.filename
            )

            filename = (
                f"resume_{secrets.token_hex(16)}_"
                f"{safe_name}"
            )

            resume_path = os.path.join(
                current_app.config["UPLOAD_FOLDER"],
                filename
            )

            resume.save(resume_path)

            application.resume_filename = filename

            db.session.commit()

        except Exception:

            db.session.rollback()

            return jsonify({
                "success": False,
                "error": (
                    "Unable to save the resume. "
                    "Application was not completed."
                )
            }), 500

        return jsonify({
            "success": True,
            "message": (
                "Society application submitted "
                "successfully."
            ),
            "application": _application_payload(
                application
            )
        }), 201