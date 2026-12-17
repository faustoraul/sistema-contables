"""Estructura del documento único de empresa."""

from datetime import datetime, timezone


def make_empresa_document(
    *,
    nombre: str,
    rnc: str,
    direccion: str,
    telefono: str,
    email: str,
    moneda: str = "DOP",
    zona_horaria: str = "America/Santo_Domingo",
    logo_path: str | None = None,
    itbis_default_code: str | None = None,
) -> dict:
    now = datetime.now(timezone.utc)
    return {
        "_singleton": "empresa",
        "nombre": nombre,
        "rnc": rnc,
        "direccion": direccion,
        "telefono": telefono,
        "email": email,
        "moneda": moneda,
        "zona_horaria": zona_horaria,
        "logo_path": logo_path,
        "itbis_default_code": itbis_default_code,
        "created_at": now,
        "updated_at": now,
    }