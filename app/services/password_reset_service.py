"""Generación, validación y consumo atómico de tokens de recuperación."""

import hashlib
import secrets
from datetime import timedelta

from pymongo import ReturnDocument

from app.utils.datetime_utils import utc_now
from app.utils.security import hash_password


class ResetTokenError(Exception):
    """Token inválido, vencido o usuario no encontrado."""


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def generate_reset_token(db, user_id, ttl_seconds: int = 3600) -> str:
    """Crea un token nuevo, guarda su hash y devuelve el token en claro."""
    token = secrets.token_urlsafe(32)
    now = utc_now()
    db.password_resets.insert_one(
        {
            "user_id": user_id,
            "token_hash": _hash_token(token),
            "created_at": now,
            "expires_at": now + timedelta(seconds=ttl_seconds),
            "consumed_at": None,
        }
    )
    return token


def find_valid_reset_token(db, token: str):
    """Devuelve el documento del token si sigue vigente y no se ha consumido."""
    return db.password_resets.find_one(
        {
            "token_hash": _hash_token(token),
            "consumed_at": None,
            "expires_at": {"$gt": utc_now()},
        }
    )


def consume_reset_token(db, client, token: str, new_password: str) -> None:
    """Consume el token y cambia la contraseña en una sola transacción."""
    token_hash = _hash_token(token)
    now = utc_now()

    with client.start_session() as session:
        with session.start_transaction():
            doc = db.password_resets.find_one_and_update(
                {
                    "token_hash": token_hash,
                    "consumed_at": None,
                    "expires_at": {"$gt": now},
                },
                {"$set": {"consumed_at": now}},
                return_document=ReturnDocument.AFTER,
                session=session,
            )
            if doc is None:
                raise ResetTokenError("Enlace de recuperación inválido o vencido")

            result = db.users.update_one(
                {"_id": doc["user_id"]},
                {
                    "$set": {
                        "password_hash": hash_password(new_password),
                        "password_changed_at": now,
                        "updated_at": now,
                        "failed_login_attempts": 0,
                        "locked_until": None,
                    },
                    "$inc": {"session_version": 1},
                },
                session=session,
            )
            if result.matched_count != 1:
                raise ResetTokenError("Usuario no encontrado")