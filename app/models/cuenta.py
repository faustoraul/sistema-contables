"""Catálogo de cuentas: tipos, naturalezas y estructura de documento."""

from datetime import datetime, timezone

TIPOS = ("activo", "pasivo", "patrimonio", "ingreso", "costo", "gasto")
NATURALEZAS = ("deudora", "acreedora")

NATURALEZA_POR_TIPO = {
    "activo": "deudora",
    "pasivo": "acreedora",
    "patrimonio": "acreedora",
    "ingreso": "acreedora",
    "costo": "deudora",
    "gasto": "deudora",
}


def make_cuenta_document(
    *,
    codigo: str,
    nombre: str,
    tipo: str,
    naturaleza: str,
    padre_id=None,
    nivel: int = 1,
    activa: bool = True,
) -> dict:
    now = datetime.now(timezone.utc)
    return {
        "codigo": codigo,
        "nombre": nombre,
        "tipo": tipo,
        "naturaleza": naturaleza,
        "padre_id": padre_id,
        "nivel": nivel,
        "activa": bool(activa),
        "created_at": now,
        "updated_at": now,
    }