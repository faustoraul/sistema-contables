"""Rate limit respaldado en MongoDB."""

from datetime import timedelta

from app.utils.datetime_utils import utc_now


def allow(db, identifier: str, max_attempts: int, window_seconds: int) -> bool:
    """True si el identificador no ha superado el límite de fallos."""
    since = utc_now() - timedelta(seconds=window_seconds)
    count = db.login_attempts.count_documents(
        {
            "identifier": identifier,
            "created_at": {"$gte": since},
            "success": False,
        }
    )
    return count < max_attempts


def record(db, identifier: str, success: bool) -> None:
    """Registra un intento (éxito o fallo)."""
    db.login_attempts.insert_one(
        {
            "identifier": identifier,
            "success": bool(success),
            "created_at": utc_now(),
        }
    )