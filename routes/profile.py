from flask import (
    render_template,
    request,
    redirect,
    url_for,
    flash
)

from werkzeug.security import generate_password_hash, check_password_hash

from extensions import db
from models import User
from auth import get_current_user, login_required


def register_profile_routes(app):

    app.add_url_rule(
        "/profile",
        endpoint="profile",
        view_func=login_required(profile),
        methods=["GET", "POST"]
    )


def profile():

    user = get_current_user()

    if request.method == "POST":

        user.name = request.form.get(
            "name",
            user.name
        ).strip()

        user.roll_number = request.form.get(
            "roll_number",
            ""
        ).strip() or None

        user.phone = request.form.get(
            "phone",
            ""
        ).strip() or None

        user.course = request.form.get(
            "course",
            ""
        ).strip() or None

        current_password = request.form.get(
            "current_password",
            ""
        )

        new_password = request.form.get(
            "new_password",
            ""
        )

        confirm_password = request.form.get(
            "confirm_password",
            ""
        )

        if current_password or new_password or confirm_password:

            if not check_password_hash(
                user.password_hash,
                current_password
            ):
                flash(
                    "Current password is incorrect.",
                    "danger"
                )
                return redirect(url_for("profile"))

            if len(new_password) < 8:
                flash(
                    "New password must be at least 8 characters.",
                    "danger"
                )
                return redirect(url_for("profile"))

            if new_password != confirm_password:
                flash(
                    "New password and confirmation do not match.",
                    "danger"
                )
                return redirect(url_for("profile"))

            user.password_hash = generate_password_hash(
                new_password
            )

        db.session.commit()

        flash(
            "Profile updated successfully.",
            "success"
        )

        return redirect(
            url_for("profile")
        )

    return render_template(
        "profile.html",
        user=user
    )