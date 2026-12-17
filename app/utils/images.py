"""Validación de cabeceras mágicas para imágenes (sin dependencias externas)."""

PNG_SIG = b"\x89PNG\r\n\x1a\n"
JPEG_SIG = b"\xff\xd8\xff"
WEBP_RIFF = b"RIFF"
WEBP_TAG = b"WEBP"

ALLOWED_MIME = {
    "png": "image/png",
    "jpeg": "image/jpeg",
    "webp": "image/webp",
}


def detect_image_type(header: bytes) -> str | None:
    """Devuelve 'png', 'jpeg', 'webp' o None según la cabecera."""
    if len(header) < 12:
        return None
    if header.startswith(PNG_SIG):
        return "png"
    if header.startswith(JPEG_SIG):
        return "jpeg"
    if header.startswith(WEBP_RIFF) and header[8:12] == WEBP_TAG:
        return "webp"
    return None


def validate_image_bytes(data: bytes) -> str:
    """Valida que data sea una imagen soportada. Devuelve el tipo o lanza ValueError."""
    tipo = detect_image_type(data[:16])
    if tipo is None:
        raise ValueError("El archivo no es una imagen PNG, JPEG o WEBP válida")
    return tipo