"""Servicios de empresa y su logo."""

import secrets
from pathlib import Path

from bson import ObjectId

from app.models.empresa import make_empresa_document
from app.utils.images import validate_image_bytes
from app.utils.rnc import RNCError, validate_rnc

SINGLETON = "empresa"


class EmpresaServiceError(Exception):
    """Error de negocio en la configuración de la empresa."""


def get_empresa(db):
    return db.empresa.find_one({"_singleton": SINGLETON})


def save_empresa(db, *, nombre, rnc, direccion, telefono, email, itbis_default_code=None):
    nombre = (nombre or "").strip()
    direccion = (direccion or "").strip()
    telefono = (telefono or "").strip()
    email = (email or "").strip().lower()

    if not nombre:
        raise EmpresaServiceError("El nombre de la empresa es obligatorio")
    if not email:
        raise EmpresaServiceError("El correo es obligatorio")

    try:
        rnc_norm = validate_rnc(rnc)
    except RNCError as exc:
        raise EmpresaServiceError(str(exc)) from exc

    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    existing = get_empresa(db)

    if existing is None:
        doc = make_empresa_document(
            nombre=nombre,
            rnc=rnc_norm,
            direccion=direccion,
            telefono=telefono,
            email=email,
            itbis_default_code=itbis_default_code,
        )
        return db.empresa.insert_one(doc).inserted_id

    db.empresa.update_one(
        {"_id": existing["_id"]},
        {
            "$set": {
                "nombre": nombre,
                "rnc": rnc_norm,
                "direccion": direccion,
                "telefono": telefono,
                "email": email,
                "itbis_default_code": itbis_default_code,
                "updated_at": now,
            }
        },
    )
    return existing["_id"]


def save_logo(db, *, uploaded_file, upload_dir: Path, max_bytes: int = 2 * 1024 * 1024):
    """Valida y guarda el logo. Devuelve la ruta relativa dentro de upload_dir."""
    if uploaded_file is None or not getattr(uploaded_file, "filename", ""):
        raise EmpresaServiceError("No se recibió ningún archivo")

    data = uploaded_file.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise EmpresaServiceError("El logo supera el tamaño máximo (2 MB)")

    try:
        tipo = validate_image_bytes(data)
    except ValueError as exc:
        raise EmpresaServiceError(str(exc)) from exc

    upload_dir = Path(upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)

    ext = {"png": "png", "jpeg": "jpg", "webp": "webp"}[tipo]
    nombre_archivo = f"logo_{secrets.token_hex(8)}.{ext}"
    destino = upload_dir / nombre_archivo
    destino.write_bytes(data)

    empresa = get_empresa(db)
    if empresa is not None:
        anterior = empresa.get("logo_path")
        if anterior:
            try:
                (upload_dir / Path(anterior).name).unlink(missing_ok=True)
            except Exception:
                pass
        from datetime import datetime, timezone
        db.empresa.update_one(
            {"_id": empresa["_id"]},
            {"$set": {"logo_path": f"logos/{nombre_archivo}",
                      "updated_at": datetime.now(timezone.utc)}},
        )
    return f"logos/{nombre_archivo}"


def read_logo(db, upload_dir: Path):
    """Devuelve (bytes, mime) del logo o (None, None)."""
    empresa = get_empresa(db)
    if not empresa or not empresa.get("logo_path"):
        return None, None
    rel = Path(empresa["logo_path"])
    full = (Path(upload_dir) / rel.name)
    if not full.exists():
        return None, None
    ext = rel.suffix.lower().lstrip(".")
    mime = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg",
            "webp": "image/webp"}.get(ext, "application/octet-stream")
    return full.read_bytes(), mime