from flask import current_app, render_template, redirect, url_for, flash
import os

from models import (
    User, LostFoundItem, Society, SocietyApplication,
    MarketplaceItem, Event, EventProgram, EventRegistration
)
from extensions import db
from auth import get_current_user, admin_required


def admin():

    users_count = User.query.count()

    marketplace_count = MarketplaceItem.query.count()

    lost_found_count = LostFoundItem.query.count()

    society_count = Society.query.count()

    event_count = Event.query.count()

    application_count = SocietyApplication.query.count()

    registration_count = EventRegistration.query.count()

    users = User.query.order_by(
        User.id.desc()
    ).all()

    marketplace_items = MarketplaceItem.query.order_by(
        MarketplaceItem.id.desc()
    ).all()

    lost_items = LostFoundItem.query.order_by(
        LostFoundItem.id.desc()
    ).all()

    societies = Society.query.order_by(
        Society.id.desc()
    ).all()

    events_list = Event.query.order_by(
        Event.id.desc()
    ).all()

    applications = SocietyApplication.query.order_by(
        SocietyApplication.id.desc()
    ).all()

    registrations = EventRegistration.query.order_by(
        EventRegistration.id.desc()
    ).all()

    return render_template(
        "admin.html",
        users=users,
        marketplace_items=marketplace_items,
        lost_items=lost_items,
        societies=societies,
        events=events_list,
        applications=applications,
        registrations=registrations,
        users_count=users_count,
        marketplace_count=marketplace_count,
        lost_found_count=lost_found_count,
        society_count=society_count,
        event_count=event_count,
        application_count=application_count,
        registration_count=registration_count
    )

def admin_delete_user(user_id):

    user = User.query.get_or_404(
        user_id
    )

    current_user = get_current_user()

    if user.id == current_user.id:

        flash(
            "You cannot delete your own admin account.",
            "danger"
        )

        return redirect(
            url_for("admin")
        )

    db.session.delete(
        user
    )

    db.session.commit()

    flash(
        "User deleted.",
        "success"
    )

    return redirect(
        url_for("admin")
    )

def admin_delete_marketplace(item_id):

    item = MarketplaceItem.query.get_or_404(
        item_id
    )

    if item.photo:

        path = os.path.join(
            current_app.config[
                "MARKETPLACE_UPLOAD_FOLDER"
            ],
            item.photo
        )

        if os.path.exists(path):
            os.remove(path)

    db.session.delete(
        item
    )

    db.session.commit()

    return redirect(
        url_for("admin")
    )

def admin_delete_lost_found(item_id):

    item = LostFoundItem.query.get_or_404(
        item_id
    )

    if item.photo:

        path = os.path.join(
            current_app.config[
                "LOST_FOUND_UPLOAD_FOLDER"
            ],
            item.photo
        )

        if os.path.exists(path):
            os.remove(path)

    db.session.delete(
        item
    )

    db.session.commit()

    return redirect(
        url_for("admin")
    )

def admin_delete_society(society_id):

    society = Society.query.get_or_404(
        society_id
    )

    if society.logo_filename:

        logo_path = os.path.join(
            current_app.config["SOCIETY_UPLOAD_FOLDER"],
            society.logo_filename
        )

        if os.path.exists(logo_path):
            os.remove(logo_path)

    SocietyApplication.query.filter_by(
        society_id=society.id
    ).delete(
        synchronize_session=False
    )

    Event.query.filter_by(
        society_id=society.id
    ).update(
        {"society_id": None},
        synchronize_session=False
    )

    db.session.delete(
        society
    )

    db.session.commit()

    flash(
        "Society deleted.",
        "success"
    )

    return redirect(
        url_for("admin")
    )

def admin_delete_event(event_id):

    event = Event.query.get_or_404(
        event_id
    )

    EventProgram.query.filter_by(
        event_id=event.id
    ).delete(
        synchronize_session=False
    )

    EventRegistration.query.filter_by(
        event_id=event.id
    ).delete(
        synchronize_session=False
    )

    db.session.delete(
        event
    )

    db.session.commit()

    flash(
        "Event deleted.",
        "success"
    )

    return redirect(
        url_for("admin")
    )

def admin_delete_application(application_id):

    application = SocietyApplication.query.get_or_404(
        application_id
    )

    if application.resume_filename:

        resume_path = os.path.join(
            current_app.config["UPLOAD_FOLDER"],
            application.resume_filename
        )

        if os.path.exists(resume_path):
            os.remove(resume_path)

    db.session.delete(
        application
    )

    db.session.commit()

    flash(
        "Society application deleted.",
        "success"
    )

    return redirect(
        url_for("admin")
    )

def admin_delete_registration(registration_id):

    registration = EventRegistration.query.get_or_404(
        registration_id
    )

    db.session.delete(
        registration
    )

    db.session.commit()

    flash(
        "Event registration removed.",
        "success"
    )

    return redirect(
        url_for("admin")
    )


def register_admin_routes(app):

    app.add_url_rule(
        "/admin",
        endpoint="admin",
        view_func=admin_required(admin),
        methods=["GET"]
    )

    app.add_url_rule(
        "/admin/user/<int:user_id>/delete",
        endpoint="admin_delete_user",
        view_func=admin_required(admin_delete_user),
        methods=["POST"]
    )

    app.add_url_rule(
        "/admin/marketplace/<int:item_id>/delete",
        endpoint="admin_delete_marketplace",
        view_func=admin_required(admin_delete_marketplace),
        methods=["POST"]
    )

    app.add_url_rule(
        "/admin/lost-found/<int:item_id>/delete",
        endpoint="admin_delete_lost_found",
        view_func=admin_required(admin_delete_lost_found),
        methods=["POST"]
    )

    app.add_url_rule(
        "/admin/society/<int:society_id>/delete",
        endpoint="admin_delete_society",
        view_func=admin_required(admin_delete_society),
        methods=["POST"]
    )

    app.add_url_rule(
        "/admin/event/<int:event_id>/delete",
        endpoint="admin_delete_event",
        view_func=admin_required(admin_delete_event),
        methods=["POST"]
    )

    app.add_url_rule(
        "/admin/application/<int:application_id>/delete",
        endpoint="admin_delete_application",
        view_func=admin_required(admin_delete_application),
        methods=["POST"]
    )

    app.add_url_rule(
        "/admin/registration/<int:registration_id>/delete",
        endpoint="admin_delete_registration",
        view_func=admin_required(admin_delete_registration),
        methods=["POST"]
    )
