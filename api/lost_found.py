from pathlib import Path

from flask import (
    current_app,
    jsonify,
    request
)
from werkzeug.utils import secure_filename

from extensions import db, csrf
from models import LostFoundItem, Notification, User

from api.auth import api_login_required


ALLOWED_EXTENSIONS = {
    "png",
    "jpg",
    "jpeg",
    "gif",
    "webp"
}


def _allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower()
        in ALLOWED_EXTENSIONS
    )


def _get_data():
    """
    Supports both:

    1. application/json
    2. multipart/form-data
    """

    if request.is_json:
        return request.get_json(silent=True) or {}

    return request.form


def _get_owner(item):
    """
    LostFoundItem has user_id but does not have
    a SQLAlchemy 'user' relationship.

    Therefore we fetch the User explicitly.
    """

    if not item.user_id:
        return None

    return User.query.get(item.user_id)


def _payload(item, user=None):

    owner = _get_owner(item)

    owner_name = (
        owner.name
        if owner
        else None
    )

    can_manage = False

    if user is not None:
        can_manage = (
            item.user_id == user.id
            or bool(user.is_admin)
        )

    return {
        "id": item.id,
        "item_type": item.item_type,
        "item_name": item.item_name,
        "description": item.description,
        "location": item.location,
        "date": item.date,
        "contact": item.contact,
        "status": item.status,
        "photo": item.photo,
        "user_id": item.user_id,
        "owner_name": owner_name,
        "can_manage": can_manage
    }


def _can_manage(item, user):
    return (
        item.user_id == user.id
        or bool(user.is_admin)
    )


def register_lost_found_api_routes(app):

    # =========================================================
    # GET ALL LOST & FOUND ITEMS
    # =========================================================

    @app.get("/api/lost-found")
    def api_lost_found_list():

        search = request.args.get(
            "search",
            ""
        ).strip().lower()

        item_type = request.args.get(
            "type",
            ""
        ).strip().upper()

        query = LostFoundItem.query

        if item_type in {"LOST", "FOUND"}:
            query = query.filter_by(
                item_type=item_type
            )

        if search:
            query = query.filter(
                db.or_(
                    LostFoundItem.item_name.ilike(
                        f"%{search}%"
                    ),
                    LostFoundItem.description.ilike(
                        f"%{search}%"
                    ),
                    LostFoundItem.location.ilike(
                        f"%{search}%"
                    )
                )
            )

        items = query.order_by(
            LostFoundItem.id.desc()
        ).all()

        return jsonify({
            "success": True,
            "count": len(items),
            "items": [
                _payload(item)
                for item in items
            ]
        }), 200


    # =========================================================
    # GET ONE ITEM
    # =========================================================

    @app.get("/api/lost-found/<int:item_id>")
    @api_login_required
    def api_lost_found_detail(user, item_id):

        item = LostFoundItem.query.get(item_id)

        if item is None:
            return jsonify({
                "success": False,
                "error": "Lost & Found item not found."
            }), 404

        return jsonify({
            "success": True,
            "item": _payload(item, user)
        }), 200


    # =========================================================
    # CREATE ITEM
    # =========================================================

    @app.post("/api/lost-found")
    @csrf.exempt
    @api_login_required
    def api_create_lost_found(user):

        data = _get_data()

        item_type = str(
            data.get("item_type", "")
        ).strip().upper()

        item_name = str(
            data.get("item_name", "")
        ).strip()

        description = str(
            data.get("description", "")
        ).strip()

        location = str(
            data.get("location", "")
        ).strip()

        date = str(
            data.get("date", "")
        ).strip()

        contact = str(
            data.get("contact", "")
        ).strip()

        if item_type not in {"LOST", "FOUND"}:
            return jsonify({
                "success": False,
                "error": (
                    "item_type must be either "
                    "LOST or FOUND."
                )
            }), 400

        if not item_name:
            return jsonify({
                "success": False,
                "error": "item_name is required."
            }), 400

        if not description:
            return jsonify({
                "success": False,
                "error": "description is required."
            }), 400

        if not location:
            return jsonify({
                "success": False,
                "error": "location is required."
            }), 400

        if not date:
            return jsonify({
                "success": False,
                "error": "date is required."
            }), 400

        if not contact:
            return jsonify({
                "success": False,
                "error": "contact is required."
            }), 400

        item = LostFoundItem(
            item_type=item_type,
            item_name=item_name,
            description=description,
            location=location,
            date=date,
            contact=contact,
            status="ACTIVE",
            user_id=user.id
        )

        # Optional photo
        photo = request.files.get("photo")

        if photo and photo.filename:

            filename = secure_filename(
                photo.filename
            )

            if not filename:
                return jsonify({
                    "success": False,
                    "error": "Invalid photo filename."
                }), 400

            if not _allowed_file(filename):
                return jsonify({
                    "success": False,
                    "error": (
                        "Invalid photo format. "
                        "Allowed: png, jpg, jpeg, gif, webp."
                    )
                }), 400

            upload_folder = current_app.config.get(
                "UPLOAD_FOLDER"
            )

            if not upload_folder:
                return jsonify({
                    "success": False,
                    "error": "Upload folder is not configured."
                }), 500

            upload_path = Path(upload_folder)

            upload_path.mkdir(
                parents=True,
                exist_ok=True
            )

            photo.save(
                str(upload_path / filename)
            )

            item.photo_filename = filename

        try:

            db.session.add(item)
            db.session.commit()

        except Exception:

            db.session.rollback()

            return jsonify({
                "success": False,
                "error": "Unable to create Lost & Found item."
            }), 500

        return jsonify({
            "success": True,
            "message": (
                "Lost & Found item created successfully."
            ),
            "item": _payload(item, user)
        }), 201


    # =========================================================
    # UPDATE ITEM
    # =========================================================

    @app.put("/api/lost-found/<int:item_id>")
    @csrf.exempt
    @api_login_required
    def api_update_lost_found(user, item_id):

        item = LostFoundItem.query.get(item_id)

        if item is None:
            return jsonify({
                "success": False,
                "error": "Lost & Found item not found."
            }), 404

        if not _can_manage(item, user):
            return jsonify({
                "success": False,
                "error": "You cannot edit this item."
            }), 403

        data = _get_data()

        if "item_type" in data:

            item_type = str(
                data.get("item_type", "")
            ).strip().upper()

            if item_type not in {"LOST", "FOUND"}:
                return jsonify({
                    "success": False,
                    "error": (
                        "item_type must be either "
                        "LOST or FOUND."
                    )
                }), 400

            item.item_type = item_type

        if "item_name" in data:

            item_name = str(
                data.get("item_name", "")
            ).strip()

            if not item_name:
                return jsonify({
                    "success": False,
                    "error": "item_name cannot be empty."
                }), 400

            item.item_name = item_name

        if "description" in data:
            item.description = str(
                data.get("description", "")
            ).strip()

        if "location" in data:
            item.location = str(
                data.get("location", "")
            ).strip()

        if "date" in data:
            item.date = str(
                data.get("date", "")
            ).strip()

        if "contact" in data:
            item.contact = str(
                data.get("contact", "")
            ).strip()

        if "status" in data:

            status = str(
                data.get("status", "")
            ).strip().upper()

            if status not in {
                "ACTIVE",
                "RESOLVED"
            }:
                return jsonify({
                    "success": False,
                    "error": (
                        "status must be ACTIVE "
                        "or RESOLVED."
                    )
                }), 400

            item.status = status

        # Optional replacement photo
        photo = request.files.get("photo")

        if photo and photo.filename:

            filename = secure_filename(
                photo.filename
            )

            if not filename:
                return jsonify({
                    "success": False,
                    "error": "Invalid photo filename."
                }), 400

            if not _allowed_file(filename):
                return jsonify({
                    "success": False,
                    "error": (
                        "Invalid photo format. "
                        "Allowed: png, jpg, jpeg, gif, webp."
                    )
                }), 400

            upload_folder = current_app.config.get(
                "UPLOAD_FOLDER"
            )

            if not upload_folder:
                return jsonify({
                    "success": False,
                    "error": "Upload folder is not configured."
                }), 500

            upload_path = Path(upload_folder)

            upload_path.mkdir(
                parents=True,
                exist_ok=True
            )

            photo.save(
                str(upload_path / filename)
            )

            item.photo_filename = filename

        try:

            db.session.commit()

        except Exception:

            db.session.rollback()

            return jsonify({
                "success": False,
                "error": "Unable to update Lost & Found item."
            }), 500

        return jsonify({
            "success": True,
            "message": (
                "Lost & Found item updated successfully."
            ),
            "item": _payload(item, user)
        }), 200


    # =========================================================
    # DELETE ITEM
    # =========================================================

    @app.delete("/api/lost-found/<int:item_id>")
    @csrf.exempt
    @api_login_required
    def api_delete_lost_found(user, item_id):

        item = LostFoundItem.query.get(item_id)

        if item is None:
            return jsonify({
                "success": False,
                "error": "Lost & Found item not found."
            }), 404

        if not _can_manage(item, user):
            return jsonify({
                "success": False,
                "error": "You cannot delete this item."
            }), 403

        try:

            db.session.delete(item)
            db.session.commit()

        except Exception:

            db.session.rollback()

            return jsonify({
                "success": False,
                "error": "Unable to delete Lost & Found item."
            }), 500

        return jsonify({
            "success": True,
            "message": (
                "Lost & Found item deleted successfully."
            )
        }), 200


    # =========================================================
    # CONTACT OWNER
    # =========================================================

    @app.post("/api/lost-found/<int:item_id>/contact")
    @csrf.exempt
    @api_login_required
    def api_contact_lost_found(user, item_id):

        item = LostFoundItem.query.get(item_id)

        if item is None:
            return jsonify({
                "success": False,
                "error": "Lost & Found item not found."
            }), 404

        if item.user_id == user.id:
            return jsonify({
                "success": False,
                "error": "You cannot contact yourself."
            }), 400

        # Fetch owner explicitly because LostFoundItem
        # does not have an item.user relationship.
        owner = _get_owner(item)

        if owner is None:
            return jsonify({
                "success": False,
                "error": "Item owner not found."
            }), 404

        notification = Notification(
            user_id=owner.id,
            sender_id=user.id,
            notification_type="LOST_FOUND_CONTACT",
            message=(
                f"{user.name} is interested in "
                f"your Lost & Found item: {item.item_name}"
            ),
            link=f"/lost-found/{item.id}"
        )

        try:

            db.session.add(notification)
            db.session.commit()

        except Exception:

            db.session.rollback()

            return jsonify({
                "success": False,
                "error": "Unable to contact item owner."
            }), 500

        return jsonify({
            "success": True,
            "message": "Owner has been notified."
        }), 201