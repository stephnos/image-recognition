# Automatic Garage Opener

Raspberry Pi project: motion sensor wakes the camera, TensorFlow Lite looks for a car, Tesseract reads the plate against `authorized_plates.txt`, then a relay taps the garage button.

Three frames must agree (car + same plate) before the relay fires.

## Wiring

| Part | Pin |
|------|-----|
| PIR | GPIO 4 (BCM) |
| Relay | GPIO 26 (BCM), ~2 s low pulse |
| Camera | Pi camera module |

Relay goes to the opener’s low-voltage button terminals, not house mains.

## Install (Raspberry Pi)

```bash
bash scripts/install_pi.sh ~/image-recognition
```

1. Download `detect.tflite` — [models/README.md](models/README.md).
2. Copy `config.example.yaml` → `config.yaml`; tune `plate_roi` for your driveway.
3. Add plates to `authorized_plates.txt`.
4. Test relay + LED on a breadboard first.
5. `sudo systemctl enable --now garage-opener`

## Tests

Logic tests (plate normalization, safety rules, config) run with:

```bash
pip install -e ".[dev]"
pytest
```

## Layout

- `src/garage_opener/` — application code
- `tests/` — unit tests for logic modules
- `scripts/install_pi.sh` — Pi setup + systemd

## Safety

`safety.py` requires a car and the same authorized plate on three consecutive frames before opening.
