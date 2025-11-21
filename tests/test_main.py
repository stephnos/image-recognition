from pathlib import Path
from unittest.mock import MagicMock

from PIL import Image

from garage_opener.config import Config
from garage_opener.detection import Detection
from garage_opener.lpr import load_allowlist
from garage_opener.main import process_motion_event
from garage_opener.safety import SafetyEvaluator


def _vehicle(score: float = 0.9):
    return [Detection(class_id=2, label="car", score=score)]


def _setup(tmp_path: Path, plate: str):
    allowlist_path = tmp_path / "plates.txt"
    allowlist_path.write_text("EXAMPLE1\n")
    allowlist = load_allowlist(allowlist_path)

    cfg = Config(min_confirm_frames=2, frame_interval_seconds=0, auto_close=False)

    camera = MagicMock()
    camera.capture_frame.return_value = Image.new("RGB", (64, 64))

    detector = MagicMock()
    detector.has_vehicle.return_value = (True, _vehicle())

    plate_reader = MagicMock()
    plate_reader.read_plate.return_value = plate

    garage = MagicMock()

    return cfg, camera, detector, plate_reader, allowlist, garage


def test_process_opens_for_authorized_vehicle(tmp_path: Path):
    cfg, camera, detector, plate_reader, allowlist, garage = _setup(tmp_path, "EXAMPLE1")
    opened = process_motion_event(
        cfg,
        camera,
        detector,
        plate_reader,
        allowlist,
        garage,
        SafetyEvaluator(min_frames=2),
    )
    assert opened
    garage.pulse_button.assert_called_once()


def test_process_stays_closed_wrong_plate(tmp_path: Path):
    cfg, camera, detector, plate_reader, allowlist, garage = _setup(tmp_path, "WRONG99")
    opened = process_motion_event(
        cfg,
        camera,
        detector,
        plate_reader,
        allowlist,
        garage,
        SafetyEvaluator(min_frames=2),
    )
    assert not opened
    garage.pulse_button.assert_not_called()
