"""Require matching plates across several frames before opening."""

from __future__ import annotations

from dataclasses import dataclass, field

from garage_opener.detection import Detection


@dataclass
class FrameEvidence:
    vehicle_detected: bool
    vehicle_score: float
    plate: str | None
    plate_authorized: bool


@dataclass
class SafetyEvaluator:
    min_frames: int = 3
    _history: list[FrameEvidence] = field(default_factory=list)

    def reset(self) -> None:
        self._history.clear()

    def add_frame(
        self,
        vehicle_detected: bool,
        vehicles: list[Detection],
        plate: str | None,
        plate_authorized: bool,
    ) -> None:
        score = max((v.score for v in vehicles), default=0.0) if vehicles else 0.0
        self._history.append(
            FrameEvidence(
                vehicle_detected=vehicle_detected,
                vehicle_score=score,
                plate=plate,
                plate_authorized=plate_authorized,
            )
        )

    def should_open(self) -> tuple[bool, str]:
        if len(self._history) < self.min_frames:
            return False, f"need {self.min_frames} frames, have {len(self._history)}"

        recent = self._history[-self.min_frames :]

        if not all(f.vehicle_detected for f in recent):
            return False, "vehicle not present in all confirmation frames"

        if not all(f.plate_authorized for f in recent):
            return False, "authorized plate not stable across frames"

        plates = {f.plate for f in recent}
        if len(plates) != 1 or None in plates:
            return False, "plate read changed between frames"

        avg_score = sum(f.vehicle_score for f in recent) / len(recent)
        if avg_score < 0.35:
            return False, "vehicle detection confidence too low"

        # Single-frame spike: if only the last frame had a plate, reject.
        prior = self._history[:-self.min_frames]
        if prior and all(p.plate is None for p in prior[-2:]):
            return False, "plate showed up on the last frames only"

        return True, "ok"
