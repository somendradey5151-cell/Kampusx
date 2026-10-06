from .health import register_health_routes
from .auth import register_api_auth_routes
from .users import register_user_routes
from .events import register_event_api_routes
from .societies import register_society_api_routes
from .marketplace import register_marketplace_api_routes
from .lost_found import register_lost_found_api_routes
from .notifications import register_notification_api_routes
from .admin import register_admin_api_routes


def register_api_routes(app):

    register_health_routes(app)
    register_api_auth_routes(app)
    register_user_routes(app)
    register_event_api_routes(app)
    register_society_api_routes(app)
    register_marketplace_api_routes(app)
    register_lost_found_api_routes(app)
    register_notification_api_routes(app)
    register_admin_api_routes(app)