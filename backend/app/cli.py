"""Commandes `flask --app run <commande>`."""
import click

from .constants import STATUSES
from .extensions import db
from .models import Report


def register_cli(app):
    @app.cli.command("set-status")
    @click.argument("report_id", type=int)
    @click.argument("status", type=click.Choice(STATUSES))
    def set_status(report_id, status):
        """Change le statut de vérification d'un signalement (pas encore d'API admin)."""
        report = db.session.get(Report, report_id)
        if report is None:
            raise click.ClickException(f"Signalement {report_id} introuvable.")
        report.status = status
        db.session.commit()
        click.echo(f"Signalement {report_id} -> {status}")
