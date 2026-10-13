from flask import (
    current_app,
    render_template,
    request,
    redirect,
    url_for,
    send_from_directory,
    flash
)

from extensions import db
from models import (
    User,
    Society,
    SocietyApplication,
    SocietyMember,
    Event
)

from auth import (
    get_current_user,
    login_required
)

from storage import (
    save_image,
    save_file,
    delete_file
)

from datetime import (
    datetime,
    timedelta,
    timezone
)

import os
from urllib.parse import urlparse


def register_society_routes(app):

    app.add_url_rule(
        "/societies",
        endpoint="societies",
        view_func=societies,
        methods=["GET"]
    )

    app.add_url_rule(
        "/society/<int:society_id>",
        endpoint="society_details",
        view_func=society_details,
        methods=["GET"]
    )

    app.add_url_rule(
        "/add-society",
        endpoint="add_society",
        view_func=login_required(add_society),
        methods=["POST"]
    )

    app.add_url_rule(
        "/society-logo/<path:filename>",
        endpoint="society_logo",
        view_func=society_logo,
        methods=["GET"]
    )

    app.add_url_rule(
        "/apply-society/<int:society_id>",
        endpoint="apply_society",
        view_func=login_required(apply_society),
        methods=["GET", "POST"]
    )

    app.add_url_rule(
        "/society-applications/<int:society_id>",
        endpoint="society_applications",
        view_func=login_required(society_applications),
        methods=["GET"]
    )

    app.add_url_rule(
        "/application/<int:application_id>/accept",
        endpoint="accept_application",
        view_func=login_required(accept_application),
        methods=["POST"]
    )
    
    app.add_url_rule(
        "/application/<int:application_id>/reject",
        endpoint="reject_application",
        view_func=login_required(reject_application),
        methods=["POST"]
    )

    app.add_url_rule(
        "/society/<int:society_id>/recruitment",
        endpoint="society_recruitment_dashboard",
        view_func=login_required(society_recruitment_dashboard),
        methods=["GET"]
    )

    app.add_url_rule(
        "/society/<int:society_id>/team/add",
        endpoint="add_society_team_member",
        view_func=login_required(add_society_team_member),
        methods=["POST"]
    )

    app.add_url_rule(
        "/society/<int:society_id>/team/<int:member_id>/remove",
        endpoint="remove_society_team_member",
        view_func=login_required(remove_society_team_member),
        methods=["POST"]
    )

    app.add_url_rule(
        "/resume/<path:filename>",
        endpoint="download_resume",
        view_func=login_required(download_resume),
        methods=["GET"]
    )


# =========================================================
# SOCIETY PERMISSION HELPERS
# =========================================================

def can_manage_society_recruitment(society, user):

    if not user:
        return False

    if user.is_admin or society.user_id == user.id:
        return True

    return SocietyMember.query.filter_by(
        society_id=society.id,
        user_id=user.id
    ).first() is not None


def can_manage_society_team(society, user):

    return bool(
        user
        and (
            user.is_admin
            or society.user_id == user.id
        )
    )


def can_manage_society_events(society, user):

    return bool(
        user
        and (
            user.is_admin
            or society.user_id == user.id
        )
    )


# =========================================================
# SOCIETIES LIST
# =========================================================

def societies():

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

    query = Society.query

    if search:

        query = query.filter(
            db.or_(
                Society.name.ilike(
                    f"%{search}%"
                ),
                Society.description.ilike(
                    f"%{search}%"
                ),
                Society.roles.ilike(
                    f"%{search}%"
                )
            )
        )

    if category != "ALL":

        query = query.filter(
            Society.category == category
        )

    if status != "ALL":

        query = query.filter(
            Society.recruitment_status == status
        )

    societies_list = query.order_by(
        Society.id.desc()
    ).all()

    return render_template(
        "societies.html",
        societies=societies_list,
        search=search,
        category=category,
        status=status
    )


# =========================================================
# SOCIETY DETAILS
# =========================================================

def society_details(society_id):

    society = Society.query.get_or_404(
        society_id
    )

    society_events = Event.query.filter_by(
        society_id=society.id
    ).order_by(
        Event.id.desc()
    ).all()

    current_user = get_current_user()

    can_manage_recruitment = can_manage_society_recruitment(
        society,
        current_user
    )

    return render_template(
        "society_details.html",
        society=society,
        society_events=society_events,
        can_manage_recruitment=can_manage_recruitment
    )


# =========================================================
# ADD SOCIETY
# =========================================================

def add_society():

    current_user = get_current_user()

    # Optional external recruitment link. Validate it whether or
    # not the society has uploaded a logo.
    recruitment_url = (
        request.form.get("recruitment_url", "").strip() or None
    )

    if recruitment_url:
        parsed_url = urlparse(recruitment_url)

        if (
            parsed_url.scheme.lower() not in {"http", "https"}
            or not parsed_url.hostname
            or any(character.isspace() for character in recruitment_url)
            or len(recruitment_url) > 500
        ):
            flash(
                "Please enter a valid recruitment link beginning with https:// or http://.",
                "error"
            )
            return redirect(url_for("societies"))

    # Optional society logo.
    logo = request.files.get("logo")
    logo_filename = None

    if logo and logo.filename:
        try:
            logo_filename = save_image(
                logo,
                "society",
                prefix="society"
            )
        except ValueError as error:
            return str(error), 400

    society = Society(
        name=request.form["name"],
        category=request.form["category"],
        description=request.form["description"],
        roles=request.form["roles"],
        recruitment_status=request.form["recruitment_status"],
        deadline=request.form["deadline"],
        contact=request.form["contact"],
        recruitment_url=recruitment_url,
        logo_filename=logo_filename,
        user_id=current_user.id if current_user else None
    )

    db.session.add(society)
    db.session.commit()

    return redirect(url_for("societies"))


# =========================================================
# SOCIETY LOGO
# =========================================================

def society_logo(filename):

    return send_from_directory(
        current_app.config[
            "SOCIETY_UPLOAD_FOLDER"
        ],
        filename
    )


# =========================================================
# APPLY TO SOCIETY
# =========================================================

def apply_society(society_id):

    society = Society.query.get_or_404(
        society_id
    )

    current_user = get_current_user()

    if request.method == "POST":

        account_email = (
            current_user.email or ""
        ).strip().lower()

        existing_application = SocietyApplication.query.filter(
            SocietyApplication.society_id == society.id,
            db.or_(
                SocietyApplication.user_id == current_user.id,
                db.func.lower(
                    SocietyApplication.email
                ) == account_email
            )
        ).first()

        if existing_application:

            flash(
                "You can apply to this society only once. "
                "Your application has already been submitted.",
                "warning"
            )

            return redirect(
                url_for(
                    "society_details",
                    society_id=society.id
                )
            )

        name = request.form.get(
            "name",
            ""
        ).strip()

        selected_roles = request.form.getlist(
            "role"
        )

        if not selected_roles:

            selected_roles = request.form.getlist(
                "roles"
            )

        if not selected_roles:

            single_role = request.form.get(
                "role",
                ""
            ).strip()

            if single_role:

                selected_roles = [
                    single_role
                ]

        role_text = ", ".join(
            role.strip()
            for role in selected_roles
            if role.strip()
        )

        if not name:

            return (
                "Full name is required.",
                400
            )

        if not role_text:

            return (
                "Please select at least one recruitment domain.",
                400
            )

        # -------------------------------------------------
        # GET RESUME
        # -------------------------------------------------

        resume = request.files.get(
            "resume"
        )

        if not resume or not resume.filename:

            return (
                "Resume is required.",
                400
            )

        # -------------------------------------------------
        # PDF VALIDATION
        # -------------------------------------------------

        extension = os.path.splitext(
            resume.filename
        )[1].lower()

        if extension != ".pdf":

            return (
                "Only PDF resumes are allowed.",
                400
            )

        # -------------------------------------------------
        # CREATE APPLICATION
        # -------------------------------------------------

        application = SocietyApplication(
            society_id=society.id,
            user_id=current_user.id,
            name=name,
            email=account_email,
            role=role_text,
            resume_filename=None,
            status="PENDING"
        )

        db.session.add(
            application
        )

        db.session.commit()

        # -------------------------------------------------
        # SAVE PRIVATE RESUME
        # -------------------------------------------------

        try:

            filename = save_file(
                resume,
                "resume",
                prefix=f"resume_{application.id}"
            )

        except ValueError as error:

            db.session.delete(
                application
            )

            db.session.commit()

            return (
                str(error),
                400
            )

        # -------------------------------------------------
        # SAVE RESUME FILE NAME IN DATABASE
        # -------------------------------------------------

        application.resume_filename = filename

        db.session.commit()

        # -------------------------------------------------
        # SUCCESS PAGE
        # -------------------------------------------------

        return render_template(
            "application_success.html",
            society=society,
            name=name,
            email=account_email,
            role=role_text
        )

    # =====================================================
    # GET - SHOW APPLICATION FORM
    # =====================================================

    roles = [
        role.strip()
        for role in society.roles.split(",")
        if role.strip()
    ]

    return render_template(
        "apply_society.html",
        society=society,
        roles=roles
    )


# =========================================================
# SOCIETY APPLICATIONS
# =========================================================

def society_applications(society_id):

    society = Society.query.get_or_404(
        society_id
    )

    current_user = get_current_user()

    if not can_manage_society_recruitment(
        society,
        current_user
    ):

        return (
            "You are not authorized to view these applications.",
            403
        )

    applications = SocietyApplication.query.filter_by(
        society_id=society.id
    ).order_by(
        SocietyApplication.id.desc()
    ).all()

    return render_template(
        "society_applications.html",
        society=society,
        applications=applications
    )


# =========================================================
# ACCEPT APPLICATION
# =========================================================

def accept_application(
    application_id
):

    application = SocietyApplication.query.get_or_404(
        application_id
    )

    society = Society.query.get_or_404(
        application.society_id
    )

    current_user = get_current_user()

    if not can_manage_society_recruitment(
        society,
        current_user
    ):

        return (
            "You are not authorized to manage this application.",
            403
        )

    application.status = "ACCEPTED"

    db.session.commit()

    # No applicant notification.
    # The society can communicate with applicants
    # through its official channel.

    return redirect(
        url_for(
            "society_applications",
            society_id=application.society_id
        )
    )


# =========================================================
# REJECT APPLICATION
# =========================================================

def reject_application(
    application_id
):

    application = SocietyApplication.query.get_or_404(
        application_id
    )

    society = Society.query.get_or_404(
        application.society_id
    )

    current_user = get_current_user()

    if not can_manage_society_recruitment(
        society,
        current_user
    ):

        return (
            "You are not authorized to manage this application.",
            403
        )

    application.status = "REJECTED"

    db.session.commit()

    # No applicant notification.
    # The society can communicate with applicants
    # through its official channel.

    return redirect(
        url_for(
            "society_applications",
            society_id=application.society_id
        )
    )


# =========================================================
# SOCIETY RECRUITMENT DASHBOARD
# =========================================================

def society_recruitment_dashboard(society_id):

    society = Society.query.get_or_404(
        society_id
    )

    current_user = get_current_user()

    if not can_manage_society_recruitment(
        society,
        current_user
    ):

        return (
            "You are not authorized to view this recruitment dashboard.",
            403
        )

    applications = SocietyApplication.query.filter_by(
        society_id=society.id
    ).order_by(
        SocietyApplication.id.desc()
    ).all()

    total = len(
        applications
    )

    pending = sum(
        1
        for item in applications
        if item.status == "PENDING"
    )

    accepted = sum(
        1
        for item in applications
        if item.status == "ACCEPTED"
    )

    rejected = sum(
        1
        for item in applications
        if item.status == "REJECTED"
    )

    domain_counts = {}

    for application in applications:

        domains = [
            role.strip()
            for role in application.role.split(",")
            if role.strip()
        ]

        for domain in domains:

            domain_counts[domain] = (
                domain_counts.get(
                    domain,
                    0
                ) + 1
            )

    applicant_rows = []

    for application in applications:

        applicant = None

        if application.user_id:

            applicant = db.session.get(
                User,
                application.user_id
            )

        applicant_rows.append({
            "application": application,
            "user": applicant
        })

    team_members = SocietyMember.query.filter_by(
        society_id=society.id
    ).order_by(
        SocietyMember.id.asc()
    ).all()

    team_users = []

    for member in team_members:

        member_user = db.session.get(
            User,
            member.user_id
        )

        if member_user:

            team_users.append({
                "member": member,
                "user": member_user
            })

    return render_template(
        "society_recruitment_dashboard.html",
        society=society,
        applications=applications,
        applicant_rows=applicant_rows,
        total=total,
        pending=pending,
        accepted=accepted,
        rejected=rejected,
        domain_counts=domain_counts,
        team_users=team_users,
        can_manage_team=can_manage_society_team(
            society,
            current_user
        )
    )


# =========================================================
# ADD SOCIETY TEAM MEMBER
# =========================================================

def add_society_team_member(society_id):

    society = Society.query.get_or_404(
        society_id
    )

    current_user = get_current_user()

    if not can_manage_society_team(
        society,
        current_user
    ):

        return (
            "Only the society owner or admin can manage the recruitment team.",
            403
        )

    email = request.form.get(
        "email",
        ""
    ).strip().lower()

    if not email:

        flash(
            "Enter the registered email of the recruiter.",
            "warning"
        )

        return redirect(
            url_for(
                "society_recruitment_dashboard",
                society_id=society.id
            )
        )

    member_user = User.query.filter(
        db.func.lower(
            User.email
        ) == email
    ).first()

    if not member_user:

        flash(
            "No KampusX account was found with that email.",
            "danger"
        )

        return redirect(
            url_for(
                "society_recruitment_dashboard",
                society_id=society.id
            )
        )

    if member_user.id == society.user_id:

        flash(
            "The society owner already has recruiter access.",
            "warning"
        )

        return redirect(
            url_for(
                "society_recruitment_dashboard",
                society_id=society.id
            )
        )

    existing = SocietyMember.query.filter_by(
        society_id=society.id,
        user_id=member_user.id
    ).first()

    if existing:

        flash(
            "This user is already on the recruitment team.",
            "warning"
        )

        return redirect(
            url_for(
                "society_recruitment_dashboard",
                society_id=society.id
            )
        )

    member = SocietyMember(
        society_id=society.id,
        user_id=member_user.id,
        role="RECRUITER"
    )

    db.session.add(
        member
    )

    db.session.commit()

    flash(
        f"{member_user.name} was added to the recruitment team.",
        "success"
    )

    return redirect(
        url_for(
            "society_recruitment_dashboard",
            society_id=society.id
        )
    )


# =========================================================
# REMOVE SOCIETY TEAM MEMBER
# =========================================================

def remove_society_team_member(
    society_id,
    member_id
):

    society = Society.query.get_or_404(
        society_id
    )

    current_user = get_current_user()

    if not can_manage_society_team(
        society,
        current_user
    ):

        return (
            "Only the society owner or admin can manage the recruitment team.",
            403
        )

    member = SocietyMember.query.filter_by(
        id=member_id,
        society_id=society.id
    ).first_or_404()

    db.session.delete(
        member
    )

    db.session.commit()

    flash(
        "Recruitment team member removed.",
        "success"
    )

    return redirect(
        url_for(
            "society_recruitment_dashboard",
            society_id=society.id
        )
    )


# =========================================================
# PRIVATE RESUME DOWNLOAD
# =========================================================

def download_resume(filename):

    application = SocietyApplication.query.filter_by(
        resume_filename=filename
    ).first_or_404()

    society = Society.query.get_or_404(
        application.society_id
    )

    current_user = get_current_user()

    # -----------------------------------------------------
    # IMPORTANT:
    # Resume is PRIVATE.
    # Only the society owner, authorized recruiter,
    # or admin can access it.
    # -----------------------------------------------------

    if not can_manage_society_recruitment(
        society,
        current_user
    ):

        return (
            "You are not authorized to view this resume.",
            403
        )

    resume_path = os.path.join(
        current_app.config[
            "UPLOAD_FOLDER"
        ],
        filename
    )

    if not os.path.isfile(
        resume_path
    ):

        return (
            "Resume file not found.",
            404
        )

    return send_from_directory(
        current_app.config[
            "UPLOAD_FOLDER"
        ],
        filename,
        as_attachment=False
    )


# =========================================================
# CLEANUP EXPIRED RECRUITMENT
# =========================================================

def cleanup_expired_recruitment():

    today = datetime.now(
        timezone.utc
    ).date()

    societies = Society.query.all()

    deleted_count = 0

    changed = False

    for society in societies:

        try:

            deadline = datetime.strptime(
                society.deadline,
                "%Y-%m-%d"
            ).date()

        except (
            TypeError,
            ValueError
        ):

            # Ignore invalid date values safely.
            continue

        # Keep recruitment applications for
        # 30 days after the recruitment deadline.

        delete_after = (
            deadline +
            timedelta(days=30)
        )

        if today >= delete_after:

            applications = SocietyApplication.query.filter_by(
                society_id=society.id
            ).all()

            for application in applications:

                # -----------------------------------------
                # DELETE PRIVATE RESUME
                # -----------------------------------------

                if application.resume_filename:

                    delete_file(
                        application.resume_filename,
                        "resume"
                    )

                # -----------------------------------------
                # DELETE APPLICATION
                # -----------------------------------------

                db.session.delete(
                    application
                )

                deleted_count += 1

                changed = True

            # ---------------------------------------------
            # CLOSE EXPIRED RECRUITMENT
            # ---------------------------------------------

            if society.recruitment_status != "CLOSED":

                society.recruitment_status = "CLOSED"

                changed = True

    # -----------------------------------------------------
    # COMMIT CHANGES
    # -----------------------------------------------------

    if changed:

        db.session.commit()

    if deleted_count > 0:

        print(
            f"KampusX cleanup: deleted "
            f"{deleted_count} expired recruitment application(s)."
        )