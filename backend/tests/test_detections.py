import io
from types import SimpleNamespace

from app.extensions import db
from app.models import Report


class FakeDetector:
    """Remplace le modèle YOLOv8 : aucune détection réelle n'est simulée comme « vraie »."""

    def detect_bytes(self, data, conf=None):
        self.last_conf = conf
        return SimpleNamespace(
            to_dict=lambda: {
                "image": {"width": 64, "height": 48},
                "model": {"weights": "fake.pt"},
                "detections": [
                    {
                        "class_id": 3,
                        "class_name": "D40",
                        "damage_type": "pothole",
                        "confidence": 0.81,
                        "box": {"x1": 1.0, "y1": 2.0, "x2": 30.0, "y2": 40.0},
                    }
                ],
            }
        )


def _install_fake(app):
    fake = FakeDetector()
    app.extensions.setdefault("smoothroad", {})["detector"] = fake
    return fake


def _post(client, jpeg_bytes, **form):
    data = {k: str(v) for k, v in form.items()}
    data["image"] = (io.BytesIO(jpeg_bytes), "photo.jpg")
    return client.post("/api/detections", data=data, content_type="multipart/form-data")


def test_detections_requires_image(client):
    response = client.post("/api/detections", data={}, content_type="multipart/form-data")
    assert response.status_code == 400
    assert "image" in response.get_json()["error"]["details"]


def test_detections_without_weights_returns_503(client, jpeg_bytes):
    response = _post(client, jpeg_bytes)
    assert response.status_code == 503
    assert response.get_json()["error"]["code"] == "model_unavailable"


def test_detections_without_saving(app, client, jpeg_bytes):
    fake = _install_fake(app)
    response = _post(client, jpeg_bytes, conf=0.4)
    assert response.status_code == 200
    body = response.get_json()
    assert body["detections"][0]["damage_type"] == "pothole"
    assert body["saved_reports"] == []
    assert "gravité" in body["notice"]
    assert fake.last_conf == 0.4
    with app.app_context():
        assert db.session.query(Report).count() == 0


def test_detections_save_creates_unverified_ai_reports_without_severity(app, client, jpeg_bytes):
    _install_fake(app)
    response = _post(client, jpeg_bytes, save="true", latitude=34.407, longitude=-2.897)
    assert response.status_code == 200
    saved = response.get_json()["saved_reports"]
    assert len(saved) == 1
    report = saved[0]
    assert report["source"] == "ai"
    assert report["status"] == "unverified"
    assert report["ai_confidence"] == 0.81
    assert report["severity"] is None  # la confiance du modèle n'est pas une gravité
    assert report["detection_box"]["x2"] == 30.0
    assert report["photo_url"].endswith(".jpg")


def test_detections_save_requires_coordinates(app, client, jpeg_bytes):
    _install_fake(app)
    response = _post(client, jpeg_bytes, save="true")
    assert response.status_code == 400
    assert set(response.get_json()["error"]["details"]) == {"latitude", "longitude"}


def test_detections_rejects_invalid_conf(app, client, jpeg_bytes):
    _install_fake(app)
    response = _post(client, jpeg_bytes, conf=5)
    assert response.status_code == 400


def test_detections_rejects_non_image(app, client):
    _install_fake(app)
    response = _post(client, b"pas une image")
    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "invalid_image"
