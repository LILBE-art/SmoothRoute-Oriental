import io

from app.extensions import db
from app.models import Report

from conftest import make_image_bytes, valid_report


def _add(app, **fields):
    defaults = dict(latitude=34.4, longitude=-2.9, damage_type="pothole", source="user", status="unverified")
    defaults.update(fields)
    with app.app_context():
        report = Report(**defaults)
        db.session.add(report)
        db.session.commit()
        return report.id


# ------------------------------------------------------------------ POST /api/reports
def test_create_report_json_minimal(client):
    response = client.post("/api/reports", json=valid_report())
    assert response.status_code == 201
    body = response.get_json()
    assert response.headers["Location"] == f"/api/reports/{body['id']}"
    assert body["source"] == "user"
    assert body["status"] == "unverified"
    assert body["severity"] is None
    assert body["ai_confidence"] is None
    assert body["photo_url"] is None
    assert body["is_demo"] is False
    assert body["created_at"].endswith("Z")


def test_create_report_ignores_server_controlled_fields(client):
    payload = valid_report(source="ai", status="verified", ai_confidence=0.99, is_demo=True)
    body = client.post("/api/reports", json=payload).get_json()
    assert body["source"] == "user"
    assert body["status"] == "unverified"
    assert body["ai_confidence"] is None
    assert body["is_demo"] is False


def test_create_report_with_severity_and_description(client):
    body = client.post(
        "/api/reports", json=valid_report(severity="high", description="  Profond  ")
    ).get_json()
    assert body["severity"] == "high"
    assert body["description"] == "Profond"


def test_create_report_multipart_with_photo(client, jpeg_bytes):
    data = {k: str(v) for k, v in valid_report().items()}
    data["photo"] = (io.BytesIO(jpeg_bytes), "photo.jpg")
    response = client.post("/api/reports", data=data, content_type="multipart/form-data")
    assert response.status_code == 201
    photo_url = response.get_json()["photo_url"]
    assert photo_url.endswith(".jpg")
    served = client.get(photo_url.split("localhost", 1)[1])
    assert served.status_code == 200
    assert served.mimetype == "image/jpeg"


def test_create_report_accepts_decimal_comma_in_form(client):
    data = {"latitude": "34,407", "longitude": "-2,897", "damage_type": "pothole"}
    response = client.post("/api/reports", data=data)
    assert response.status_code == 201
    assert response.get_json()["latitude"] == 34.407


def test_create_report_validation_errors(client):
    response = client.post(
        "/api/reports",
        json={"latitude": 95, "longitude": "abc", "damage_type": "volcano", "severity": "huge"},
    )
    assert response.status_code == 400
    error = response.get_json()["error"]
    assert error["code"] == "validation_error"
    assert set(error["details"]) == {"latitude", "longitude", "damage_type", "severity"}


def test_create_report_missing_fields(client):
    response = client.post("/api/reports", json={})
    assert response.status_code == 400
    assert set(response.get_json()["error"]["details"]) == {"latitude", "longitude", "damage_type"}


def test_create_report_invalid_json_body(client):
    response = client.post("/api/reports", data="[1, 2]", content_type="application/json")
    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "invalid_json"


def test_create_report_rejects_non_image_photo(client):
    data = {k: str(v) for k, v in valid_report().items()}
    data["photo"] = (io.BytesIO(b"ceci n'est pas une image"), "x.jpg")
    response = client.post("/api/reports", data=data, content_type="multipart/form-data")
    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "invalid_image"


def test_create_report_rejects_unsupported_image_format(client):
    data = {k: str(v) for k, v in valid_report().items()}
    data["photo"] = (io.BytesIO(make_image_bytes("GIF")), "x.gif")
    response = client.post("/api/reports", data=data, content_type="multipart/form-data")
    assert response.status_code == 415


def test_create_report_region_bbox_enforced(app, client):
    app.config["REGION_BBOX"] = (31.0, -5.0, 35.5, -0.9)
    ok = client.post("/api/reports", json=valid_report())
    assert ok.status_code == 201
    outside = client.post("/api/reports", json=valid_report(latitude=48.85, longitude=2.35))
    assert outside.status_code == 400
    assert "latitude" in outside.get_json()["error"]["details"]


# ------------------------------------------------------------------ GET /api/reports
def test_get_report(app, client):
    report_id = _add(app, description="test")
    response = client.get(f"/api/reports/{report_id}")
    assert response.status_code == 200
    assert response.get_json()["id"] == report_id


def test_get_report_not_found(client):
    response = client.get("/api/reports/999")
    assert response.status_code == 404
    assert response.get_json()["error"]["code"] == "report_not_found"


def test_list_excludes_demo_by_default(app, client):
    _add(app)
    _add(app, is_demo=True)
    assert client.get("/api/reports").get_json()["total"] == 1
    assert client.get("/api/reports?include_demo=true").get_json()["total"] == 2


def test_list_filters(app, client):
    _add(app, damage_type="pothole", severity="high", status="verified")
    _add(app, damage_type="pothole", severity=None)
    _add(app, damage_type="alligator_crack", severity="low", source="ai")

    def total(query):
        return client.get(f"/api/reports?{query}").get_json()["total"]

    assert total("damage_type=pothole") == 2
    assert total("severity=high") == 1
    assert total("severity=unknown") == 1
    assert total("status=verified") == 1
    assert total("source=ai") == 1
    assert total("damage_type=pothole&status=unverified") == 1


def test_list_bbox_and_pagination(app, client):
    for i in range(5):
        _add(app, latitude=34.0 + i, longitude=-2.9)
    body = client.get("/api/reports?bbox=33.5,-3.5,35.5,-2.0").get_json()
    assert body["total"] == 2  # lat 34 et 35
    page = client.get("/api/reports?limit=2&offset=1").get_json()
    assert page["total"] == 5
    assert len(page["items"]) == 2
    assert page["limit"] == 2 and page["offset"] == 1


def test_list_invalid_parameters(client):
    response = client.get("/api/reports?status=nope&limit=0&bbox=1,2")
    assert response.status_code == 400
    assert set(response.get_json()["error"]["details"]) == {"status", "limit", "bbox"}


# ------------------------------------------------------------------ statistics
def test_statistics(app, client):
    _add(app, damage_type="pothole", severity="high", status="verified")
    _add(app, damage_type="pothole", source="ai", ai_confidence=0.8)
    _add(app, damage_type="other", is_demo=True)
    stats = client.get("/api/statistics").get_json()
    assert stats["total"] == 2
    assert stats["by_damage_type"]["pothole"] == 2
    assert stats["by_damage_type"]["alligator_crack"] == 0
    assert stats["by_status"] == {"unverified": 1, "verified": 1, "rejected": 0}
    assert stats["by_source"] == {"user": 1, "ai": 1}
    assert stats["by_severity"]["unknown"] == 1
    assert stats["by_severity"]["high"] == 1
    with_demo = client.get("/api/statistics?include_demo=true").get_json()
    assert with_demo["total"] == 3


# ------------------------------------------------------------------ divers
def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.get_json()
    assert body["status"] == "ok"
    assert body["database"] == {"ok": True, "engine": "sqlite"}
    assert body["ai"]["available"] is False  # pas de poids dans les tests


def test_unknown_route_returns_json(client):
    response = client.get("/api/nope")
    assert response.status_code == 404
    assert response.get_json()["error"]["code"] == "not_found"


def test_method_not_allowed_returns_json(client):
    response = client.delete("/api/reports")
    assert response.status_code == 405
    assert response.get_json()["error"]["code"] == "method_not_allowed"


def test_set_status_cli(app):
    report_id = _add(app)
    runner = app.test_cli_runner()
    result = runner.invoke(args=["set-status", str(report_id), "verified"])
    assert result.exit_code == 0
    with app.app_context():
        assert db.session.get(Report, report_id).status == "verified"
