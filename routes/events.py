from flask import (
    current_app,
    render_template,
    request,
    redirect,
    url_for,
    send_from_directory,
    flash
)

from werkzeug.utils import secure_filename

from extensions import db
from models import (
    Event,
    EventProgram,
    EventRegistration,
    Society,
    Notification
)

from auth import get_current_user, login_required

import os
import secrets
from datetime import datetime, timedelta, timezone


def allowed_image(filename):

    if not filename or "." not in filename:
        return False

    extension = filename.rsplit(".", 1)[1].lower()

    return extension in current_app.config[
        "ALLOWED_IMAGE_EXTENSIONS"
    ]


def can_manage_society_events(society, current_user):
    # This helper is imported from routes.societies in app.py in the
    # current architecture. The event module imports it lazily below
    # to avoid circular imports during application startup.
    from routes.societies import can_manage_society_events as _can_manage
    return _can_manage(society, current_user)


def register_event_routes(app):

    app.add_url_rule(
        "/events",
        endpoint="events",
        view_func=events,
        methods=["GET", "POST"]
    )

    app.add_url_rule(
        "/event-payment-scanner/<path:filename>",
        endpoint="event_payment_scanner",
        view_func=event_payment_scanner,
        methods=["GET"]
    )

    app.add_url_rule(
        "/event/<int:event_id>",
        endpoint="event_details",
        view_func=event_details,
        methods=["GET"]
    )

    app.add_url_rule(
        "/event/<int:event_id>/register",
        endpoint="register_event",
        view_func=login_required(register_event),
        methods=["POST"]
    )

    app.add_url_rule(
        "/event/<int:event_id>/cancel-registration",
        endpoint="cancel_event_registration",
        view_func=login_required(cancel_event_registration),
        methods=["POST"]
    )


def events():

    if request.method == "POST":

        current_user = get_current_user()

        if not current_user:
            return redirect(
                 url_for("login")
            )

        name = request.form[
            "name"
        ].strip()

        description = request.form[
            "description"
        ].strip()

        category = request.form[
            "category"
        ]

        organizer_type = request.form[
            "organizer_type"
        ]

        start_date = request.form[
            "start_date"
        ]

        end_date = request.form[
            "end_date"
        ]

        start_time = request.form[
            "start_time"
        ]

        end_time = request.form[
            "end_time"
        ]

        venue = request.form[
            "venue"
        ].strip()

        location_details = request.form.get(
            "location_details",
            ""
        ).strip()

        contact = request.form[
            "contact"
        ].strip()

        try:

            duration_days = int(
                request.form.get(
                    "duration_days",
                    "1"
                )
            )

        except ValueError:

            duration_days = 1

        duration_days = max(
            1,
            min(duration_days, 30)
        )

        unregistered_society = (
            organizer_type == "NEW"
        )

        society_id = None

        if not unregistered_society:

            society_value = request.form.get(
                "society_id",
                ""
        ).strip()

        if society_value:

            society_id = int(
                society_value
            )

            society = Society.query.get_or_404(
                society_id
            )

            if not can_manage_society_events(
                society,
                current_user
            ):
                flash(
                    "You are not authorized to create an event for this society.",
                    "danger"
                )

                return redirect(
                    url_for("events")
                )
            
        if unregistered_society:

            event_society_name = request.form.get(
                "new_society_name",
                ""
            ).strip()

            leader_name = request.form.get(
                "leader_name",
                ""
            ).strip()

            leader_roll = request.form.get(
                "leader_roll",
                ""
            ).strip()

            leader_email = request.form.get(
                "leader_email",
                ""
            ).strip()

            leader_phone = request.form.get(
                "leader_phone",
                ""
            ).strip()

            faculty_coordinator = request.form.get(
                "faculty_coordinator",
                ""
            ).strip()

            organizer_name = event_society_name

        else:

            event_society_name = None
            leader_name = None
            leader_roll = None
            leader_email = None
            leader_phone = None
            faculty_coordinator = None

            if society_id:

                society = Society.query.get_or_404(
                    society_id
                )

                organizer_name = society.name

            else:

                organizer_name = request.form.get(
                    "organizer_name",
                    ""
                ).strip()

        fest_name = request.form.get(
            "fest_name",
            ""
        ).strip()

        day = request.form.get(
            "day",
            ""
        ).strip()

        program_type = request.form.get(
            "program_type",
            ""
        ).strip()

        guest_name = request.form.get(
            "guest_name",
            ""
        ).strip()

        guest_designation = request.form.get(
            "guest_designation",
            ""
        ).strip()

        registration_required = (
            request.form.get(
                "registration_required",
                "NO"
            ).upper()
            in {"YES", "TRUE", "1", "ON"}
        )

        registration_link = request.form.get(
            "registration_link",
            ""
        ).strip() or None

        payment_method = request.form.get(
            "payment_method",
            "NONE"
        ).strip().upper()

        if payment_method not in {
            "NONE",
            "GOOGLE_FORM",
            "PAYMENT_SCANNER"
        }:
            payment_method = "NONE"

        payment_link = request.form.get(
            "payment_link",
            ""
        ).strip() or None

        scanner_registration_link = request.form.get(
            "scanner_registration_link",
            ""
        ).strip() or None

        payment_scanner_filename = None

        payment_scanner = request.files.get(
            "payment_scanner"
        )

        if payment_method == "PAYMENT_SCANNER":

            if not payment_scanner or not payment_scanner.filename:
                flash(
                    "Please upload the payment scanner / QR image.",
                    "danger"
                )

                return redirect(
                    url_for("events")
                )

            if not allowed_image(
                payment_scanner.filename
            ):
                flash(
                    "Only JPG, JPEG, PNG and WEBP scanner images are allowed.",
                    "danger"
                )

                return redirect(
                    url_for("events")
                )

            os.makedirs(
                current_app.config["EVENT_PAYMENT_UPLOAD_FOLDER"],
                exist_ok=True
            )

            payment_scanner_filename = (
                f"payment_{secrets.token_hex(8)}_"
                f"{secure_filename(payment_scanner.filename)}"
            )

            payment_scanner.save(
                os.path.join(
                    current_app.config["EVENT_PAYMENT_UPLOAD_FOLDER"],
                    payment_scanner_filename
                )
            )

            # For a scanner-based event, payment_link is only the
            # optional registration Google Form shown after payment.
            payment_link = scanner_registration_link

        elif payment_method == "GOOGLE_FORM":

            if not payment_link:
                flash(
                    "Please provide the Google Form link.",
                    "danger"
                )

                return redirect(
                    url_for("events")
                )

        registration_deadline = request.form.get(
            "registration_deadline",
            ""
        ).strip() or None

        prize_pool = request.form.get(
            "prize_pool",
            ""
        ).strip() or None

        team_size = request.form.get(
            "team_size",
            ""
        ).strip() or None

        hackathon_mode = request.form.get(
            "hackathon_mode",
            ""
        ).strip() or None

        rules_link = request.form.get(
            "rules_link",
            ""
        ).strip() or None

        event = Event(

            name=name,

            description=description,

            category=category,

            organizer_type=organizer_type,

            society_id=society_id,

            organizer_name=organizer_name,

            fest_name=fest_name or None,

            day=day or None,

            program_type=program_type or None,

            start_date=start_date,

            end_date=end_date,

            start_time=start_time,

            end_time=end_time,

            venue=venue,

            location_details=(
                location_details or None
            ),

            guest_name=(
                guest_name or None
            ),

            guest_designation=(
                guest_designation or None
            ),

            registration_required=registration_required,

            registration_link=registration_link,

            registration_deadline=registration_deadline,

            contact=contact,

            status="UPCOMING",

            duration_days=duration_days,

            unregistered_society=(
                unregistered_society
            ),

            event_society_name=(
                event_society_name
            ),

            leader_name=leader_name,

            leader_roll=leader_roll,

            leader_email=leader_email,

            leader_phone=leader_phone,

            faculty_coordinator=(
                faculty_coordinator
            ),

            prize_pool=prize_pool,

            team_size=team_size,

            hackathon_mode=hackathon_mode,

            rules_link=rules_link,

            payment_method=payment_method,

            payment_link=payment_link,

            payment_scanner_filename=payment_scanner_filename,

            user_id=(
                current_user.id
                if current_user
                else None
            )
        )

        db.session.add(
            event
        )

        db.session.flush()

        day_numbers = request.form.getlist(
            "program_day_number[]"
        )

        program_dates = request.form.getlist(
            "program_date[]"
        )

        titles = request.form.getlist(
            "program_title[]"
        )

        program_types = request.form.getlist(
            "program_type_day[]"
        )

        descriptions = request.form.getlist(
            "program_description[]"
        )

        program_start_times = request.form.getlist(
            "program_start_time[]"
        )

        program_end_times = request.form.getlist(
            "program_end_time[]"
        )

        program_venues = request.form.getlist(
            "program_venue[]"
        )

        program_guest_names = request.form.getlist(
            "program_guest_name[]"
        )

        program_guest_designations = request.form.getlist(
            "program_guest_designation[]"
        )

        registration_required_values = (
            request.form.getlist(
                "program_registration_required[]"
            )
        )

        registration_links = request.form.getlist(
            "program_registration_link[]"
        )

        registration_deadlines = request.form.getlist(
            "program_registration_deadline[]"
        )

        number_of_programs = len(
            titles
        )

        for i in range(
            number_of_programs
        ):

            try:

                day_number = int(
                    day_numbers[i]
                )

            except (
                ValueError,
                IndexError
            ):

                day_number = 1

            registration_required = (

                registration_required_values[i].upper()
                == "YES"

                if i < len(
                    registration_required_values
                )

                else False
            )

            program = EventProgram(

                event_id=event.id,

                day_number=day_number,

                program_date=(
                    program_dates[i]
                    if i < len(program_dates)
                    else start_date
                ),

                title=titles[i].strip(),

                program_type=(

                    program_types[i].strip()

                    if i < len(
                        program_types
                    )

                    else "OTHER"
                ),

                description=(

                    descriptions[i].strip()

                    if i < len(
                        descriptions
                    )

                    else ""
                ),

                start_time=(

                    program_start_times[i]

                    if i < len(
                        program_start_times
                    )

                    else start_time
                ),

                end_time=(

                    program_end_times[i]

                    if i < len(
                        program_end_times
                    )

                    else end_time
                ),

                venue=(

                    program_venues[i].strip()

                    if i < len(
                        program_venues
                    )

                    else venue
                ),

                guest_name=(

                    program_guest_names[i].strip()

                    if i < len(
                        program_guest_names
                    )

                    else ""
                ),

                guest_designation=(

                    program_guest_designations[i].strip()

                    if i < len(
                        program_guest_designations
                    )

                    else ""
                ),

                registration_required=(
                    registration_required
                ),

                registration_link=(

                    registration_links[i].strip()

                    if i < len(
                        registration_links
                    )

                    else ""
                ),

                registration_deadline=(

                    registration_deadlines[i]

                    if i < len(
                        registration_deadlines
                    )
                    and registration_deadlines[i]

                    else None
                )
            )

            db.session.add(
                program
            )

        db.session.commit()

        return redirect(
            url_for("events")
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

    query = Event.query

    if search:

        query = query.filter(
            db.or_(
                Event.name.ilike(
                    f"%{search}%"
                ),
                Event.description.ilike(
                    f"%{search}%"
                ),
                Event.organizer_name.ilike(
                    f"%{search}%"
                ),
                Event.event_society_name.ilike(
                    f"%{search}%"
                )
            )
        )

    if category != "ALL":

        query = query.filter(
            Event.category == category
        )

    if status != "ALL":

        query = query.filter(
            Event.status == status
        )

    event_list = query.order_by(
        Event.id.desc()
    ).all()

    event_programs = {}

    for event in event_list:

        event_programs[
            event.id
        ] = EventProgram.query.filter_by(
            event_id=event.id
        ).order_by(
            EventProgram.day_number.asc(),
            EventProgram.program_date.asc(),
            EventProgram.start_time.asc()
        ).all()

    societies_list = Society.query.order_by(
        Society.name.asc()
    ).all()

    current_user = get_current_user()

    registered_event_ids = []
    
    if current_user:
        registered_event_ids = [
            registration.event_id
            for registration in EventRegistration.query.filter_by(
                user_id=current_user.id
            ).all()
        ]

    return render_template(
        "events.html",

        events=event_list,

        event_programs=event_programs,

        societies=societies_list,

        search=search,

        category=category,

        status=status
    )

def event_payment_scanner(filename):

    return send_from_directory(
        current_app.config["EVENT_PAYMENT_UPLOAD_FOLDER"],
        filename
    )

def event_details(event_id):

    event = Event.query.get_or_404(
        event_id
    )

    programs = EventProgram.query.filter_by(
        event_id=event.id
    ).order_by(
        EventProgram.day_number.asc(),
        EventProgram.program_date.asc(),
        EventProgram.start_time.asc()
    ).all()

    registrations = EventRegistration.query.filter_by(
        event_id=event.id
    ).count()

    current_user = get_current_user()

    already_registered = False

    if current_user:

        already_registered = (
            EventRegistration.query.filter_by(
                event_id=event.id,
                user_id=current_user.id
            ).first()
            is not None
        )

    return render_template(
        "event_details.html",
        event=event,
        programs=programs,
        registration_count=registrations,
        already_registered=already_registered
    )

def register_event(event_id):

    event = Event.query.get_or_404(
        event_id
    )

    current_user = get_current_user()

    existing = EventRegistration.query.filter_by(
        event_id=event.id,
        user_id=current_user.id
    ).first()

    if existing:

        flash(
            "You can register for this event only once. "
            "You are already registered.",
            "warning"
        )

        return redirect(
            url_for(
                "event_details",
                event_id=event.id
            )
        )   
            

    return redirect(
        url_for(
            "event_details",
            event_id=event.id
        )
    )

    registration = EventRegistration(
        event_id=event.id,
        user_id=current_user.id,
        status="REGISTERED"
    )

    db.session.add(
        registration
    )

    if event.user_id and event.user_id != current_user.id:

        notification = Notification(
            user_id=event.user_id,
            sender_id=current_user.id,
            notification_type="EVENT_REGISTRATION",
            message=(
                f"{current_user.name} registered "
                f"for your event: {event.name}"
            ),
            link=url_for(
                "event_details",
                event_id=event.id
            )
        )

        db.session.add(
            notification
        )

    db.session.commit()

    flash(
        "Event registration successful.",
        "success"
    )

    return redirect(
        url_for(
            "event_details",
            event_id=event.id
        )
    )

def cancel_event_registration(event_id):

    current_user = get_current_user()

    registration = EventRegistration.query.filter_by(
        event_id=event_id,
        user_id=current_user.id
    ).first()

    if registration:

        db.session.delete(
            registration
        )

        db.session.commit()

        flash(
            "Event registration cancelled.",
            "success"
        )

    return redirect(
        url_for(
            "event_details",
            event_id=event_id
        )
    )

def cleanup_expired_events():

    today = datetime.now(timezone.utc).date()

    events = Event.query.all()

    deleted_count = 0

    for event in events:

        try:
            end_date = datetime.strptime(
                event.end_date,
                "%Y-%m-%d"
            ).date()

        except (TypeError, ValueError):
            continue

        delete_after = end_date + timedelta(days=7)

        if today >= delete_after:

            EventRegistration.query.filter_by(
                event_id=event.id
            ).delete(
                synchronize_session=False
            )

            EventProgram.query.filter_by(
                event_id=event.id
            ).delete(
                synchronize_session=False
            )

            if event.payment_scanner_filename:

                payment_file = os.path.join(
                    current_app.config["EVENT_PAYMENT_UPLOAD_FOLDER"],
                    event.payment_scanner_filename
                )

                if os.path.exists(payment_file):

                    try:
                        os.remove(payment_file)
                    except OSError:
                        pass

            db.session.delete(event)
            deleted_count += 1

    if deleted_count > 0:
        db.session.commit()
        print(
            f"KampusX cleanup: deleted "
            f"{deleted_count} expired event(s)."
        )

