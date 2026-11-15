"""Insère des signalements de DÉMONSTRATION (is_demo = true) autour de Taourirt.

Ces lignes sont des exemples pour tester l'application : leurs positions sont
générées, elles ne correspondent à AUCUNE dégradation réelle. Elles sont exclues
des listes et statistiques par défaut (paramètre include_demo=true pour les voir).

    python scripts/seed_demo.py           # ajoute les exemples
    python scripts/seed_demo.py --clear   # supprime uniquement les exemples
"""
from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app import create_app  # noqa: E402
from app.constants import DAMAGE_TYPES  # noqa: E402
from app.extensions import db  # noqa: E402
from app.models import Report  # noqa: E402

CENTER = (34.407, -2.897)  # Taourirt (approximatif)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--clear", action="store_true", help="supprime les exemples de démonstration")
    parser.add_argument("--count", type=int, default=8)
    args = parser.parse_args()

    app = create_app()
    with app.app_context():
        if args.clear:
            deleted = Report.query.filter_by(is_demo=True).delete()
            db.session.commit()
            print(f"{deleted} exemple(s) de démonstration supprimé(s).")
            return 0
        rng = random.Random(42)  # reproductible
        for _ in range(args.count):
            db.session.add(
                Report(
                    latitude=CENTER[0] + rng.uniform(-0.02, 0.02),
                    longitude=CENTER[1] + rng.uniform(-0.02, 0.02),
                    damage_type=rng.choice(DAMAGE_TYPES[:-1]),
                    severity=rng.choice(["low", "medium", "high", None]),
                    status="unverified",
                    source="user",
                    description="EXEMPLE DE DÉMONSTRATION — ne correspond à aucune dégradation réelle.",
                    is_demo=True,
                )
            )
        db.session.commit()
        print(f"{args.count} exemple(s) de démonstration ajouté(s) (is_demo=true).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
