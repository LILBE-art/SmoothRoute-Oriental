"""Détecteur YOLOv8 : image -> classes, scores de confiance et boîtes.

Aucun poids n'est fourni dans le dépôt. Un modèle préentraîné générique ne détecte PAS
correctement les dégradations routières : il faut entraîner ou affiner un modèle (docs/ai-training.md).
Les dépendances lourdes (ultralytics/PyTorch, OpenCV) ne sont importées qu'au moment de s'en servir.
"""
from __future__ import annotations

import importlib.util
from dataclasses import dataclass, field
from pathlib import Path

from .classes import to_damage_type
from .errors import ModelUnavailableError


@dataclass
class Detection:
    class_id: int
    class_name: str
    damage_type: str
    confidence: float  # certitude du modèle (0..1) — PAS une gravité
    box: tuple  # (x1, y1, x2, y2) en pixels, coin haut-gauche / bas-droit

    def to_dict(self) -> dict:
        x1, y1, x2, y2 = self.box
        return {
            "class_id": self.class_id,
            "class_name": self.class_name,
            "damage_type": self.damage_type,
            "confidence": self.confidence,
            "box": {"x1": x1, "y1": y1, "x2": x2, "y2": y2},
        }


@dataclass
class DetectionResult:
    width: int
    height: int
    weights: str | None
    detections: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "image": {"width": self.width, "height": self.height},
            "model": {"weights": self.weights},
            "detections": [d.to_dict() for d in self.detections],
        }


class Detector:
    def __init__(self, weights_path, conf: float = 0.25, imgsz: int = 640, model=None):
        self.weights_path = Path(weights_path) if weights_path else None
        self.conf = conf
        self.imgsz = imgsz
        self._model = model  # injection possible (tests)

    # ------------------------------------------------------------------ état
    def availability(self):
        """(disponible, raison) sans charger le modèle."""
        if self._model is not None:
            return True, None
        if self.weights_path is None:
            return False, "Aucun poids configuré (variable AI_MODEL_PATH)."
        if not self.weights_path.is_file():
            return False, f"Poids du modèle introuvables : {self.weights_path}"
        if importlib.util.find_spec("ultralytics") is None:
            return False, "ultralytics n'est pas installé (pip install -r ai/requirements.txt)."
        return True, None

    def load(self):
        if self._model is None:
            available, reason = self.availability()
            if not available:
                raise ModelUnavailableError(reason)
            from ultralytics import YOLO

            try:
                self._model = YOLO(str(self.weights_path))
            except Exception as exc:  # noqa: BLE001
                raise ModelUnavailableError(f"Impossible de charger {self.weights_path} : {exc}") from exc
        return self._model

    # ------------------------------------------------------------------ détection
    def detect_bytes(self, data: bytes, conf: float | None = None) -> DetectionResult:
        self.load()  # lève ModelUnavailableError avant tout décodage
        import cv2
        import numpy as np

        image = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError("Image illisible ou format non supporté.")
        return self.detect_image(image, conf=conf)

    def detect_image(self, image, conf: float | None = None) -> DetectionResult:
        model = self.load()
        height, width = image.shape[:2]
        results = model.predict(image, conf=self.conf if conf is None else conf, imgsz=self.imgsz, verbose=False)
        result = results[0]
        boxes = result.boxes
        detections: list[Detection] = []
        if boxes is not None and len(boxes) > 0:
            names = result.names
            for xyxy, score, cls in zip(boxes.xyxy.tolist(), boxes.conf.tolist(), boxes.cls.tolist()):
                class_id = int(cls)
                class_name = str(names[class_id])
                detections.append(Detection(
                    class_id=class_id,
                    class_name=class_name,
                    damage_type=to_damage_type(class_name),
                    confidence=round(float(score), 4),
                    box=tuple(round(float(v), 1) for v in xyxy),
                ))
        detections.sort(key=lambda d: d.confidence, reverse=True)
        weights = self.weights_path.name if self.weights_path else None
        return DetectionResult(width=width, height=height, weights=weights, detections=detections)
