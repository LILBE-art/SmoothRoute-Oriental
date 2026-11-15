"""Teste le traitement sur une image avant toute intégration mobile.

    cd ai
    python -m smoothroad_ai.cli photo.jpg --weights weights/best.pt --out resultat.jpg
"""
import argparse
import json
import sys
from pathlib import Path

from .detector import Detector
from .draw import draw_detections
from .errors import ModelUnavailableError


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Détecte les dégradations routières sur une image.")
    parser.add_argument("image", type=Path)
    parser.add_argument("--weights", type=Path, required=True, help="Poids YOLOv8 (.pt) entraînés")
    parser.add_argument("--conf", type=float, default=0.25)
    parser.add_argument("--out", type=Path, help="Image annotée de sortie")
    args = parser.parse_args(argv)

    if not args.image.is_file():
        print(f"Image introuvable : {args.image}", file=sys.stderr)
        return 2
    import cv2

    image = cv2.imread(str(args.image))
    if image is None:
        print(f"Image illisible : {args.image}", file=sys.stderr)
        return 2
    try:
        result = Detector(args.weights, conf=args.conf).detect_image(image)
    except ModelUnavailableError as exc:
        print(f"Modèle indisponible : {exc}", file=sys.stderr)
        return 3

    print(json.dumps(result.to_dict(), indent=2, ensure_ascii=False))
    if args.out:
        cv2.imwrite(str(args.out), draw_detections(image, result.detections))
        print(f"Image annotée : {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
