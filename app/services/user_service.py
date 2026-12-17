"""Servicios de gestión de usuarios."""

from datetime import datetime, timezone

from bson import ObjectId

from app.models.user import make_user_document
from app.utils.security import hash_password
from app.utils.validators import (
    normalize_email,
    normalize_username,
    validate_email,
    validate_full_name,
    validate_password,
    validate_username,
)


class UserServiceError(Exception):
    """Error de negocio en operaciones con usuarios."""


def _as_object_id(value) -> ObjectId:
    if isinstance(value, ObjectId):
        return value
    return ObjectId(value)


def create_user(
    db,
    *,
    username: str,
    email: str,
    password: str,
    full_name: str,
    role_id,
    created_by=None,
) -> ObjectId:
    username = normalize_username(username)
    email = normalize_email(email)
    validate_username(username)
    validate_email(email)
    validate_password(password)
    validate_full_name(full_name)

    role_oid = _as_object_id(role_id)
    if db.roles.find_one({"_id": role_oid}) is None:
        raise UserServiceError("El rol indicado no existe")

    if db.users.find_one({"username": username}):
        raise UserServiceError(f"El usuario '{username}' ya existe")
    if db.users.find_one({"email": email}):
        raise UserServiceError(f"El correo '{email}' ya está registrado")

    doc = make_user_document(
        username=username,
        email=email,
        password_hash=hash_password(password),
        full_name=full_name.strip(),
        role_id=role_oid,
        created_by=_as_object_id(created_by) if created_by else None,
    )
    return db.users.insert_one(doc).inserted_id


def get_user_by_username(db, username: str):
    return db.users.find_one({"username": normalize_username(username)})


def get_user_by_email(db, email: str):
    return db.users.find_one({"email": normalize_email(email)})


def change_password(db, user_id, new_password: str) -> None:
    validate_password(new_password)
    now = datetime.now(timezone.utc)
    result = db.users.update_one(
        {"_id": _as_object_id(user_id)},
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
    )
    if result.matched_count == 0:
        raise UserServiceError("Usuario no encontrado")


def deactivate_user(db, user_id) -> None:
    now = datetime.now(timezone.utc)
    result = db.users.update_one(
        {"_id": _as_object_id(user_id)},
        {
            "$set": {"active": False, "updated_at": now},
            "$inc": {"session_version": 1},
        },
    )
    if result.matched_count == 0:
        raise UserServiceError("Usuario no encontrado")