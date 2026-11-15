"""Dessin des boîtes de détection, classes et scores de confiance sur une image."""
from __future__ import annotations

_COLORS = {  # BGR
    "pothole": (0, 0, 230),
    "longitudinal_crack": (0, 160, 255),
    "transverse_crack": (255, 160, 0),
    "alligator_crack": (200, 0, 200),
    "other": (160, 160, 160),
}


def draw_detections(image_bgr, detections):
    import cv2

    canvas = image_bgr.copy()
    thickness = max(2, round(max(canvas.shape[:2]) / 400))
    scale = max(0.5, max(canvas.shape[:2]) / 1600)
    for det in detections:
        x1, y1, x2, y2 = (int(v) for v in det.box)
        color = _COLORS.get(det.damage_type, _COLORS["other"])
        cv2.rectangle(canvas, (x1, y1), (x2, y2), color, thickness)
        label = f"{det.class_name} {det.confidence:.2f}"
        (tw, th), baseline = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, scale, thickness)
        top = max(y1 - th - baseline - 4, 0)
        cv2.rectangle(canvas, (x1, top), (x1 + tw + 6, top + th + baseline + 4), color, -1)
        cv2.putText(
            canvas, label, (x1 + 3, top + th + 1), cv2.FONT_HERSHEY_SIMPLEX, scale,
            (255, 255, 255), thickness, cv2.LINE_AA,
        )
    return canvas
