"""Passerelle entre Flask et le module IA (dossier ai/).

Le backend fonctionne SANS PyTorch : `smoothroad_ai` n'importe ultralytics qu'au moment
de charger les poids. Sans poids ou sans dépendances, l'API répond 503 « model_unavailable ».
Un détecteur peut être injecté (tests) dans app.extensions["smoothroad"]["detector"].
"""
import sys
from pathlib import Path

from .config import ROOT_DIR


def _import_ai():
    ai_dir = str(ROOT_DIR / "ai")
    if ai_dir not in sys.path:
        sys.path.insert(0, ai_dir)
    from smoothroad_ai.detector import Detector
    from smoothroad_ai.errors import ModelUnavailableError

    return Detector, ModelUnavailableError


def model_unavailable_error():
    return _import_ai()[1]


def _weights_path(app):
    raw = (app.config.get("AI_MODEL_PATH") or "").strip()
    if not raw:
        return None
    path = Path(raw)
    return path if path.is_absolute() else ROOT_DIR / path


def get_detector(app):
    registry = app.extensions.setdefault("smoothroad", {})
    detector = registry.get("detector")
    if detector is None:
        Detector, _ = _import_ai()
        detector = Detector(_weights_path(app), conf=float(app.config.get("AI_CONFIDENCE", 0.25)))
        registry["detector"] = detector
    return detector


def availability(app):
    """(disponible, raison) sans charger PyTorch."""
    try:
        return get_detector(app).availability()
    except ImportError as exc:
        return False, f"Module IA introuvable : {exc}"
