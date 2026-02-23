"""Main entry point: motion → capture → detect → LPR → safety → relay."""

from __future__ import annotations

import logging
import sys
import time
from pathlib import Path

from garage_opener.camera import create_camera
from garage_opener.config import Config, load_config, resolve_path
from garage_opener.detection import TfliteDetector, create_detector
from garage_opener.garage import GarageRelay
from garage_opener.gpio_control import MotionSensor
from garage_opener.lpr import create_plate_reader, is_authorized, load_allowlist
from garage_opener.safety import SafetyEvaluator


def setup_logging(cfg: Config) -> None:
    handlers: list[logging.Handler] = [logging.StreamHandler(sys.stdout)]
    if cfg.log_file:
        log_path = Path(cfg.log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(log_path))
    logging.basicConfig(
        level=getattr(logging, cfg.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=handlers,
    )


def _base_dir() -> Path:
    return Path.cwd()


def build_components(cfg: Config):
    base = _base_dir()
    logger = logging.getLogger(__name__)

    allowlist = load_allowlist(resolve_path(base, cfg.allowlist_path))
    if not allowlist:
        logger.warning("Allowlist empty or missing: %s", cfg.allowlist_path)

    motion = MotionSensor(cfg.motion_pin)
    camera = create_camera(cfg.camera_backend, cfg.camera_resolution)
    plate_reader = create_plate_reader(cfg.lpr_engine, cfg.plate_roi)

    model_path = resolve_path(base, cfg.model_path)
    labels_path = resolve_path(base, cfg.labels_path)
    detector = create_detector(
        model_path,
        labels_path,
        cfg.detection_threshold,
        cfg.vehicle_labels,
    )
    garage = GarageRelay(cfg.relay_pin, cfg.relay_pulse_seconds)
    safety = SafetyEvaluator(min_frames=cfg.min_confirm_frames)

    return motion, camera, detector, plate_reader, allowlist, garage, safety


def process_motion_event(
    cfg: Config,
    camera,
    detector: TfliteDetector,
    plate_reader,
    allowlist: frozenset[str],
    garage: GarageRelay,
    safety: SafetyEvaluator,
) -> bool:
    """Capture frames after motion; return True if door was opened."""
    logger = logging.getLogger(__name__)
    safety.reset()

    for i in range(cfg.min_confirm_frames):
        frame = camera.capture_frame()
        has_vehicle, vehicles = detector.has_vehicle(frame)
        plate = plate_reader.read_plate(frame)
        authorized = is_authorized(plate, allowlist)

        logger.info(
            "frame=%s vehicle=%s vehicles=%s plate=%s authorized=%s",
            i + 1,
            has_vehicle,
            [(v.label, round(v.score, 2)) for v in vehicles],
            plate,
            authorized,
        )

        safety.add_frame(has_vehicle, vehicles, plate, authorized)

        if i < cfg.min_confirm_frames - 1:
            time.sleep(cfg.frame_interval_seconds)

    ok, reason = safety.should_open()
    logger.info("safety decision: open=%s reason=%s", ok, reason)

    if not ok:
        return False

    garage.pulse_button()
    if cfg.auto_close and cfg.close_delay_seconds > 0:
        logger.info("waiting %ss before auto-close", cfg.close_delay_seconds)
        time.sleep(cfg.close_delay_seconds)
        garage.pulse_button()
    return True


def run_loop(cfg: Config | None = None) -> None:
    cfg = cfg or load_config()
    setup_logging(cfg)
    logger = logging.getLogger(__name__)
    logger.info(
        "starting garage opener camera=%s lpr=%s",
        cfg.camera_backend,
        cfg.lpr_engine,
    )

    motion, camera, detector, plate_reader, allowlist, garage, safety = build_components(
        cfg
    )

    try:
        while True:
            logger.debug("waiting for motion...")
            motion.wait_for_motion()
            try:
                process_motion_event(
                    cfg, camera, detector, plate_reader, allowlist, garage, safety
                )
            except Exception:
                logger.exception("processing failed; door stays closed")
            time.sleep(cfg.poll_interval_seconds)
    except KeyboardInterrupt:
        logger.info("shutting down")
    finally:
        camera.close()
        motion.close()
        garage.cleanup()


def run() -> None:
    run_loop()


if __name__ == "__main__":
    run()
