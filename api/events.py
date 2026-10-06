from flask import jsonify

from extensions import db, csrf
from models import (
    Event,
    EventProgram,
    EventRegistration
)

from api.auth import api_login_required


def _program_payload(program):
    return {
        "id": program.id,
        "event_id": program.event_id,
        "day_number": program.day_number,
        "program_date": program.program_date,
        "title": program.title,
        "program_type": program.program_type,
        "description": program.description,
        "start_time": program.start_time,
        "end_time": program.end_time,
        "venue": program.venue,
        "guest_name": program.guest_name,
        "guest_designation": program.guest_designation,
        "registration_required": bool(
            program.registration_required
        ),
        "registration_link": program.registration_link,
        "registration_deadline": program.registration_deadline
    }


def _event_payload(event, current_user=None):
    programs = (
        EventProgram.query
        .filter_by(event_id=event.id)
        .order_by(
            EventProgram.day_number.asc(),
            EventProgram.program_date.asc(),
            EventProgram.start_time.asc()
        )
        .all()
    )

    registration_count = (
        EventRegistration.query
        .filter_by(event_id=event.id)
        .count()
    )

    already_registered = False

    if current_user:
        already_registered = (
            EventRegistration.query.filter_by(
                event_id=event.id,
                user_id=current_user.id
            ).first()
            is not None
        )

    return {
        "id": event.id,
        "name": event.name,
        "description": event.description,
        "category": event.category,
        "organizer_type": event.organizer_type,
        "society_id": event.society_id,
        "organizer_name": event.organizer_name,
        "fest_name": event.fest_name,
        "day": event.day,
        "program_type": event.program_type,

        "start_date": event.start_date,
        "end_date": event.end_date,
        "start_time": event.start_time,
        "end_time": event.end_time,

        "venue": event.venue,
        "location_details": event.location_details,

        "guest_name": event.guest_name,
        "guest_designation": event.guest_designation,
        "faculty_coordinator": event.faculty_coordinator,

        "registration_required": bool(
            event.registration_required
        ),
        "registration_link": event.registration_link,
        "registration_deadline": event.registration_deadline,

        "contact": event.contact,
        "status": event.status,
        "duration_days": event.duration_days,

        "unregistered_society": bool(
            event.unregistered_society
        ),
        "event_society_name": event.event_society_name,

        "leader_name": event.leader_name,
        "leader_roll": event.leader_roll,
        "leader_email": event.leader_email,
        "leader_phone": event.leader_phone,

        "prize_pool": event.prize_pool,
        "team_size": event.team_size,
        "hackathon_mode": event.hackathon_mode,
        "rules_link": event.rules_link,

        "payment_method": event.payment_method,
        "payment_link": event.payment_link,
        "payment_scanner_filename": (
            event.payment_scanner_filename
        ),

        "user_id": event.user_id,

        "registration_count": registration_count,
        "already_registered": already_registered,

        "programs": [
            _program_payload(program)
            for program in programs
        ]
    }


def register_event_api_routes(app):

    @app.get("/api/events")
    def api_events():

        events = (
            Event.query
            .order_by(Event.id.desc())
            .all()
        )

        return jsonify({
            "success": True,
            "count": len(events),
            "events": [
                _event_payload(event)
                for event in events
            ]
        }), 200


    @app.get("/api/events/<int:event_id>")
    @api_login_required
    def api_event_details(user, event_id):

        event = Event.query.get(event_id)

        if event is None:
            return jsonify({
                "success": False,
                "error": "Event not found."
            }), 404

        return jsonify({
            "success": True,
            "event": _event_payload(
                event,
                user
            )
        }), 200


    @app.post("/api/events/<int:event_id>/register")
    @csrf.exempt    
    @api_login_required
    def api_register_event(user, event_id):

        event = Event.query.get(event_id)

        if event is None:
            return jsonify({
                "success": False,
                "error": "Event not found."
            }), 404

        existing = (
            EventRegistration.query.filter_by(
                event_id=event.id,
                user_id=user.id
            ).first()
        )

        if existing:
            return jsonify({
                "success": False,
                "error": (
                    "You can register for this event only once. "
                    "You are already registered."
                )
            }), 409

        registration = EventRegistration(
            event_id=event.id,
            user_id=user.id,
            status="REGISTERED"
        )

        db.session.add(registration)

        db.session.commit()

        return jsonify({
            "success": True,
            "message": "Event registration successful.",
            "registration": {
                "id": registration.id,
                "event_id": registration.event_id,
                "user_id": registration.user_id,
                "status": registration.status,
                "created_at": (
                    registration.created_at.isoformat()
                    if registration.created_at
                    else None
                )
            }
        }), 201


    @app.delete("/api/events/<int:event_id>/register")
    @csrf.exempt
    @api_login_required
    def api_cancel_event_registration(user, event_id):

        event = Event.query.get(event_id)

        if event is None:
            return jsonify({
                "success": False,
                "error": "Event not found."
            }), 404

        registration = (
            EventRegistration.query.filter_by(
                event_id=event_id,
                user_id=user.id
            ).first()
        )

        if registration is None:
            return jsonify({
                "success": False,
                "error": "You are not registered for this event."
            }), 404

        db.session.delete(registration)
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "Event registration cancelled."
        }), 200