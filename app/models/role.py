"""Estructura de documento para la colección roles."""

from datetime import datetime, timezone


def make_role_document(
    *,
    code: str,
    name: str,
    permissions: list[str],
    description: str = "",
    system: bool = False,
) -> dict:
    """Construye un documento de rol listo para insertar."""
    now = datetime.now(timezone.utc)
    return {
        "code": code,
        "name": name,
        "permissions": list(permissions),
        "description": description,
        "system": bool(system),
        "created_at": now,
        "updated_at": now,
    }