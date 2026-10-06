from flask import jsonify, current_app
from functools import wraps
import os

from extensions import db, csrf

from models import (
    User,
    LostFoundItem,
    Society,
    SocietyApplication,
    MarketplaceItem,
    Event,
    EventProgram,
    EventRegistration
)

from api.auth import api_login_required


def admin_api_required(view):

    @wraps(view)
    @api_login_required
    def wrapped(user, *args, **kwargs):

        if not user.is_admin:

            return jsonify({
                "success": False,
                "error": (
                    "Administrator access required."
                )
            }), 403

        return view(
            user,
            *args,
            **kwargs
        )

    return wrapped


def register_admin_api_routes(app):

    @app.get("/api/admin/dashboard")
    @admin_api_required
    def api_admin_dashboard(user):

        return jsonify({
            "success": True,
            "counts": {
                "users":
                    User.query.count(),

                "marketplace":
                    MarketplaceItem.query.count(),

                "lost_found":
                    LostFoundItem.query.count(),

                "societies":
                    Society.query.count(),

                "events":
                    Event.query.count(),

                "applications":
                    SocietyApplication.query.count(),

                "registrations":
                    EventRegistration.query.count()
            }
        })


    @app.get("/api/admin/users")
    @admin_api_required
    def api_admin_users(user):

        users = User.query.order_by(
            User.id.desc()
        ).all()

        return jsonify({
            "success": True,
            "count": len(users),
            "users": [
                {
                    "id": item.id,
                    "name": item.name,
                    "email": item.email,
                    "roll_number": item.roll_number,
                    "course": item.course,
                    "phone": item.phone,
                    "is_admin":
                        bool(item.is_admin),
                    "email_verified":
                        bool(item.email_verified),
                    "created_at": (
                        item.created_at.isoformat()
                        if item.created_at
                        else None
                    )
                }
                for item in users
            ]
        })


    @app.get("/api/admin/marketplace")
    @admin_api_required
    def api_admin_marketplace(user):

        items = MarketplaceItem.query.order_by(
            MarketplaceItem.id.desc()
        ).all()

        return jsonify({
            "success": True,
            "count": len(items),
            "items": [
                {
                    "id": item.id,
                    "item_name": item.item_name,
                    "category": item.category,
                    "price": item.price,
                    "status": item.status,
                    "user_id": item.user_id,
                    "photo": item.photo
                }
                for item in items
            ]
        })


    @app.get("/api/admin/lost-found")
    @admin_api_required
    def api_admin_lost_found(user):

        items = LostFoundItem.query.order_by(
            LostFoundItem.id.desc()
        ).all()

        return jsonify({
            "success": True,
            "count": len(items),
            "items": [
                {
                    "id": item.id,
                    "item_type": item.item_type,
                    "item_name": item.item_name,
                    "location": item.location,
                    "date": item.date,
                    "status": item.status,
                    "user_id": item.user_id,
                    "photo": item.photo
                }
                for item in items
            ]
        })


    @app.get("/api/admin/societies")
    @admin_api_required
    def api_admin_societies(user):

        societies = Society.query.order_by(
            Society.id.desc()
        ).all()

        return jsonify({
            "success": True,
            "count": len(societies),
            "societies": [
                {
                    "id": item.id,
                    "name": item.name,
                    "category": item.category,
                    "recruitment_status":
                        item.recruitment_status,
                    "deadline": item.deadline,
                    "user_id": item.user_id
                }
                for item in societies
            ]
        })


    @app.get("/api/admin/events")
    @admin_api_required
    def api_admin_events(user):

        events = Event.query.order_by(
            Event.id.desc()
        ).all()

        return jsonify({
            "success": True,
            "count": len(events),
            "events": [
                {
                    "id": item.id,
                    "name": item.name,
                    "status": item.status,
                    "start_date": item.start_date,
                    "end_date": item.end_date,
                    "organizer_name":
                        item.organizer_name,
                    "society_id":
                        item.society_id,
                    "user_id":
                        item.user_id
                }
                for item in events
            ]
        })


    @app.get("/api/admin/applications")
    @admin_api_required
    def api_admin_applications(user):

        applications = (
            SocietyApplication.query
            .order_by(
                SocietyApplication.id.desc()
            )
            .all()
        )

        return jsonify({
            "success": True,
            "count": len(applications),
            "applications": [
                {
                    "id": item.id,
                    "society_id":
                        item.society_id,
                    "user_id":
                        item.user_id,
                    "name": item.name,
                    "email": item.email,
                    "role": item.role,
                    "status": item.status,
                    "resume_uploaded":
                        bool(
                            item.resume_filename
                        )
                }
                for item in applications
            ]
        })


    @app.get("/api/admin/registrations")
    @admin_api_required
    def api_admin_registrations(user):

        registrations = (
            EventRegistration.query
            .order_by(
                EventRegistration.id.desc()
            )
            .all()
        )

        return jsonify({
            "success": True,
            "count": len(registrations),
            "registrations": [
                {
                    "id": item.id,
                    "event_id": item.event_id,
                    "user_id": item.user_id,
                    "status": item.status,
                    "created_at": (
                        item.created_at.isoformat()
                        if item.created_at
                        else None
                    )
                }
                for item in registrations
            ]
        })


    @app.delete(
        "/api/admin/users/<int:user_id>"
    )
    @csrf.exempt
    @admin_api_required
    def api_admin_delete_user(
        user,
        user_id
    ):

        target = User.query.get(user_id)

        if target is None:

            return jsonify({
                "success": False,
                "error": "User not found."
            }), 404

        if target.id == user.id:

            return jsonify({
                "success": False,
                "error": (
                    "You cannot delete your own "
                    "admin account."
                )
            }), 400

        try:

            db.session.delete(target)
            db.session.commit()

        except Exception:

            db.session.rollback()

            return jsonify({
                "success": False,
                "error": (
                    "Unable to delete user. "
                    "The account may still be "
                    "referenced by other records."
                )
            }), 409

        return jsonify({
            "success": True,
            "message": "User deleted successfully."
        })


    @app.delete(
        "/api/admin/marketplace/<int:item_id>"
    )
    @csrf.exempt
    @admin_api_required
    def api_admin_delete_marketplace(
        user,
        item_id
    ):

        item = MarketplaceItem.query.get(
            item_id
        )

        if item is None:

            return jsonify({
                "success": False,
                "error":
                    "Marketplace item not found."
            }), 404

        if item.photo:

            path = os.path.join(
                current_app.config[
                    "MARKETPLACE_UPLOAD_FOLDER"
                ],
                item.photo
            )

            if os.path.exists(path):

                try:
                    os.remove(path)
                except OSError:
                    pass

        try:

            db.session.delete(item)
            db.session.commit()

        except Exception:

            db.session.rollback()

            return jsonify({
                "success": False,
                "error":
                    "Unable to delete marketplace item."
            }), 500

        return jsonify({
            "success": True,
            "message":
                "Marketplace item deleted successfully."
        })


    @app.delete(
        "/api/admin/lost-found/<int:item_id>"
    )
    @csrf.exempt
    @admin_api_required
    def api_admin_delete_lost_found(
        user,
        item_id
    ):

        item = LostFoundItem.query.get(
            item_id
        )

        if item is None:

            return jsonify({
                "success": False,
                "error":
                    "Lost & Found item not found."
            }), 404

        if item.photo:

            path = os.path.join(
                current_app.config[
                    "LOST_FOUND_UPLOAD_FOLDER"
                ],
                item.photo
            )

            if os.path.exists(path):

                try:
                    os.remove(path)
                except OSError:
                    pass

        try:

            db.session.delete(item)
            db.session.commit()

        except Exception:

            db.session.rollback()

            return jsonify({
                "success": False,
                "error":
                    "Unable to delete Lost & Found item."
            }), 500

        return jsonify({
            "success": True,
            "message":
                "Lost & Found item deleted successfully."
        })


    @app.delete(
        "/api/admin/societies/<int:society_id>"
    )
    @csrf.exempt
    @admin_api_required
    def api_admin_delete_society(
        user,
        society_id
    ):

        society = Society.query.get(
            society_id
        )

        if society is None:

            return jsonify({
                "success": False,
                "error":
                    "Society not found."
            }), 404

        if society.logo_filename:

            path = os.path.join(
                current_app.config[
                    "SOCIETY_UPLOAD_FOLDER"
                ],
                society.logo_filename
            )

            if os.path.exists(path):

                try:
                    os.remove(path)
                except OSError:
                    pass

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

        try:

            db.session.delete(society)
            db.session.commit()

        except Exception:

            db.session.rollback()

            return jsonify({
                "success": False,
                "error":
                    "Unable to delete society."
            }), 500

        return jsonify({
            "success": True,
            "message":
                "Society deleted successfully."
        })


    @app.delete(
        "/api/admin/events/<int:event_id>"
    )
    @csrf.exempt
    @admin_api_required
    def api_admin_delete_event(
        user,
        event_id
    ):

        event = Event.query.get(
            event_id
        )

        if event is None:

            return jsonify({
                "success": False,
                "error":
                    "Event not found."
            }), 404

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

        try:

            db.session.delete(event)
            db.session.commit()

        except Exception:

            db.session.rollback()

            return jsonify({
                "success": False,
                "error":
                    "Unable to delete event."
            }), 500

        return jsonify({
            "success": True,
            "message":
                "Event deleted successfully."
        })


    @app.delete(
        "/api/admin/applications/<int:application_id>"
    )
    @csrf.exempt
    @admin_api_required
    def api_admin_delete_application(
        user,
        application_id
    ):

        application = (
            SocietyApplication.query.get(
                application_id
            )
        )

        if application is None:

            return jsonify({
                "success": False,
                "error":
                    "Society application not found."
            }), 404

        if application.resume_filename:

            path = os.path.join(
                current_app.config[
                    "UPLOAD_FOLDER"
                ],
                application.resume_filename
            )

            if os.path.exists(path):

                try:
                    os.remove(path)
                except OSError:
                    pass

        try:

            db.session.delete(application)
            db.session.commit()

        except Exception:

            db.session.rollback()

            return jsonify({
                "success": False,
                "error":
                    "Unable to delete society application."
            }), 500

        return jsonify({
            "success": True,
            "message":
                "Society application deleted successfully."
        })


    @app.delete(
        "/api/admin/registrations/<int:registration_id>"
    )
    @csrf.exempt
    @admin_api_required
    def api_admin_delete_registration(
        user,
        registration_id
    ):

        registration = (
            EventRegistration.query.get(
                registration_id
            )
        )

        if registration is None:

            return jsonify({
                "success": False,
                "error":
                    "Event registration not found."
            }), 404

        try:

            db.session.delete(registration)
            db.session.commit()

        except Exception:

            db.session.rollback()

            return jsonify({
                "success": False,
                "error":
                    "Unable to delete event registration."
            }), 500

        return jsonify({
            "success": True,
            "message":
                "Event registration removed successfully."
        })