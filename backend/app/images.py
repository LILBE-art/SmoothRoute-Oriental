"""Contrôle et enregistrement des photos envoyées.

Les images sont décodées avec Pillow (le contenu est vérifié, pas seulement l'extension),
réorientées selon EXIF puis ré-encodées en JPEG : cela supprime les métadonnées EXIF
(dont d'éventuelles coordonnées GPS cachées) et borne la taille stockée.
"""
from __future__ import annotations

import io
import uuid
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from .errors import ApiError

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
MAX_SIDE = 1920


def read_upload(file_storage) -> bytes:
    data = file_storage.read()
    if not data:
        raise ApiError(400, "invalid_image", "Le fichier image est vide.")
    return data


def normalize_image(data: bytes) -> tuple[Image.Image, bytes]:
    """Retourne (image RGB redimensionnée, octets JPEG) ou lève ApiError."""
    try:
        img = Image.open(io.BytesIO(data))
        fmt = img.format
        img.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, ValueError):
        raise ApiError(400, "invalid_image", "Le fichier n'est pas une image valide.")
    if fmt not in ALLOWED_FORMATS:
        raise ApiError(
            415,
            "unsupported_media_type",
            f"Format d'image non supporté ({fmt}). Formats acceptés : JPEG, PNG, WEBP.",
        )
    img = ImageOps.exif_transpose(img).convert("RGB")
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    buffer = io.BytesIO()
    img.save(buffer, format="JPEG", quality=85)
    return img, buffer.getvalue()


def save_jpeg(jpeg_bytes: bytes, upload_dir: str) -> str:
    """Enregistre les octets JPEG sous un nom aléatoire et retourne ce nom."""
    directory = Path(upload_dir)
    directory.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}.jpg"
    (directory / filename).write_bytes(jpeg_bytes)
    return filename
