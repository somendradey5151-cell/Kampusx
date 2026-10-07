from datetime import datetime, timedelta

from sqlalchemy import or_

from extensions import db
from models import ApiRefreshToken


# =========================================================
# REFRESH TOKEN CLEANUP
# =========================================================

def cleanup_refresh_tokens(
    revoked_retention_days=30
):
    """
    Remove refresh-token records that are no longer useful.

    Expired tokens are removed immediately.

    Revoked tokens are retained for a safety period before
    they are removed.
    """

    now = datetime.utcnow()

    revoked_cutoff = (
        now
        - timedelta(
            days=revoked_retention_days
        )
    )

    tokens_to_delete = ApiRefreshToken.query.filter(
        or_(
            ApiRefreshToken.expires_at <= now,

            (
                ApiRefreshToken.revoked.is_(True)
                &
                (
                    ApiRefreshToken.created_at
                    <= revoked_cutoff
                )
            )
        )
    ).all()

    deleted_count = len(tokens_to_delete)

    for token in tokens_to_delete:
        db.session.delete(token)

    db.session.commit()

    return deleted_count