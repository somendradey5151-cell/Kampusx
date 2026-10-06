import os
import secrets

from flask import jsonify, request, current_app
from werkzeug.utils import secure_filename

from extensions import db, csrf
from models import MarketplaceItem

from api.auth import api_login_required
from models import MarketplaceItem, Notification


def _marketplace_payload(item):

    return {
        "id": item.id,
        "item_name": item.item_name,
        "category": item.category,
        "price": item.price,
        "description": item.description,
        "condition": item.condition,
        "location": item.location,
        "contact": item.contact,
        "date": item.date,
        "status": item.status,
        "photo": item.photo,
        "user_id": item.user_id
    }


def can_manage_marketplace_item(item, user):

    if not user:
        return False

    if user.is_admin:
        return True

    return (
        item.user_id is not None
        and item.user_id == user.id
    )


def register_marketplace_api_routes(app):

    # =========================================================
    # GET ALL MARKETPLACE ITEMS
    # =========================================================

    @app.get("/api/marketplace")
    def api_marketplace():

        search = request.args.get(
            "search",
            ""
        ).strip()

        category = request.args.get(
            "category",
            "ALL"
        ).strip()

        status = request.args.get(
            "status",
            "ALL"
        ).strip()

        query = MarketplaceItem.query

        if search:

            query = query.filter(
                db.or_(
                    MarketplaceItem.item_name.ilike(
                        f"%{search}%"
                    ),
                    MarketplaceItem.description.ilike(
                        f"%{search}%"
                    ),
                    MarketplaceItem.location.ilike(
                        f"%{search}%"
                    )
                )
            )

        if category and category != "ALL":

            query = query.filter(
                MarketplaceItem.category == category
            )

        if status and status != "ALL":

            query = query.filter(
                MarketplaceItem.status == status
            )

        items = (
            query
            .order_by(MarketplaceItem.id.desc())
            .all()
        )

        return jsonify({
            "success": True,
            "count": len(items),
            "filters": {
                "search": search,
                "category": category,
                "status": status
            },
            "items": [
                _marketplace_payload(item)
                for item in items
            ]
        }), 200


    # =========================================================
    # GET SINGLE MARKETPLACE ITEM
    # =========================================================

    @app.get("/api/marketplace/<int:item_id>")
    def api_marketplace_details(item_id):

        item = MarketplaceItem.query.get(item_id)

        if item is None:

            return jsonify({
                "success": False,
                "error": "Marketplace item not found."
            }), 404

        return jsonify({
            "success": True,
            "item": _marketplace_payload(item)
        }), 200


    # =========================================================
    # CREATE MARKETPLACE ITEM
    # =========================================================

    @app.post("/api/marketplace")
    @csrf.exempt
    @api_login_required
    def api_create_marketplace_item(user):

        item_name = request.form.get(
            "item_name",
            ""
        ).strip()

        category = request.form.get(
            "category",
            ""
        ).strip()

        description = request.form.get(
            "description",
            ""
        ).strip()

        condition = request.form.get(
            "condition",
            ""
        ).strip()

        location = request.form.get(
            "location",
            ""
        ).strip()

        contact = request.form.get(
            "contact",
            ""
        ).strip()

        date = request.form.get(
            "date",
            ""
        ).strip()

        if not item_name:

            return jsonify({
                "success": False,
                "error": "Item name is required."
            }), 400

        if not category:

            return jsonify({
                "success": False,
                "error": "Category is required."
            }), 400

        if not description:

            return jsonify({
                "success": False,
                "error": "Description is required."
            }), 400

        if not condition:

            return jsonify({
                "success": False,
                "error": "Condition is required."
            }), 400

        if not location:

            return jsonify({
                "success": False,
                "error": "Location is required."
            }), 400

        if not contact:

            return jsonify({
                "success": False,
                "error": "Contact is required."
            }), 400

        if not date:

            return jsonify({
                "success": False,
                "error": "Date is required."
            }), 400

        price_text = request.form.get(
            "price",
            ""
        ).strip()

        if not price_text:

            return jsonify({
                "success": False,
                "error": "Price is required."
            }), 400

        try:

            price = float(price_text)

        except ValueError:

            return jsonify({
                "success": False,
                "error": "Invalid price."
            }), 400

        if price < 0:

            return jsonify({
                "success": False,
                "error": "Price cannot be negative."
            }), 400

        item = MarketplaceItem(
            item_name=item_name,
            category=category,
            price=price,
            description=description,
            condition=condition,
            location=location,
            contact=contact,
            date=date,
            status="AVAILABLE",
            user_id=user.id
        )

        db.session.add(item)
        db.session.flush()

        photo = request.files.get("photo")

        if photo and photo.filename:

            extension = (
                os.path.splitext(
                    photo.filename
                )[1]
                .lower()
                .replace(".", "")
            )

            allowed_extensions = current_app.config.get(
                "ALLOWED_IMAGE_EXTENSIONS",
                {
                    "jpg",
                    "jpeg",
                    "png",
                    "webp"
                }
            )

            if extension not in allowed_extensions:

                db.session.rollback()

                return jsonify({
                    "success": False,
                    "error": (
                        "Only JPG, JPEG, PNG and WEBP "
                        "images are allowed."
                    )
                }), 400

            safe_name = secure_filename(
                photo.filename
            )

            if not safe_name:

                db.session.rollback()

                return jsonify({
                    "success": False,
                    "error": "Invalid image filename."
                }), 400

            upload_folder = current_app.config[
                "MARKETPLACE_UPLOAD_FOLDER"
            ]

            os.makedirs(
                upload_folder,
                exist_ok=True
            )

            filename = (
                f"marketplace_{item.id}_"
                f"{secrets.token_hex(8)}_"
                f"{safe_name}"
            )

            photo_path = os.path.join(
                upload_folder,
                filename
            )

            try:

                photo.save(photo_path)

            except Exception:

                db.session.rollback()

                return jsonify({
                    "success": False,
                    "error": "Unable to save marketplace image."
                }), 500

            item.photo = filename

        try:

            db.session.commit()

        except Exception:

            db.session.rollback()

            return jsonify({
                "success": False,
                "error": "Unable to create marketplace listing."
            }), 500

        return jsonify({
            "success": True,
            "message": "Marketplace listing created successfully.",
            "item": _marketplace_payload(item)
        }), 201


    # =========================================================
    # EDIT MARKETPLACE ITEM
    # =========================================================

    @app.put("/api/marketplace/<int:item_id>")
    @csrf.exempt
    @api_login_required
    def api_edit_marketplace_item(user, item_id):

        item = MarketplaceItem.query.get(item_id)

        if item is None:

            return jsonify({
                "success": False,
                "error": "Marketplace item not found."
            }), 404

        if not can_manage_marketplace_item(
            item,
            user
        ):

            return jsonify({
                "success": False,
                "error": "You can only edit your own listing."
            }), 403

        data = request.get_json(
            silent=True
        )

        if not data:

            data = request.form

        # -----------------------------------------------------
        # Item name
        # -----------------------------------------------------

        if "item_name" in data:

            item_name = str(
                data.get(
                    "item_name",
                    ""
                )
            ).strip()

            if not item_name:

                return jsonify({
                    "success": False,
                    "error": "Item name cannot be empty."
                }), 400

            item.item_name = item_name

        # -----------------------------------------------------
        # Category
        # -----------------------------------------------------

        if "category" in data:

            category = str(
                data.get(
                    "category",
                    ""
                )
            ).strip()

            if not category:

                return jsonify({
                    "success": False,
                    "error": "Category cannot be empty."
                }), 400

            item.category = category

        # -----------------------------------------------------
        # Price
        # -----------------------------------------------------

        if "price" in data:

            try:

                price = float(
                    data.get("price")
                )

            except (TypeError, ValueError):

                return jsonify({
                    "success": False,
                    "error": "Invalid price."
                }), 400

            if price < 0:

                return jsonify({
                    "success": False,
                    "error": "Price cannot be negative."
                }), 400

            item.price = price

        # -----------------------------------------------------
        # Description
        # -----------------------------------------------------

        if "description" in data:

            description = str(
                data.get(
                    "description",
                    ""
                )
            ).strip()

            if not description:

                return jsonify({
                    "success": False,
                    "error": "Description cannot be empty."
                }), 400

            item.description = description

        # -----------------------------------------------------
        # Condition
        # -----------------------------------------------------

        if "condition" in data:

            condition = str(
                data.get(
                    "condition",
                    ""
                )
            ).strip()

            if not condition:

                return jsonify({
                    "success": False,
                    "error": "Condition cannot be empty."
                }), 400

            item.condition = condition

        # -----------------------------------------------------
        # Location
        # -----------------------------------------------------

        if "location" in data:

            location = str(
                data.get(
                    "location",
                    ""
                )
            ).strip()

            if not location:

                return jsonify({
                    "success": False,
                    "error": "Location cannot be empty."
                }), 400

            item.location = location

        # -----------------------------------------------------
        # Contact
        # -----------------------------------------------------

        if "contact" in data:

            contact = str(
                data.get(
                    "contact",
                    ""
                )
            ).strip()

            if not contact:

                return jsonify({
                    "success": False,
                    "error": "Contact cannot be empty."
                }), 400

            item.contact = contact

        # -----------------------------------------------------
        # Date
        # -----------------------------------------------------

        if "date" in data:

            date = str(
                data.get(
                    "date",
                    ""
                )
            ).strip()

            if not date:

                return jsonify({
                    "success": False,
                    "error": "Date cannot be empty."
                }), 400

            item.date = date

        # -----------------------------------------------------
        # Save changes
        # -----------------------------------------------------

        try:

            db.session.commit()

        except Exception:

            db.session.rollback()

            return jsonify({
                "success": False,
                "error": "Unable to update marketplace listing."
            }), 500

        return jsonify({
            "success": True,
            "message": "Marketplace listing updated successfully.",
            "item": _marketplace_payload(item)
        }), 200

            # =========================================================
    # MARK MARKETPLACE ITEM AS SOLD
    # =========================================================

    @app.post("/api/marketplace/<int:item_id>/sold")
    @csrf.exempt
    @api_login_required
    def api_mark_marketplace_sold(user, item_id):

        item = MarketplaceItem.query.get(item_id)

        if item is None:

            return jsonify({
                "success": False,
                "error": "Marketplace item not found."
            }), 404

        if not can_manage_marketplace_item(
            item,
            user
        ):

            return jsonify({
                "success": False,
                "error": "You can only update your own listing."
            }), 403

        item.status = "SOLD"

        try:

            db.session.commit()

        except Exception:

            db.session.rollback()

            return jsonify({
                "success": False,
                "error": "Unable to mark listing as sold."
            }), 500

        return jsonify({
            "success": True,
            "message": "Marketplace listing marked as sold.",
            "item": _marketplace_payload(item)
        }), 200

            # =========================================================
    # DELETE MARKETPLACE ITEM
    # =========================================================

    @app.delete("/api/marketplace/<int:item_id>")
    @csrf.exempt
    @api_login_required
    def api_delete_marketplace_item(user, item_id):

        item = MarketplaceItem.query.get(item_id)

        if item is None:

            return jsonify({
                "success": False,
                "error": "Marketplace item not found."
            }), 404

        if not can_manage_marketplace_item(
            item,
            user
        ):

            return jsonify({
                "success": False,
                "error": "You can only delete your own listing."
            }), 403

        # -----------------------------------------------------
        # Delete uploaded photo
        # -----------------------------------------------------

        if item.photo:

            photo_path = os.path.join(
                current_app.config[
                    "MARKETPLACE_UPLOAD_FOLDER"
                ],
                item.photo
            )

            if os.path.exists(photo_path):

                try:
                    os.remove(photo_path)

                except OSError:
                    pass

        # -----------------------------------------------------
        # Delete database record
        # -----------------------------------------------------

        try:

            db.session.delete(item)
            db.session.commit()

        except Exception:

            db.session.rollback()

            return jsonify({
                "success": False,
                "error": "Unable to delete marketplace listing."
            }), 500

        return jsonify({
            "success": True,
            "message": "Marketplace listing deleted successfully."
        }), 200

            # =========================================================
    # CONTACT SELLER
    # =========================================================

    @app.post("/api/marketplace/<int:item_id>/contact")
    @csrf.exempt
    @api_login_required
    def api_contact_marketplace_seller(user, item_id):

        item = MarketplaceItem.query.get(item_id)

        if item is None:

            return jsonify({
                "success": False,
                "error": "Marketplace item not found."
            }), 404

        # -----------------------------------------------------
        # Older listings may not have an account owner
        # -----------------------------------------------------

        if not item.user_id:

            return jsonify({
                "success": False,
                "error": (
                    "This marketplace listing does not "
                    "have a linked seller account."
                )
            }), 400

        # -----------------------------------------------------
        # User cannot contact themselves
        # -----------------------------------------------------

        if item.user_id == user.id:

            return jsonify({
                "success": False,
                "error": "You cannot contact yourself."
            }), 400

        data = request.get_json(
            silent=True
        ) or {}

        message = str(
            data.get(
                "message",
                ""
            )
        ).strip()

        if not message:

            message = (
                f"{user.name} is interested in your "
                f"marketplace item: {item.item_name}"
            )

        notification = Notification(
            user_id=item.user_id,
            sender_id=user.id,
            notification_type="MARKETPLACE_CONTACT",
            message=message,
            link=f"/marketplace/{item.id}"
        )

        db.session.add(notification)

        try:

            db.session.commit()

        except Exception:

            db.session.rollback()

            return jsonify({
                "success": False,
                "error": "Unable to contact the seller."
            }), 500

        return jsonify({
            "success": True,
            "message": "Your message has been sent to the seller."
        }), 201