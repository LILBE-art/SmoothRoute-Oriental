"""Évaluation d'un modèle sur le jeu de validation. Seuls les chiffres calculés sont affichés.

    cd ai
    python -m smoothroad_ai.evaluate --weights weights/best.pt --data ../data/processed/rdd2022_yolo/data.yaml
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Évalue un modèle YOLOv8 (précision, rappel, mAP).")
    parser.add_argument("--weights", type=Path, required=True)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--split", default="val")
    parser.add_argument("--out", type=Path, default=Path("metrics.json"))
    args = parser.parse_args(argv)

    from ultralytics import YOLO

    model = YOLO(str(args.weights))
    metrics = model.val(data=str(args.data), imgsz=args.imgsz, split=args.split)
    names = metrics.names
    per_class = {
        str(names[int(cls)]): float(ap)
        for cls, ap in zip(metrics.box.ap_class_index, metrics.box.maps[metrics.box.ap_class_index])
    }
    report = {
        "weights": str(args.weights),
        "data": str(args.data),
        "split": args.split,
        "precision": float(metrics.box.mp),
        "recall": float(metrics.box.mr),
        "mAP50": float(metrics.box.map50),
        "mAP50-95": float(metrics.box.map),
        "mAP50-95_per_class": per_class,
    }
    args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
