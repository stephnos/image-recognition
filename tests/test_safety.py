from garage_opener.detection import Detection
from garage_opener.safety import SafetyEvaluator


def _vehicle(score: float = 0.8):
    return [Detection(class_id=2, label="car", score=score)]


def test_requires_min_frames():
    ev = SafetyEvaluator(min_frames=3)
    ev.add_frame(True, _vehicle(), "EXAMPLE1", True)
    ok, reason = ev.should_open()
    assert not ok
    assert "need 3 frames" in reason


def test_opens_when_consistent():
    ev = SafetyEvaluator(min_frames=3)
    for _ in range(3):
        ev.add_frame(True, _vehicle(), "EXAMPLE1", True)
    ok, reason = ev.should_open()
    assert ok
    assert reason == "ok"


def test_rejects_without_vehicle():
    ev = SafetyEvaluator(min_frames=2)
    ev.add_frame(True, _vehicle(), "EXAMPLE1", True)
    ev.add_frame(False, [], "EXAMPLE1", True)
    ok, reason = ev.should_open()
    assert not ok
    assert "vehicle" in reason


def test_rejects_unauthorized_plate():
    ev = SafetyEvaluator(min_frames=2)
    ev.add_frame(True, _vehicle(), "WRONG", False)
    ev.add_frame(True, _vehicle(), "WRONG", False)
    ok, _ = ev.should_open()
    assert not ok


def test_rejects_inconsistent_plates():
    ev = SafetyEvaluator(min_frames=3)
    ev.add_frame(True, _vehicle(), "EXAMPLE1", True)
    ev.add_frame(True, _vehicle(), "XYZ9999", True)
    ev.add_frame(True, _vehicle(), "EXAMPLE1", True)
    ok, reason = ev.should_open()
    assert not ok
    assert "changed" in reason
