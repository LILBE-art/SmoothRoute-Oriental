"""Configuration du backend, lue depuis les variables d'environnement (.env)."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent  # backend/
ROOT_DIR = BASE_DIR.parent  # racine du dépôt

load_dotenv(ROOT_DIR / ".env")


def _parse_bbox(raw: str):
    """« sud,ouest,nord,est » -> tuple de 4 floats, ou None si vide / invalide."""
    if not raw or not raw.strip():
        return None
    try:
        south, west, north, east = (float(p) for p in raw.split(","))
    except ValueError:
        return None
    return (south, west, north, east)


class Config:
    # SQLite par défaut (zéro installation). PostgreSQL/PostGIS : voir docs/postgis.md
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL") or f"sqlite:///{BASE_DIR / 'smoothroad.db'}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    UPLOAD_DIR = str(Path(os.getenv("UPLOAD_DIR") or BASE_DIR / "uploads").resolve())
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_UPLOAD_MB", "10")) * 1024 * 1024

    # Si défini (sud,ouest,nord,est), les signalements hors zone sont refusés.
    REGION_BBOX = _parse_bbox(os.getenv("REGION_BBOX", ""))

    # Module IA : poids YOLOv8 (.pt) entraînés par vous. Vide = IA indisponible (503).
    AI_MODEL_PATH = os.getenv("AI_MODEL_PATH", "")
    AI_CONFIDENCE = float(os.getenv("AI_CONFIDENCE", "0.25"))
