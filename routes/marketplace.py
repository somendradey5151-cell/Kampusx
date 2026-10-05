from flask import current_app, render_template, request, redirect, url_for, flash, send_from_directory

from werkzeug.utils import secure_filename

import os
from datetime import datetime, timedelta, timezone

from extensions import db
from models import User, MarketplaceItem, Notification
from auth import get_current_user, login_required


def can_manage_marketplace_item(item, user):

    if not user:
        return False

    if user.is_admin:
        return True

    return item.user_id is not None and item.user_id == user.id

def buy_sell():

    if request.method == "POST":

        current_user = get_current_user()

        try:

            price = float(
                request.form["price"]
            )

        except ValueError:

            return (
                "Invalid price.",
                400
            )

        item = MarketplaceItem(
            item_name=request.form["item_name"],
            category=request.form["category"],
            price=price,
            description=request.form["description"],
            condition=request.form["condition"],
            location=request.form["location"],
            contact=request.form["contact"],
            date=request.form["date"],
            status="AVAILABLE",
            user_id=(
                current_user.id
                if current_user
                else None
            )
        )

        db.session.add(item)
        db.session.commit()

        photo = request.files.get(
            "photo"
        )

        if photo and photo.filename:

            extension = os.path.splitext(
                photo.filename
            )[1].lower().replace(
                ".",
                ""
            )

            if extension not in current_app.config[
                "ALLOWED_IMAGE_EXTENSIONS"
            ]:

                db.session.delete(item)
                db.session.commit()

                return (
                    "Only JPG, JPEG, PNG and WEBP images are allowed.",
                    400
                )

            os.makedirs(
                current_app.config[
                    "MARKETPLACE_UPLOAD_FOLDER"
                ],
                exist_ok=True
            )

            safe_name = secure_filename(
                photo.filename
            )

            filename = (
                f"marketplace_{item.id}_"
                f"{safe_name}"
            )

            photo.save(
                os.path.join(
                    current_app.config[
                        "MARKETPLACE_UPLOAD_FOLDER"
                    ],
                    filename
                )
            )

            item.photo = filename

            db.session.commit()

        return redirect(
            url_for("buy_sell")
        )

    search = request.args.get(
        "search",
        ""
    ).strip()

    category = request.args.get(
        "category",
        "ALL"
    )

    status = request.args.get(
        "status",
        "ALL"
    )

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

    if category != "ALL":

        query = query.filter(
            MarketplaceItem.category == category
        )

    if status != "ALL":

        query = query.filter(
            MarketplaceItem.status == status
        )

    items = query.order_by(
        MarketplaceItem.id.desc()
    ).all()

    return render_template(
        "buy_sell.html",
        items=items,
        search=search,
        category=category,
        status=status
    )

def marketplace_details(item_id):

    item = MarketplaceItem.query.get_or_404(
        item_id
    )

    owner = None

    if item.user_id:

        owner = db.session.get(
            User,
            item.user_id
        )

    return render_template(
        "marketplace_details.html",
        item=item,
        owner=owner
    )

def contact_seller(item_id):

    item = MarketplaceItem.query.get_or_404(
        item_id
    )

    current_user = get_current_user()

    if not item.user_id:

        flash(
            "This older listing does not have a linked account.",
            "warning"
        )

        return redirect(
            url_for(
                "marketplace_details",
                item_id=item.id
            )
        )

    if item.user_id == current_user.id:

        flash(
            "This is your own listing.",
            "warning"
        )

        return redirect(
            url_for(
                "marketplace_details",
                item_id=item.id
            )
        )

    message = request.form.get(
        "message",
        ""
    ).strip()

    if not message:

        message = (
            f"{current_user.name} is interested "
            f"in your marketplace item: "
            f"{item.item_name}"
        )

    notification = Notification(
        user_id=item.user_id,
        sender_id=current_user.id,
        notification_type="MARKETPLACE_CONTACT",
        message=message,
        link=url_for(
            "marketplace_details",
            item_id=item.id
        )
    )

    db.session.add(
        notification
    )

    db.session.commit()

    flash(
        "Your message has been sent to the seller.",
        "success"
    )

    return redirect(
        url_for(
            "marketplace_details",
            item_id=item.id
        )
    )

def edit_marketplace(item_id):

    item = MarketplaceItem.query.get_or_404(
        item_id
    )

    current_user = get_current_user()

    if not can_manage_marketplace_item(
        item,
        current_user
    ):

        flash(
            "You can only edit your own listing.",
            "danger"
        )

        return redirect(
            url_for("buy_sell")
        )

    if request.method == "POST":

        try:

            item.price = float(
                request.form["price"]
            )

        except ValueError:

            return (
                "Invalid price.",
                400
            )

        item.item_name = request.form[
            "item_name"
        ]

        item.category = request.form[
            "category"
        ]

        item.description = request.form[
            "description"
        ]

        item.condition = request.form[
            "condition"
        ]

        item.location = request.form[
            "location"
        ]

        item.contact = request.form[
            "contact"
        ]

        item.date = request.form[
            "date"
        ]

        photo = request.files.get(
            "photo"
        )

        if photo and photo.filename:

            extension = os.path.splitext(
                photo.filename
            )[1].lower().replace(
                ".",
                ""
            )

            if extension not in current_app.config[
                "ALLOWED_IMAGE_EXTENSIONS"
            ]:

                return (
                    "Only JPG, JPEG, PNG and WEBP images are allowed.",
                    400
                )

            os.makedirs(
                current_app.config[
                    "MARKETPLACE_UPLOAD_FOLDER"
                ],
                exist_ok=True
            )

            old_photo = item.photo

            safe_name = secure_filename(
                photo.filename
            )

            filename = (
                f"marketplace_{item.id}_"
                f"{safe_name}"
            )

            photo.save(
                os.path.join(
                    current_app.config[
                        "MARKETPLACE_UPLOAD_FOLDER"
                    ],
                    filename
                )
            )

            item.photo = filename

            if old_photo:

                old_path = os.path.join(
                    current_app.config[
                        "MARKETPLACE_UPLOAD_FOLDER"
                    ],
                    old_photo
                )

                if os.path.exists(old_path):
                    os.remove(old_path)

        db.session.commit()

        return redirect(
            url_for("buy_sell")
        )

    return render_template(
        "edit_marketplace.html",
        item=item
    )

def delete_marketplace(item_id):

    item = MarketplaceItem.query.get_or_404(
        item_id
    )

    current_user = get_current_user()

    if not can_manage_marketplace_item(
        item,
        current_user
    ):

        flash(
            "You can only delete your own listing.",
            "danger"
        )

        return redirect(
            url_for("buy_sell")
        )

    if item.photo:

        photo_path = os.path.join(
            current_app.config[
                "MARKETPLACE_UPLOAD_FOLDER"
            ],
            item.photo
        )

        if os.path.exists(photo_path):
            os.remove(photo_path)

    db.session.delete(item)
    db.session.commit()

    return redirect(
        url_for("buy_sell")
    )

def mark_sold(item_id):

    item = MarketplaceItem.query.get_or_404(
        item_id
    )

    current_user = get_current_user()

    if not can_manage_marketplace_item(
        item,
        current_user
    ):

        flash(
            "You can only update your own listing.",
            "danger"
        )

        return redirect(
            url_for("buy_sell")
        )

    item.status = "SOLD"

    db.session.commit()

    return redirect(
        url_for("buy_sell")
    )

def marketplace_image(filename):

    return send_from_directory(
        current_app.config[
            "MARKETPLACE_UPLOAD_FOLDER"
        ],
        filename
    )

def cleanup_expired_marketplace():

    today = datetime.now(timezone.utc).date()

    items = MarketplaceItem.query.all()

    deleted_count = 0

    for item in items:

        try:
            item_date = datetime.strptime(
                item.date,
                "%Y-%m-%d"
            ).date()

        except (TypeError, ValueError):
            # Ignore invalid date values safely.
            continue

        # Keep Buy & Sell posts for 90 days.
        delete_after = item_date + timedelta(days=90)

        if today >= delete_after:

            # ---------------------------------------------
            # Delete uploaded marketplace photo
            # ---------------------------------------------

            if item.photo:

                photo_file = os.path.join(
                    current_app.config["MARKETPLACE_UPLOAD_FOLDER"],
                    item.photo
                )

                if os.path.exists(photo_file):

                    try:
                        os.remove(photo_file)

                    except OSError:
                        pass

            # ---------------------------------------------
            # Delete Buy & Sell database record
            # ---------------------------------------------

            db.session.delete(item)

            deleted_count += 1

    if deleted_count > 0:

        db.session.commit()

        print(
            f"KampusX cleanup: deleted "
            f"{deleted_count} expired Buy & Sell item(s)."
        )

def register_marketplace_routes(app):

    app.add_url_rule(
        "/buy-sell",
        endpoint="buy_sell",
        view_func=login_required(buy_sell),
        methods=["GET", "POST"]
    )

    app.add_url_rule(
        "/marketplace/<int:item_id>",
        endpoint="marketplace_details",
        view_func=marketplace_details,
        methods=["GET"]
    )

    app.add_url_rule(
        "/marketplace/<int:item_id>/contact",
        endpoint="contact_seller",
        view_func=login_required(contact_seller),
        methods=["POST"]
    )

    app.add_url_rule(
        "/edit-marketplace/<int:item_id>",
        endpoint="edit_marketplace",
        view_func=login_required(edit_marketplace),
        methods=["GET", "POST"]
    )

    app.add_url_rule(
        "/delete-marketplace/<int:item_id>",
        endpoint="delete_marketplace",
        view_func=login_required(delete_marketplace),
        methods=["POST"]
    )

    app.add_url_rule(
        "/mark-sold/<int:item_id>",
        endpoint="mark_sold",
        view_func=login_required(mark_sold),
        methods=["POST"]
    )

    app.add_url_rule(
        "/marketplace-image/<path:filename>",
        endpoint="marketplace_image",
        view_func=marketplace_image,
        methods=["GET"]
    )
