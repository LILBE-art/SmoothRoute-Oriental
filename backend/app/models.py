from datetime import datetime, timezone

from sqlalchemy import false

from .extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)  # stocké en UTC naïf


class Report(db.Model):
    """Un signalement de dégradation routière.

    - ``severity`` : gravité ESTIMÉE par un humain (low/medium/high), nulle si non évaluée.
    - ``ai_confidence`` : score de confiance du modèle (0..1). Ce n'est PAS la gravité.
    - ``source`` : « user » (signalement humain) ou « ai » (détection IA).
    - ``status`` : « unverified » tant qu'aucune personne n'a vérifié.
    - ``is_demo`` : exemple de démonstration (scripts/seed_demo.py), jamais une donnée réelle.
    """

    __tablename__ = "reports"

    id = db.Column(db.Integer, primary_key=True)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    damage_type = db.Column(db.String(32), nullable=False, index=True)
    severity = db.Column(db.String(16), nullable=True, index=True)
    status = db.Column(db.String(16), nullable=False, default="unverified", index=True)
    source = db.Column(db.String(16), nullable=False, default="user")
    ai_confidence = db.Column(db.Float, nullable=True)
    detection_box = db.Column(db.JSON, nullable=True)  # {"x1","y1","x2","y2"} en pixels de la photo stockée
    description = db.Column(db.Text, nullable=True)
    photo_filename = db.Column(db.String(255), nullable=True)
    is_demo = db.Column(db.Boolean, nullable=False, default=False, server_default=false())
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow, index=True)

    def created_at_iso(self) -> str:
        return self.created_at.replace(microsecond=0).isoformat() + "Z"
