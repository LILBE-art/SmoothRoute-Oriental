"""Vérifie que les migrations Alembic s'appliquent et se défont sur une base vide."""
from flask_migrate import downgrade, upgrade
from sqlalchemy import inspect

from app import create_app
from app.extensions import db


def test_migrations_upgrade_and_downgrade(tmp_path):
    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'migrated.db'}",
            "UPLOAD_DIR": str(tmp_path / "uploads"),
        }
    )
    with app.app_context():
        upgrade()
        inspector = inspect(db.engine)
        assert "reports" in inspector.get_table_names()
        columns = {c["name"] for c in inspector.get_columns("reports")}
        assert {"latitude", "longitude", "severity", "ai_confidence", "is_demo"} <= columns
        downgrade(revision="base")
        assert "reports" not in inspect(db.engine).get_table_names()
        db.session.remove()
        db.engine.dispose()
