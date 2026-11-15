"""Endpoints REST de SmoothRoad Oriental (préfixe /api). Voir docs/api.md."""
from flask import Blueprint, current_app, jsonify, request, send_from_directory
from sqlalchemy import func, text

from . import ai_service
from .constants import DAMAGE_TYPES, SEVERITIES, SOURCES, STATUSES
from .errors import ApiError
from .extensions import db
from .images import normalize_image, read_upload, save_jpeg
from .models import Report
from .serializers import serialize_report
from .validation import (
    parse_bool,
    parse_confidence,
    read_coordinates,
    validate_list_params,
    validate_new_report,
)

api = Blueprint("api", __name__)

NOTICE = (
    "Le score de confiance mesure la certitude du modèle, pas la gravité de la dégradation. "
    "Les détections enregistrées restent « non vérifiées » jusqu'à contrôle par une personne."
)


@api.get("/health")
def health():
    try:
        db.session.execute(text("SELECT 1"))
        db_ok = True
    except Exception:  # noqa: BLE001 - on ne fait que signaler l'état
        db_ok = False
    available, reason = ai_service.availability(current_app)
    return jsonify({
        "status": "ok" if db_ok else "degraded",
        "database": {"ok": db_ok, "engine": db.engine.dialect.name},
        "ai": {"available": available, "reason": reason},
    })


@api.get("/reports")
def list_reports():
    params = validate_list_params(request.args)
    query = Report.query
    if not params["include_demo"]:
        query = query.filter(Report.is_demo.is_(False))
    for field in ("damage_type", "status", "source"):
        if field in params:
            query = query.filter(getattr(Report, field) == params[field])
    if "severity" in params:
        if params["severity"] == "unknown":
            query = query.filter(Report.severity.is_(None))
        else:
            query = query.filter(Report.severity == params["severity"])
    if "bbox" in params:
        south, west, north, east = params["bbox"]
        query = query.filter(Report.latitude.between(south, north), Report.longitude.between(west, east))

    total = query.count()
    items = (query.order_by(Report.created_at.desc(), Report.id.desc())
             .offset(params["offset"]).limit(params["limit"]).all())
    return jsonify({
        "total": total,
        "limit": params["limit"],
        "offset": params["offset"],
        "items": [serialize_report(r) for r in items],
    })


@api.get("/reports/<int:report_id>")
def get_report(report_id: int):
    report = db.session.get(Report, report_id)
    if report is None:
        raise ApiError(404, "report_not_found", "Signalement introuvable.")
    return jsonify(serialize_report(report))


@api.post("/reports")
def create_report():
    if request.mimetype in ("multipart/form-data", "application/x-www-form-urlencoded"):
        data = request.form
    else:
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise ApiError(400, "invalid_json", "Corps JSON invalide : un objet est attendu.")
    clean = validate_new_report(data, current_app.config.get("REGION_BBOX"))

    photo = request.files.get("photo")
    if photo is not None and photo.filename:
        _, jpeg = normalize_image(read_upload(photo))
        clean["photo_filename"] = save_jpeg(jpeg, current_app.config["UPLOAD_DIR"])

    report = Report(**clean, source="user", status="unverified")
    db.session.add(report)
    db.session.commit()
    response = jsonify(serialize_report(report))
    response.status_code = 201
    response.headers["Location"] = f"/api/reports/{report.id}"
    return response


@api.post("/detections")
def detect():
    """Analyse une image (multipart « image ») avec le modèle YOLOv8.

    Par défaut rien n'est enregistré. Avec save=true (+ latitude/longitude), chaque détection
    devient un signalement source « ai », statut « unverified », SANS gravité.
    """
    image = request.files.get("image")
    if image is None or not image.filename:
        raise ApiError(400, "validation_error", "Image manquante.", {"image": "Champ multipart obligatoire."})
    conf = parse_confidence(request.form.get("conf"))

    errors: dict = {}
    save = parse_bool(request.form.get("save"), "save", errors)
    latitude = longitude = None
    if save:
        latitude, longitude = read_coordinates(request.form, errors, current_app.config.get("REGION_BBOX"))
    if errors:
        raise ApiError(400, "validation_error", "Données invalides.", errors)

    _, jpeg = normalize_image(read_upload(image))  # l'IA et la photo stockée partagent le même référentiel

    detector = ai_service.get_detector(current_app)
    try:
        result = detector.detect_bytes(jpeg, conf=conf)
    except ai_service.model_unavailable_error() as exc:
        raise ApiError(503, "model_unavailable", str(exc)) from exc
    payload = result.to_dict()

    saved = []
    if save and payload["detections"]:
        filename = save_jpeg(jpeg, current_app.config["UPLOAD_DIR"])
        for det in payload["detections"]:
            report = Report(
                latitude=latitude, longitude=longitude, damage_type=det["damage_type"],
                severity=None,  # jamais déduite de la confiance
                status="unverified", source="ai", ai_confidence=det["confidence"],
                detection_box=det["box"], photo_filename=filename,
            )
            db.session.add(report)
            saved.append(report)
        db.session.commit()

    payload["saved_reports"] = [serialize_report(r) for r in saved]
    payload["notice"] = NOTICE
    return jsonify(payload)


@api.get("/statistics")
def statistics():
    errors: dict = {}
    include_demo = parse_bool(request.args.get("include_demo"), "include_demo", errors)
    if errors:
        raise ApiError(400, "validation_error", "Paramètres invalides.", errors)

    base = Report.query
    if not include_demo:
        base = base.filter(Report.is_demo.is_(False))

    def grouped(column, keys, none_key=None):
        counts = {key: 0 for key in keys}
        for value, n in base.with_entities(column, func.count(Report.id)).group_by(column).all():
            counts[none_key if value is None else value] = n
        return counts

    return jsonify({
        "total": base.count(),
        "include_demo": include_demo,
        "by_damage_type": grouped(Report.damage_type, DAMAGE_TYPES),
        "by_severity": grouped(Report.severity, (*SEVERITIES, "unknown"), none_key="unknown"),
        "by_status": grouped(Report.status, STATUSES),
        "by_source": grouped(Report.source, SOURCES),
    })


@api.get("/uploads/<path:filename>")
def get_upload(filename: str):
    return send_from_directory(current_app.config["UPLOAD_DIR"], filename)
