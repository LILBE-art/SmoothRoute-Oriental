"""Plan B : crée les tables directement si `flask db upgrade` échoue."""
from app import create_app
from app.extensions import db

app = create_app()
with app.app_context():
    db.create_all()
    print("Tables créées.")
