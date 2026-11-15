from types import SimpleNamespace

import pytest

from smoothroad_ai.classes import RDD_CLASSES, to_damage_type
from smoothroad_ai.detector import Detector
from smoothroad_ai.errors import ModelUnavailableError


def test_class_mapping():
    assert RDD_CLASSES == ("D00", "D10", "D20", "D40")
    assert to_damage_type("D40") == "pothole"
    assert to_damage_type("d00") == "longitudinal_crack"
    assert to_damage_type("D10") == "transverse_crack"
    assert to_damage_type("D20") == "alligator_crack"
    assert to_damage_type("Pothole") == "pothole"
    assert to_damage_type("quelque_chose") == "other"


def test_missing_weights_raise_clear_error(tmp_path):
    detector = Detector(tmp_path / "absent.pt")
    available, reason = detector.availability()
    assert available is False
    assert "absent.pt" in reason
    with pytest.raises(ModelUnavailableError, match="introuvables"):
        detector.detect_bytes(b"peu importe")


def test_no_weights_configured():
    with pytest.raises(ModelUnavailableError):
        Detector(None).load()


def test_detect_image_with_injected_model():
    np = pytest.importorskip("numpy")

    class FakeModel:
        names = {0: "D00", 3: "D40"}

        def predict(self, image, **kwargs):
            self.kwargs = kwargs
            boxes = SimpleNamespace(
                xyxy=np.array([[10.0, 20.0, 50.0, 60.0], [0.0, 0.0, 5.0, 5.0]]),
                conf=np.array([0.4, 0.9]),
                cls=np.array([0, 3]),
                __len__=None,
            )
            return [SimpleNamespace(boxes=_Boxes(boxes), names=self.names)]

    class _Boxes:
        def __init__(self, inner):
            self.xyxy, self.conf, self.cls = inner.xyxy, inner.conf, inner.cls

        def __len__(self):
            return len(self.conf)

    model = FakeModel()
    detector = Detector("faux.pt", conf=0.3, model=model)
    result = detector.detect_image(np.zeros((48, 64, 3), dtype=np.uint8), conf=0.5)

    assert model.kwargs["conf"] == 0.5
    assert (result.width, result.height) == (64, 48)
    assert [d.damage_type for d in result.detections] == ["pothole", "longitudinal_crack"]  # triées par score
    payload = result.to_dict()
    assert payload["detections"][0]["confidence"] == 0.9
    assert payload["detections"][0]["box"] == {"x1": 0.0, "y1": 0.0, "x2": 5.0, "y2": 5.0}
    assert "severity" not in payload["detections"][0]  # la confiance n'est pas une gravité


def test_detect_image_no_boxes():
    np = pytest.importorskip("numpy")

    class EmptyModel:
        names = {0: "D00"}

        def predict(self, image, **kwargs):
            class Boxes:
                def __len__(self):
                    return 0

            return [SimpleNamespace(boxes=Boxes(), names=self.names)]

    result = Detector("faux.pt", model=EmptyModel()).detect_image(np.zeros((10, 10, 3), dtype=np.uint8))
    assert result.detections == []
