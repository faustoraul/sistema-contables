"""Autenticación base con bloqueo por intentos fallidos."""

from datetime import timedelta

from app.utils.datetime_utils import ensure_utc, utc_now
from app.utils.security import verify_password
from app.utils.validators import normalize_username

MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 15


def authenticate(db, username: str, password: str):
    """Devuelve (user, reason). reason ∈ {"ok","invalid","inactive","locked"}."""
    user = db.users.find_one({"username": normalize_username(username)})
    if user is None:
        return None, "invalid"

    now = utc_now()

    locked_until = ensure_utc(user.get("locked_until"))
    if locked_until and locked_until > now:
        return None, "locked"

    if not user.get("active", False):
        return None, "inactive"

    if not verify_password(password, user.get("password_hash", "")):
        _register_failed_attempt(db, user["_id"], now)
        return None, "invalid"

    db.users.update_one(
        {"_id": user["_id"]},
        {
            "$set": {
                "failed_login_attempts": 0,
                "locked_until": None,
                "updated_at": now,
            }
        },
    )
    return user, "ok"


def _register_failed_attempt(db, user_id, now):
    user = db.users.find_one({"_id": user_id}, {"failed_login_attempts": 1})
    attempts = (user.get("failed_login_attempts") or 0) + 1
    updates = {"failed_login_attempts": attempts, "updated_at": now}
    if attempts >= MAX_FAILED_ATTEMPTS:
        updates["locked_until"] = now + timedelta(minutes=LOCKOUT_MINUTES)
    db.users.update_one({"_id": user_id}, {"$set": updates})