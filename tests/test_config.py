from pathlib import Path

from garage_opener.config import Config, load_config, resolve_path


def test_load_config_example():
    root = Path(__file__).resolve().parents[1]
    cfg = load_config(root / "config.example.yaml")
    assert cfg.camera_backend == "picamera2"
    assert cfg.lpr_engine == "tesseract"
    assert cfg.motion_pin == 4


def test_resolve_path_relative():
    base = Path("/tmp/project")
    assert resolve_path(base, "models/x.tflite") == (base / "models/x.tflite").resolve()


def test_env_override_motion_pin(monkeypatch):
    monkeypatch.setenv("GARAGE_MOTION_PIN", "17")
    cfg = Config(motion_pin=4)
    cfg.apply_env_overrides()
    assert cfg.motion_pin == 17
