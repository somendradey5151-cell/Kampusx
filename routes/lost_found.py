from flask import current_app, render_template, request, redirect, url_for, flash

from werkzeug.utils import secure_filename

import os
from datetime import datetime, timedelta, timezone

from extensions import db
from models import User, LostFoundItem, Notification
from auth import get_current_user, login_required


def lost_found():

    if request.method == "POST":

        current_user = get_current_user()

        if not current_user:
            return redirect(
                url_for("login")
            )

        item = LostFoundItem(
            item_type=request.form["item_type"],
            item_name=request.form["item_name"],
            description=request.form["description"],
            location=request.form["location"],
            date=request.form["date"],
            contact=request.form["contact"],
            status="ACTIVE",
            user_id=current_user.id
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
                    "LOST_FOUND_UPLOAD_FOLDER"
                ],
                exist_ok=True
            )

            safe_name = secure_filename(
                photo.filename
            )

            filename = (
                f"lost_found_{item.id}_"
                f"{safe_name}"
            )

            photo.save(
                os.path.join(
                    current_app.config[
                        "LOST_FOUND_UPLOAD_FOLDER"
                    ],
                    filename
                )
            )

            item.photo = filename

            db.session.commit()

        return redirect(
            url_for("lost_found")
        )

    search = request.args.get(
        "search",
        ""
    ).strip()

    item_type = request.args.get(
        "type",
        "ALL"
    )

    query = LostFoundItem.query

    if search:

        query = query.filter(
            db.or_(
                LostFoundItem.item_name.ilike(
                    f"%{search}%"
                ),
                LostFoundItem.location.ilike(
                    f"%{search}%"
                ),
                LostFoundItem.description.ilike(
                    f"%{search}%"
                )
            )
        )

    if item_type != "ALL":

        query = query.filter(
            LostFoundItem.item_type == item_type
        )

    items = query.order_by(
        LostFoundItem.id.desc()
    ).all()

    return render_template(
        "lost_found.html",
        items=items,
        search=search,
        item_type=item_type
    )

def lost_found_details(item_id):

    item = LostFoundItem.query.get_or_404(
        item_id
    )

    owner = None

    if item.user_id:

        owner = db.session.get(
            User,
            item.user_id
        )

    return render_template(
        "lost_found_details.html",
        item=item,
        owner=owner
    )

def edit_item(item_id):

    item = LostFoundItem.query.get_or_404(
        item_id
    )

    current_user = get_current_user()

    # -----------------------------------------------------
    # OWNERSHIP CHECK
    # -----------------------------------------------------
    # Admin can manage any post.
    # Normal students can manage only their own posts.
    # Old/unlinked posts with no user_id cannot be edited
    # by normal students.
    # -----------------------------------------------------

    if not current_user.is_admin:

        if (
            item.user_id is None
            or item.user_id != current_user.id
        ):

            flash(
                "You can only edit your own post.",
                "danger"
            )

            return redirect(
                url_for("lost_found")
            )

    # -----------------------------------------------------
    # UPDATE POST
    # -----------------------------------------------------

    if request.method == "POST":

        item.item_name = request.form[
            "item_name"
        ]

        item.item_type = request.form[
            "item_type"
        ]

        item.description = request.form[
            "description"
        ]

        item.location = request.form[
            "location"
        ]

        item.date = request.form[
            "date"
        ]

        item.contact = request.form[
            "contact"
        ]

        # -------------------------------------------------
        # OPTIONAL PHOTO REPLACEMENT
        # -------------------------------------------------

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
                    "LOST_FOUND_UPLOAD_FOLDER"
                ],
                exist_ok=True
            )

            old_photo = item.photo

            safe_name = secure_filename(
                photo.filename
            )

            filename = (
                f"lost_found_{item.id}_"
                f"{safe_name}"
            )

            photo.save(
                os.path.join(
                    current_app.config[
                        "LOST_FOUND_UPLOAD_FOLDER"
                    ],
                    filename
                )
            )

            item.photo = filename

            # Delete the previous photo after
            # successfully saving the new one.
            if old_photo:

                old_path = os.path.join(
                    current_app.config[
                        "LOST_FOUND_UPLOAD_FOLDER"
                    ],
                    old_photo
                )

                if os.path.exists(old_path):
                    os.remove(old_path)

        db.session.commit()

        flash(
            "Lost & Found post updated successfully.",
            "success"
        )

        return redirect(
            url_for("lost_found")
        )

    return render_template(
        "edit_item.html",
        item=item
    )

def delete_item(item_id):

    item = LostFoundItem.query.get_or_404(
        item_id
    )

    current_user = get_current_user()

    # -----------------------------------------------------
    # OWNERSHIP CHECK
    # -----------------------------------------------------
    # Admin can delete any post.
    # Normal students can delete only their own posts.
    # Old/unlinked posts cannot be deleted by students.
    # -----------------------------------------------------

    if not current_user.is_admin:

        if (
            item.user_id is None
            or item.user_id != current_user.id
        ):

            flash(
                "You can only delete your own post.",
                "danger"
            )

            return redirect(
                url_for("lost_found")
            )

    # -----------------------------------------------------
    # DELETE PHOTO
    # -----------------------------------------------------

    if item.photo:

        photo_path = os.path.join(
            current_app.config[
                "LOST_FOUND_UPLOAD_FOLDER"
            ],
            item.photo
        )

        if os.path.exists(photo_path):

            os.remove(
                photo_path
            )

    # -----------------------------------------------------
    # DELETE DATABASE RECORD
    # -----------------------------------------------------

    db.session.delete(
        item
    )

    db.session.commit()

    flash(
        "Lost & Found post deleted successfully.",
        "success"
    )

    return redirect(
        url_for("lost_found")
    )

def contact_lost_found(item_id):

    item = LostFoundItem.query.get_or_404(
        item_id
    )

    current_user = get_current_user()

    if not item.user_id:

        flash(
            "This older post does not have a linked account.",
            "warning"
        )

        return redirect(
            url_for(
                "lost_found_details",
                item_id=item.id
            )
        )

    if item.user_id == current_user.id:

        flash(
            "This is your own post.",
            "warning"
        )

        return redirect(
            url_for(
                "lost_found_details",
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
            f"in your Lost & Found post: "
            f"{item.item_name}"
        )

    notification = Notification(
        user_id=item.user_id,
        sender_id=current_user.id,
        notification_type="LOST_FOUND_CONTACT",
        message=message,
        link=url_for(
            "lost_found_details",
            item_id=item.id
        )
    )

    db.session.add(notification)
    db.session.commit()

    flash(
        "Your message has been sent to the post owner.",
        "success"
    )

    return redirect(
        url_for(
            "lost_found_details",
            item_id=item.id
        )
    )

def cleanup_expired_lost_found():

    today = datetime.now(timezone.utc).date()

    items = LostFoundItem.query.all()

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

        # Keep Lost & Found posts for 90 days.
        delete_after = item_date + timedelta(days=90)

        if today >= delete_after:

            # ---------------------------------------------
            # Delete uploaded photo
            # ---------------------------------------------

            if item.photo:

                photo_file = os.path.join(
                    current_app.config["LOST_FOUND_UPLOAD_FOLDER"],
                    item.photo
                )

                if os.path.exists(photo_file):

                    try:
                        os.remove(photo_file)

                    except OSError:
                        pass

            # ---------------------------------------------
            # Delete Lost & Found database record
            # ---------------------------------------------

            db.session.delete(item)

            deleted_count += 1

    if deleted_count > 0:

        db.session.commit()

        print(
            f"KampusX cleanup: deleted "
            f"{deleted_count} expired Lost & Found item(s)."
        )


def register_lost_found_routes(app):

    app.add_url_rule(
        "/lost-found",
        endpoint="lost_found",
        view_func=lost_found,
        methods=["GET", "POST"]
    )

    app.add_url_rule(
        "/lost-found/<int:item_id>",
        endpoint="lost_found_details",
        view_func=lost_found_details,
        methods=["GET"]
    )

    app.add_url_rule(
        "/edit-item/<int:item_id>",
        endpoint="edit_item",
        view_func=login_required(edit_item),
        methods=["GET", "POST"]
    )

    app.add_url_rule(
        "/delete-item/<int:item_id>",
        endpoint="delete_item",
        view_func=login_required(delete_item),
        methods=["POST"]
    )

    app.add_url_rule(
        "/lost-found/<int:item_id>/contact",
        endpoint="contact_lost_found",
        view_func=login_required(contact_lost_found),
        methods=["POST"]
    )


