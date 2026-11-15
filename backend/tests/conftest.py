import io

import pytest
from PIL import Image

from app import create_app
from app.extensions import db


def make_image_bytes(fmt: str = "JPEG", size=(64, 48), color=(120, 120, 120)) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, color).save(buffer, format=fmt)
    return buffer.getvalue()


def valid_report(**overrides) -> dict:
    """Corps minimal valide. Coordonnées approximatives dans la zone de Taourirt (jeu de test)."""
    report = {"latitude": 34.407, "longitude": -2.897, "damage_type": "pothole"}
    report.update(overrides)
    return report


@pytest.fixture()
def app(tmp_path):
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'test.db'}",
        "UPLOAD_DIR": str(tmp_path / "uploads"),
        "AI_MODEL_PATH": "",
        "REGION_BBOX": None,
    })
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def jpeg_bytes() -> bytes:
    return make_image_bytes("JPEG")
