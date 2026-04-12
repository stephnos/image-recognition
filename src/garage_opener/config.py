"""Load configuration from YAML file and environment overrides."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


def _env_int(key: str, default: int) -> int:
    raw = os.environ.get(key)
    return int(raw) if raw is not None else default


def _env_float(key: str, default: float) -> float:
    raw = os.environ.get(key)
    return float(raw) if raw is not None else default


@dataclass
class Config:
    """Runtime settings for the garage opener."""

    log_level: str = "INFO"
    log_file: str | None = "logs/garage_opener.log"

    motion_pin: int = 4
    relay_pin: int = 26
    relay_pulse_seconds: float = 2.0

    camera_resolution: tuple[int, int] = (640, 480)
    camera_backend: str = "picamera2"  # picamera2 | picamera

    model_path: str = "models/detect.tflite"
    labels_path: str = "models/coco_labels.txt"
    detection_threshold: float = 0.4
    vehicle_labels: tuple[str, ...] = ("car", "truck")

    allowlist_path: str = "authorized_plates.txt"
    lpr_engine: str = "tesseract"  # tesseract | easyocr

    min_confirm_frames: int = 3
    frame_interval_seconds: float = 0.5
    plate_roi: tuple[float, float, float, float] | None = None

    auto_close: bool = True
    close_delay_seconds: int = 60

    poll_interval_seconds: float = 10.0

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Config:
        cam = data.get("camera", {})
        res = cam.get("resolution", [640, 480])
        roi = data.get("plate_roi")
        vehicle = data.get("vehicle_labels", ["car", "truck"])
        return cls(
            log_level=data.get("log_level", "INFO"),
            log_file=data.get("log_file"),
            motion_pin=data.get("motion_pin", 4),
            relay_pin=data.get("relay_pin", 26),
            relay_pulse_seconds=float(data.get("relay_pulse_seconds", 2.0)),
            camera_resolution=(int(res[0]), int(res[1])),
            camera_backend=cam.get("backend", "picamera2"),
            model_path=data.get("model_path", "models/detect.tflite"),
            labels_path=data.get("labels_path", "models/coco_labels.txt"),
            detection_threshold=float(data.get("detection_threshold", 0.4)),
            vehicle_labels=tuple(vehicle),
            allowlist_path=data.get("allowlist_path", "authorized_plates.txt"),
            lpr_engine=data.get("lpr_engine", "tesseract"),
            min_confirm_frames=int(data.get("min_confirm_frames", 3)),
            frame_interval_seconds=float(data.get("frame_interval_seconds", 0.5)),
            plate_roi=tuple(roi) if roi else None,
            auto_close=data.get("auto_close", True),
            close_delay_seconds=int(data.get("close_delay_seconds", 60)),
            poll_interval_seconds=float(data.get("poll_interval_seconds", 10.0)),
        )

    def apply_env_overrides(self) -> None:
        self.motion_pin = _env_int("GARAGE_MOTION_PIN", self.motion_pin)
        self.relay_pin = _env_int("GARAGE_RELAY_PIN", self.relay_pin)
        self.detection_threshold = _env_float(
            "GARAGE_DETECTION_THRESHOLD", self.detection_threshold
        )
        if allowlist := os.environ.get("GARAGE_ALLOWLIST"):
            self.allowlist_path = allowlist
        if model := os.environ.get("GARAGE_MODEL"):
            self.model_path = model


def load_config(path: str | Path | None = None) -> Config:
    path = Path(path or os.environ.get("GARAGE_CONFIG", "config.yaml"))
    data: dict[str, Any] = {}
    if path.is_file():
        with path.open(encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
    cfg = Config.from_dict(data)
    cfg.apply_env_overrides()
    return cfg


def resolve_path(base: Path, relative: str) -> Path:
    p = Path(relative)
    return p if p.is_absolute() else (base / p).resolve()
