"""Convertit RDD2022 (annotations Pascal VOC XML) au format YOLO.

Structure attendue après décompression de RDD2022 :

    <src>/<Pays>/train/images/*.jpg
    <src>/<Pays>/train/annotations/xmls/*.xml

    cd ai
    python -m smoothroad_ai.convert_rdd2022 --src ../data/raw/RDD2022 --out ../data/processed/rdd2022_yolo

Seules les classes de RDD_CLASSES (D00, D10, D20, D40) sont conservées ; les autres sont ignorées
et listées dans le résumé. Le sous-ensemble « test » de RDD2022 n'a pas d'annotations publiques :
« train » est découpé en train/val de façon déterministe (hachage du nom de fichier).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from .classes import RDD_CLASSES

IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png")


def parse_voc(path: Path):
    """Retourne (largeur, hauteur, [(nom, xmin, ymin, xmax, ymax), ...])."""
    root = ET.parse(path).getroot()
    size = root.find("size")
    if size is None or not size.findtext("width") or not size.findtext("height"):
        raise ValueError(f"{path} : balise <size> manquante.")
    width, height = int(float(size.findtext("width"))), int(float(size.findtext("height")))
    objects = []
    for obj in root.iter("object"):
        box = obj.find("bndbox")
        if box is None:
            continue
        try:
            coords = [float(box.findtext(tag)) for tag in ("xmin", "ymin", "xmax", "ymax")]
        except (TypeError, ValueError):
            continue
        objects.append(((obj.findtext("name") or "").strip(), *coords))
    return width, height, objects


def to_yolo_line(class_id, xmin, ymin, xmax, ymax, width, height):
    """Ligne YOLO « classe cx cy w h » normalisée, ou None si la boîte est vide/invalide."""
    if width <= 0 or height <= 0:
        return None
    x1, x2 = sorted((min(max(xmin, 0.0), width), min(max(xmax, 0.0), width)))
    y1, y2 = sorted((min(max(ymin, 0.0), height), min(max(ymax, 0.0), height)))
    if x2 - x1 <= 0 or y2 - y1 <= 0:
        return None
    cx, cy = (x1 + x2) / 2 / width, (y1 + y2) / 2 / height
    w, h = (x2 - x1) / width, (y2 - y1) / height
    return f"{class_id} {cx:.6f} {cy:.6f} {w:.6f} {h:.6f}"


def split_of(stem: str, country: str, val_ratio: float) -> str:
    digest = hashlib.sha1(f"{country}/{stem}".encode()).hexdigest()[:8]
    return "val" if int(digest, 16) / 16**8 < val_ratio else "train"


def convert(src: Path, out: Path, val_ratio: float = 0.1) -> dict:
    src, out = Path(src), Path(out)
    countries = sorted(p for p in src.iterdir() if (p / "train" / "annotations" / "xmls").is_dir()) if src.is_dir() else []
    if not countries:
        raise FileNotFoundError(f"Aucune annotation RDD2022 trouvée dans {src} (attendu <Pays>/train/annotations/xmls).")

    for split in ("train", "val"):
        (out / "images" / split).mkdir(parents=True, exist_ok=True)
        (out / "labels" / split).mkdir(parents=True, exist_ok=True)

    written, kept, ignored, stats = Counter(), Counter(), set(), Counter()
    for country_dir in countries:
        images_dir = country_dir / "train" / "images"
        for xml_path in sorted((country_dir / "train" / "annotations" / "xmls").glob("*.xml")):
            stem = xml_path.stem
            image_path = next((images_dir / f"{stem}{e}" for e in IMAGE_EXTENSIONS if (images_dir / f"{stem}{e}").is_file()), None)
            if image_path is None:
                stats["images_missing"] += 1
                continue
            try:
                width, height, objects = parse_voc(xml_path)
            except (ET.ParseError, ValueError):
                stats["annotations_unreadable"] += 1
                continue

            lines = []
            for name, *coords in objects:
                if name not in RDD_CLASSES:
                    ignored.add(name)
                    continue
                line = to_yolo_line(RDD_CLASSES.index(name), *coords, width, height)
                if line is None:
                    stats["boxes_invalid"] += 1
                    continue
                lines.append(line)
                kept[name] += 1

            split = split_of(stem, country_dir.name, val_ratio)
            target = f"{country_dir.name}_{stem}"
            shutil.copy2(image_path, out / "images" / split / f"{target}{image_path.suffix.lower()}")
            (out / "labels" / split / f"{target}.txt").write_text("\n".join(lines), encoding="utf-8")
            written[split] += 1

    names = "".join(f"  {i}: {name}\n" for i, name in enumerate(RDD_CLASSES))
    (out / "data.yaml").write_text(
        f"path: {out.resolve().as_posix()}\ntrain: images/train\nval: images/val\nnames:\n{names}", encoding="utf-8")

    summary = {
        "countries": [c.name for c in countries],
        "val_ratio": val_ratio,
        "images_written": dict(written),
        "boxes_kept_per_class": dict(kept),
        "classes_ignored": sorted(ignored),
        "stats": dict(stats),
    }
    (out / "conversion_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return summary


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--src", type=Path, required=True, help="Dossier RDD2022 (contient les dossiers par pays)")
    parser.add_argument("--out", type=Path, required=True, help="Dossier de sortie au format YOLO")
    parser.add_argument("--val-ratio", type=float, default=0.1)
    args = parser.parse_args(argv)
    print(json.dumps(convert(args.src, args.out, args.val_ratio), indent=2, ensure_ascii=False))
    print(f"Configuration d'entraînement : {args.out / 'data.yaml'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
