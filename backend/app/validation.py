"""Validation des entrées de l'API, sans dépendance externe.

Toutes les fonctions lèvent ApiError(400, "validation_error", ..., details={champ: message}).
"""
import math
from typing import Any, Mapping

from .constants import DAMAGE_TYPES, SEVERITIES, SOURCES, STATUSES
from .errors import ApiError

MAX_DESCRIPTION = 1000
DEFAULT_LIMIT = 100
MAX_LIMIT = 500


def _blank(value: Any) -> bool:
    return value is None or (isinstance(value, str) and value.strip() == "")


def _parse_float(value: Any):
    """Accepte la virgule décimale (« 34,407 »). Retourne None si invalide."""
    if isinstance(value, bool):
        return None
    try:
        number = float(str(value).strip().replace(",", "."))
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _raise(errors: dict, message: str = "Données invalides."):
    raise ApiError(400, "validation_error", message, errors)


def read_coordinates(data: Mapping[str, Any], errors: dict, region_bbox=None):
    """Lit latitude/longitude ; ajoute les erreurs dans `errors`. Retourne (lat, lon)."""
    coords = {}
    for field, limit in (("latitude", 90.0), ("longitude", 180.0)):
        raw = data.get(field)
        if _blank(raw):
            errors[field] = "Champ obligatoire."
            continue
        number = _parse_float(raw)
        if number is None:
            errors[field] = "Doit être un nombre."
        elif abs(number) > limit:
            errors[field] = f"Doit être compris entre -{limit:g} et {limit:g}."
        else:
            coords[field] = number

    if region_bbox:
        south, west, north, east = region_bbox
        lat, lon = coords.get("latitude"), coords.get("longitude")
        if lat is not None and not (south <= lat <= north):
            errors["latitude"] = f"Hors de la zone couverte (latitude {south:g} à {north:g})."
        if lon is not None and not (west <= lon <= east):
            errors["longitude"] = f"Hors de la zone couverte (longitude {west:g} à {east:g})."
    return coords.get("latitude"), coords.get("longitude")


def validate_new_report(data: Mapping[str, Any], region_bbox=None) -> dict:
    """Champs acceptés d'un signalement utilisateur.

    `source`, `status`, `ai_confidence` et `is_demo` sont décidés par le serveur et ignorés
    s'ils sont envoyés : un client ne peut pas se déclarer « vérifié » ni « détection IA ».
    """
    errors: dict = {}
    latitude, longitude = read_coordinates(data, errors, region_bbox)

    damage_type = data.get("damage_type")
    if _blank(damage_type):
        errors["damage_type"] = "Champ obligatoire."
    elif damage_type not in DAMAGE_TYPES:
        errors["damage_type"] = f"Valeur autorisée : {', '.join(DAMAGE_TYPES)}."

    severity = data.get("severity")
    if _blank(severity):
        severity = None
    elif severity not in SEVERITIES:
        errors["severity"] = f"Valeur autorisée : {', '.join(SEVERITIES)}."

    description = data.get("description")
    if _blank(description):
        description = None
    else:
        description = str(description).strip()
        if len(description) > MAX_DESCRIPTION:
            errors["description"] = f"{MAX_DESCRIPTION} caractères maximum."

    if errors:
        _raise(errors)
    return {
        "latitude": latitude,
        "longitude": longitude,
        "damage_type": damage_type,
        "severity": severity,
        "description": description,
    }


def parse_bool(value: Any, field: str, errors: dict, default: bool = False) -> bool:
    if _blank(value):
        return default
    text = str(value).strip().lower()
    if text in ("1", "true", "yes", "on"):
        return True
    if text in ("0", "false", "no", "off"):
        return False
    errors[field] = "Doit être true ou false."
    return default


def validate_list_params(args: Mapping[str, Any]) -> dict:
    errors: dict = {}
    params: dict = {}

    allowed = {
        "damage_type": DAMAGE_TYPES,
        "severity": (*SEVERITIES, "unknown"),  # « unknown » = gravité non évaluée
        "status": STATUSES,
        "source": SOURCES,
    }
    for field, values in allowed.items():
        value = args.get(field)
        if _blank(value):
            continue
        if value not in values:
            errors[field] = f"Valeur autorisée : {', '.join(values)}."
        else:
            params[field] = value

    params["include_demo"] = parse_bool(args.get("include_demo"), "include_demo", errors)

    for field, default, low, high in (("limit", DEFAULT_LIMIT, 1, MAX_LIMIT), ("offset", 0, 0, 10**9)):
        raw = args.get(field)
        if _blank(raw):
            params[field] = default
            continue
        try:
            number = int(str(raw).strip())
        except ValueError:
            errors[field] = "Doit être un entier."
            continue
        if not (low <= number <= high):
            errors[field] = f"Doit être compris entre {low} et {high}."
        else:
            params[field] = number

    raw_bbox = args.get("bbox")
    if not _blank(raw_bbox):
        parts = [p for p in str(raw_bbox).split(",")]
        numbers = [_parse_float(p) for p in parts] if len(parts) == 4 else []
        if len(numbers) != 4 or any(n is None for n in numbers):
            errors["bbox"] = "Format attendu : sud,ouest,nord,est (4 nombres)."
        elif numbers[0] > numbers[2] or numbers[1] > numbers[3]:
            errors["bbox"] = "Il faut sud <= nord et ouest <= est."
        else:
            params["bbox"] = tuple(numbers)

    if errors:
        _raise(errors, "Paramètres invalides.")
    return params


def parse_confidence(value: Any):
    """Seuil de confiance optionnel (0..1) pour /api/detections."""
    if _blank(value):
        return None
    number = _parse_float(value)
    if number is None or not (0.0 <= number <= 1.0):
        _raise({"conf": "Doit être un nombre entre 0 et 1."})
    return number
