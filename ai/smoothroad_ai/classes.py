"""Classes de dégradations et correspondances.

RDD2022 (Road Damage Detection) utilise les codes D00/D10/D20/D40. L'ordre de RDD_CLASSES
est l'indice de classe YOLO (0..3) : ne le modifiez pas après un entraînement.
"""

RDD_CLASSES = ("D00", "D10", "D20", "D40")

# code RDD2022 -> type de dégradation de l'API (voir backend/app/constants.py)
RDD_TO_DAMAGE_TYPE = {
    "D00": "longitudinal_crack",  # fissure longitudinale
    "D10": "transverse_crack",    # fissure transversale
    "D20": "alligator_crack",     # faïençage
    "D40": "pothole",             # nid-de-poule
}

# Noms usuels dans d'autres jeux de données (Roboflow, jeux marocains annotés à la main…)
_SYNONYMS = {
    "pothole": "pothole",
    "potholes": "pothole",
    "longitudinal_crack": "longitudinal_crack",
    "transverse_crack": "transverse_crack",
    "alligator_crack": "alligator_crack",
}


def to_damage_type(class_name: str) -> str:
    key = str(class_name).strip()
    code = key.upper()
    if code in RDD_TO_DAMAGE_TYPE:
        return RDD_TO_DAMAGE_TYPE[code]
    return _SYNONYMS.get(key.lower().replace(" ", "_").replace("-", "_"), "other")
