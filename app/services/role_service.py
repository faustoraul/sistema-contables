"""Servicios de gestión de roles."""

from datetime import datetime, timezone

from app.models.role import make_role_document
from app.roles import SYSTEM_ROLES


class RoleServiceError(Exception):
    """Error de negocio en operaciones con roles."""


def create_role(
    db,
    *,
    code: str,
    name: str,
    permissions: list[str],
    description: str = "",
    system: bool = False,
):
    code = (code or "").strip().lower()
    if not code or len(code) < 2:
        raise RoleServiceError("Código de rol inválido")
    if not name or not name.strip():
        raise RoleServiceError("Nombre de rol obligatorio")
    if not isinstance(permissions, list):
        raise RoleServiceError("Los permisos deben ser una lista")

    if db.roles.find_one({"code": code}):
        raise RoleServiceError(f"El rol '{code}' ya existe")

    doc = make_role_document(
        code=code,
        name=name.strip(),
        permissions=list(permissions),
        description=description.strip(),
        system=bool(system),
    )
    return db.roles.insert_one(doc).inserted_id


def get_role_by_code(db, code: str):
    return db.roles.find_one({"code": (code or "").strip().lower()})


def seed_system_roles(db, logger=None) -> dict:
    """Crea o actualiza los roles del sistema de forma idempotente."""
    created = 0
    updated = 0
    for role_def in SYSTEM_ROLES:
        code = role_def["code"]
        existing = db.roles.find_one({"code": code})
        now = datetime.now(timezone.utc)
        if existing is None:
            db.roles.insert_one(
                make_role_document(
                    code=code,
                    name=role_def["name"],
                    permissions=role_def["permissions"],
                    description=role_def.get("description", ""),
                    system=True,
                )
            )
            created += 1
            if logger:
                logger.info("Rol creado: %s", code)
        else:
            db.roles.update_one(
                {"_id": existing["_id"]},
                {
                    "$set": {
                        "name": role_def["name"],
                        "permissions": role_def["permissions"],
                        "description": role_def.get("description", ""),
                        "updated_at": now,
                    }
                },
            )
            updated += 1
            if logger:
                logger.info("Rol actualizado: %s", code)
    return {"created": created, "updated": updated}