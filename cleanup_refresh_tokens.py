from app import app
from api.refresh_tokens import cleanup_refresh_tokens


with app.app_context():

    deleted = cleanup_refresh_tokens()

    print(
        f"Refresh-token cleanup complete. "
        f"Deleted records: {deleted}"
    )