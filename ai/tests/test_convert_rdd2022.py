"""Test du convertisseur avec une mini-arborescence au format RDD2022 construite dans le test.

Les « images » sont des fichiers factices : le convertisseur ne fait que les copier.
Ce test vérifie le code de conversion, pas le jeu de données RDD2022 réel.
"""
import json

import pytest

from smoothroad_ai.convert_rdd2022 import convert, parse_voc, split_of, to_yolo_line

XML = """<annotation>
  <size><width>100</width><height>200</height><depth>3</depth></size>
  <object><name>D40</name><bndbox><xmin>10</xmin><ymin>20</ymin><xmax>50</xmax><ymax>120</ymax></bndbox></object>
  <object><name>D00</name><bndbox><xmin>0</xmin><ymin>0</ymin><xmax>100</xmax><ymax>200</ymax></bndbox></object>
  <object><name>D43</name><bndbox><xmin>1</xmin><ymin>1</ymin><xmax>9</xmax><ymax>9</ymax></bndbox></object>
  <object><name>D10</name><bndbox><xmin>30</xmin><ymin>30</ymin><xmax>30</xmax><ymax>60</ymax></bndbox></object>
</annotation>"""


def _make_country(root, country="Norway", stems=("a", "b")):
    images = root / country / "train" / "images"
    xmls = root / country / "train" / "annotations" / "xmls"
    images.mkdir(parents=True)
    xmls.mkdir(parents=True)
    for stem in stems:
        (images / f"{stem}.jpg").write_bytes(b"fake-image")
        (xmls / f"{stem}.xml").write_text(XML)


def test_to_yolo_line():
    assert to_yolo_line(3, 10, 20, 50, 120, 100, 200) == "3 0.300000 0.350000 0.400000 0.500000"
    assert to_yolo_line(0, 30, 30, 30, 60, 100, 200) is None  # largeur nulle
    assert to_yolo_line(0, -10, -10, 500, 500, 100, 200) == "0 0.500000 0.500000 1.000000 1.000000"  # borné


def test_parse_voc(tmp_path):
    path = tmp_path / "x.xml"
    path.write_text(XML)
    width, height, objects = parse_voc(path)
    assert (width, height) == (100, 200)
    assert [o[0] for o in objects] == ["D40", "D00", "D43", "D10"]


def test_parse_voc_rejects_missing_size(tmp_path):
    path = tmp_path / "bad.xml"
    path.write_text("<annotation></annotation>")
    with pytest.raises(ValueError):
        parse_voc(path)


def test_split_is_deterministic():
    assert split_of("img1", "Norway", 0.1) == split_of("img1", "Norway", 0.1)
    assert split_of("img1", "Norway", 1.0) == "val"
    assert split_of("img1", "Norway", 0.0) == "train"


def test_convert_end_to_end(tmp_path):
    src, out = tmp_path / "RDD2022", tmp_path / "yolo"
    _make_country(src)
    summary = convert(src, out, val_ratio=0.0)

    labels = sorted((out / "labels" / "train").glob("*.txt"))
    assert [p.name for p in labels] == ["Norway_a.txt", "Norway_b.txt"]
    lines = labels[0].read_text().strip().splitlines()
    assert lines == ["3 0.300000 0.350000 0.400000 0.500000", "0 0.500000 0.500000 1.000000 1.000000"]
    assert (out / "images" / "train" / "Norway_a.jpg").is_file()

    assert summary["classes_ignored"] == ["D43"]  # classe hors mapping, signalée
    assert summary["boxes_kept_per_class"] == {"D40": 2, "D00": 2}
    assert summary["stats"]["boxes_invalid"] == 2  # la boîte D10 de largeur nulle, x2 fichiers
    data_yaml = (out / "data.yaml").read_text()
    assert "0: D00" in data_yaml and "3: D40" in data_yaml
    assert json.loads((out / "conversion_summary.json").read_text())["images_written"] == {"train": 2}


def test_convert_without_annotations_fails(tmp_path):
    with pytest.raises(FileNotFoundError):
        convert(tmp_path, tmp_path / "out")
