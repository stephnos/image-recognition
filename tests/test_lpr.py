from pathlib import Path

from garage_opener.lpr import (
    extract_plate_candidates,
    is_authorized,
    load_allowlist,
    normalize_plate,
)


def test_normalize_plate():
    assert normalize_plate(" abc-1234 ") == "ABC1234"


def test_load_allowlist(tmp_path: Path):
    f = tmp_path / "plates.txt"
    f.write_text("# comment\nEXAMPLE1\nex-02\n")
    assert load_allowlist(f) == frozenset({"EXAMPLE1", "EX02"})


def test_is_authorized():
    allow = frozenset({"EXAMPLE1"})
    assert is_authorized("example 1", allow)
    assert not is_authorized("NOPE", allow)
    assert not is_authorized(None, allow)


def test_extract_candidates():
    assert "ABC12345" in extract_plate_candidates("Plate ABC12345")
