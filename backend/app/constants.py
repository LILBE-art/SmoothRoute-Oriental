"""Valeurs autorisées. Elles sont partagées avec l'application Flutter (voir docs/api.md)."""

DAMAGE_TYPES = (
    "pothole",  # nid-de-poule (RDD2022 : D40)
    "longitudinal_crack",  # fissure longitudinale (D00)
    "transverse_crack",  # fissure transversale (D10)
    "alligator_crack",  # faïençage (D20)
    "other",
)

# Gravité ESTIMÉE par un humain. Elle n'est jamais déduite du score de confiance de l'IA.
SEVERITIES = ("low", "medium", "high")

STATUSES = ("unverified", "verified", "rejected")

SOURCES = ("user", "ai")
