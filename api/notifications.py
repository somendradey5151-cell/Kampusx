from flask import jsonify

from extensions import db, csrf
from models import Notification, Event, Society
from api.auth import api_login_required


def _notification_payload(notification):

    return {
        "id": notification.id,
        "sender_id": notification.sender_id,
        "notification_type": notification.notification_type,
        "message": notification.message,
        "link": notification.link,
        "is_read": bool(notification.is_read),
        "created_at": (
            notification.created_at.isoformat()
            if notification.created_at
            else None
        )
    }


def register_notification_api_routes(app):

    @app.get("/api/notifications")
    @api_login_required
    def api_notifications(user):

        notifications = (
            Notification.query
            .filter_by(user_id=user.id)
            .order_by(
                Notification.created_at.desc()
            )
            .all()
        )

        upcoming_events = (
            Event.query
            .filter_by(status="UPCOMING")
            .order_by(
                Event.start_date.asc(),
                Event.start_time.asc()
            )
            .all()
        )

        open_recruitments = (
            Society.query
            .filter_by(recruitment_status="OPEN")
            .order_by(
                Society.deadline.asc()
            )
            .all()
        )

        unread_count = Notification.query.filter_by(
            user_id=user.id,
            is_read=False
        ).count()

        return jsonify({
            "success": True,
            "unread_count": unread_count,

            "notifications": [
                _notification_payload(item)
                for item in notifications
            ],

            "upcoming_events": [
                {
                    "id": event.id,
                    "name": event.name,
                    "status": event.status,
                    "start_date": event.start_date,
                    "start_time": event.start_time,
                    "venue": event.venue
                }
                for event in upcoming_events
            ],

            "open_recruitments": [
                {
                    "id": society.id,
                    "name": society.name,
                    "recruitment_status":
                        society.recruitment_status,
                    "deadline": society.deadline
                }
                for society in open_recruitments
            ]
        })


    @app.post(
        "/api/notifications/<int:notification_id>/read"
    )
    @csrf.exempt
    @api_login_required
    def api_mark_notification_read(
        user,
        notification_id
    ):

        notification = (
            Notification.query
            .filter_by(
                id=notification_id,
                user_id=user.id
            )
            .first()
        )

        if notification is None:

            return jsonify({
                "success": False,
                "error": "Notification not found."
            }), 404

        notification.is_read = True
        db.session.commit()

        return jsonify({
            "success": True,
            "message": (
                "Notification marked as read."
            ),
            "notification":
                _notification_payload(notification)
        })


    @app.post("/api/notifications/read-all")
    @csrf.exempt
    @api_login_required
    def api_mark_all_notifications_read(user):

        updated = (
            Notification.query
            .filter_by(
                user_id=user.id,
                is_read=False
            )
            .update(
                {"is_read": True},
                synchronize_session=False
            )
        )

        db.session.commit()

        return jsonify({
            "success": True,
            "message": (
                "All notifications marked as read."
            ),
            "updated_count": updated
        })