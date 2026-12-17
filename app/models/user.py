"""Estructura de documento y objeto User de Flask-Login."""

from datetime import datetime, timezone
from typing import Optional

from bson import ObjectId
from flask_login import UserMixin


def make_user_document(
    *,
    username: str,
    email: str,
    password_hash: str,
    full_name: str,
    role_id: ObjectId,
    created_by: Optional[ObjectId] = None,
) -> dict:
    now = datetime.now(timezone.utc)
    return {
        "username": username,
        "email": email,
        "password_hash": password_hash,
        "full_name": full_name,
        "role_id": role_id,
        "active": True,
        "session_version": 1,
        "failed_login_attempts": 0,
        "locked_until": None,
        "created_at": now,
        "updated_at": now,
        "password_changed_at": now,
        "created_by": created_by,
    }


class User(UserMixin):
    """Objeto de sesión para Flask-Login con permisos del rol cargados."""

    def __init__(self, doc: dict, role_doc: Optional[dict] = None):
        self._doc = doc
        self.id = str(doc["_id"])
        self.username = doc["username"]
        self.email = doc["email"]
        self.full_name = doc.get("full_name", "")
        self.active = bool(doc.get("active", False))
        self.session_version = int(doc.get("session_version", 1))
        self.role_id = doc.get("role_id")
        self.role_code = role_doc["code"] if role_doc else None
        self.role_name = role_doc["name"] if role_doc else None
        self.permissions = set(role_doc.get("permissions", [])) if role_doc else set()

    @property
    def is_active(self):
        return self.active

    def has_permission(self, perm: str) -> bool:
        return perm in self.permissions


def load_user_by_id(db, user_id: str) -> Optional[User]:
    """Carga un User desde el id (str de ObjectId). Devuelve None si no es válido."""
    try:
        oid = ObjectId(user_id)
    except Exception:
        return None
    doc = db.users.find_one({"_id": oid})
    if not doc or not doc.get("active"):
        return None
    role_doc = db.roles.find_one({"_id": doc["role_id"]})
    return User(doc, role_doc)