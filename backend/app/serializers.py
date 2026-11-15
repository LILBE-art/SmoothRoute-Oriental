from __future__ import annotations

from flask import url_for

from .models import Report


def serialize_report(report: Report) -> dict:
    photo_url = None
    if report.photo_filename:
        photo_url = url_for("api.get_upload", filename=report.photo_filename, _external=True)
    return {
        "id": report.id,
        "latitude": report.latitude,
        "longitude": report.longitude,
        "damage_type": report.damage_type,
        "severity": report.severity,
        "status": report.status,
        "source": report.source,
        "ai_confidence": report.ai_confidence,
        "detection_box": report.detection_box,
        "description": report.description,
        "photo_url": photo_url,
        "is_demo": report.is_demo,
        "created_at": report.created_at_iso(),
    }
