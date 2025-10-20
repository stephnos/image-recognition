from pathlib import Path

from garage_opener.detection import load_labels


def test_load_labels_coco():
    root = Path(__file__).resolve().parents[1]
    labels = load_labels(root / "models" / "coco_labels.txt")
    assert labels[2] == "car"
    assert labels[7] == "truck"
