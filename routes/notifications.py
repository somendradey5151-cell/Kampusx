from flask import render_template, redirect, url_for

from extensions import db
from models import Notification, Event, Society
from auth import get_current_user, login_required


def register_notification_routes(app):

    app.add_url_rule(
        "/notifications",
        endpoint="notifications",
        view_func=login_required(notifications),
        methods=["GET"]
    )

    app.add_url_rule(
        "/notifications/<int:notification_id>/read",
        endpoint="mark_notification_read",
        view_func=login_required(mark_notification_read),
        methods=["POST"]
    )

    app.add_url_rule(
        "/notifications/read-all",
        endpoint="mark_all_notifications_read",
        view_func=login_required(mark_all_notifications_read),
        methods=["POST"]
    )


def notifications():

    current_user = get_current_user()

    personal_notifications = Notification.query.filter_by(
        user_id=current_user.id
    ).order_by(
        Notification.created_at.desc()
    ).all()

    upcoming_events = Event.query.filter_by(
        status="UPCOMING"
    ).order_by(
        Event.start_date.asc(),
        Event.start_time.asc()
    ).all()

    open_recruitments = Society.query.filter_by(
        recruitment_status="OPEN"
    ).order_by(
        Society.deadline.asc()
    ).all()

    return render_template(
        "notifications.html",
        notifications=personal_notifications,
        personal_notifications=personal_notifications,
        upcoming_events=upcoming_events,
        open_recruitments=open_recruitments
    )


def mark_notification_read(notification_id):

    notification = Notification.query.filter_by(
        id=notification_id,
        user_id=get_current_user().id
    ).first_or_404()

    notification.is_read = True
    db.session.commit()

    return redirect(
        url_for("notifications")
    )


def mark_all_notifications_read():

    Notification.query.filter_by(
        user_id=get_current_user().id,
        is_read=False
    ).update(
        {"is_read": True}
    )

    db.session.commit()

    return redirect(
        url_for("notifications")
    )
