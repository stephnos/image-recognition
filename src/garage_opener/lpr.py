"""Read plates and check authorized_plates.txt."""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from pathlib import Path

from PIL import Image


def normalize_plate(text: str) -> str:
    """Strip spaces/punctuation and uppercase for comparison."""
    return re.sub(r"[^A-Z0-9]", "", text.upper())


def load_allowlist(path: Path) -> frozenset[str]:
    plates: set[str] = set()
    if not path.is_file():
        return frozenset()
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            plates.add(normalize_plate(line))
    return frozenset(plates)


_PLATE_PATTERN = re.compile(r"[A-Z0-9]{5,8}")


def extract_plate_candidates(text: str) -> list[str]:
    upper = text.upper()
    found = _PLATE_PATTERN.findall(upper)
    normalized = normalize_plate(text)
    if 5 <= len(normalized) <= 8 and normalized not in found:
        found.append(normalized)
    return found or ([normalized] if len(normalized) >= 5 else [])


class PlateReader(ABC):
    @abstractmethod
    def read_plate(self, image: Image.Image) -> str | None: ...


class TesseractPlateReader(PlateReader):
    def __init__(self, roi: tuple[float, float, float, float] | None = None) -> None:
        import pytesseract

        self._pytesseract = pytesseract
        self._roi = roi

    def read_plate(self, image: Image.Image) -> str | None:
        crop = _apply_roi(image, self._roi)
        text = self._pytesseract.image_to_string(
            crop, config="--psm 7 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
        )
        candidates = extract_plate_candidates(text)
        return candidates[0] if candidates else None


class EasyOcrPlateReader(PlateReader):
    def __init__(self, roi: tuple[float, float, float, float] | None = None) -> None:
        import easyocr

        self._reader = easyocr.Reader(["en"], gpu=False)
        self._roi = roi

    def read_plate(self, image: Image.Image) -> str | None:
        crop = _apply_roi(image, self._roi)
        import numpy as np

        results = self._reader.readtext(np.asarray(crop))
        texts = [normalize_plate(r[1]) for r in results if len(r) > 1]
        for t in texts:
            if 5 <= len(t) <= 8:
                return t
        return texts[0] if texts else None


def _apply_roi(
    image: Image.Image, roi: tuple[float, float, float, float] | None
) -> Image.Image:
    if not roi:
        return image
    w, h = image.size
    x1, y1, x2, y2 = roi
    box = (int(x1 * w), int(y1 * h), int(x2 * w), int(y2 * h))
    return image.crop(box)


def create_plate_reader(
    engine: str,
    roi: tuple[float, float, float, float] | None = None,
) -> PlateReader:
    if engine == "tesseract":
        return TesseractPlateReader(roi)
    if engine == "easyocr":
        return EasyOcrPlateReader(roi)
    raise ValueError(f"Unknown LPR engine: {engine!r} (use tesseract or easyocr)")


def is_authorized(plate: str | None, allowlist: frozenset[str]) -> bool:
    if not plate or not allowlist:
        return False
    return normalize_plate(plate) in allowlist
