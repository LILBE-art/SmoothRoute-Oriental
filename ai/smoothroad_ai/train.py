"""Entraînement / affinage YOLOv8 (à faire de préférence sur GPU, par exemple Google Colab).

    cd ai
    python -m smoothroad_ai.train --data ../data/processed/rdd2022_yolo/data.yaml --epochs 50

L'évaluation se fait ensuite avec `python -m smoothroad_ai.evaluate` (voir docs/ai-training.md).
"""
import argparse


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Entraîne un modèle YOLOv8 de détection de dégradations.")
    parser.add_argument("--data", required=True, help="data.yaml produit par convert_rdd2022")
    parser.add_argument("--base", default="yolov8n.pt", help="Point de départ (téléchargé par Ultralytics)")
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--project", default="runs/smoothroad")
    parser.add_argument("--name", default="exp")
    args = parser.parse_args(argv)

    from ultralytics import YOLO  # import tardif : dépendance lourde

    YOLO(args.base).train(data=args.data, epochs=args.epochs, imgsz=args.imgsz, batch=args.batch,
                          project=args.project, name=args.name)
    print(f"Poids : {args.project}/{args.name}/weights/best.pt -> copiez-les vers ai/weights/best.pt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
