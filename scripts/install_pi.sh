#!/usr/bin/env bash
# Run on Raspberry Pi OS.
set -euo pipefail

REPO_DIR="${1:-$HOME/image-recognition}"
cd "$REPO_DIR"

echo "==> System packages"
sudo apt-get update
sudo apt-get install -y \
  python3-venv python3-pip \
  libcamera-dev \
  tesseract-ocr \
  libtesseract-dev

echo "==> Python venv"
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -e ".[pi]"

if [[ ! -f config.yaml ]]; then
  cp config.example.yaml config.yaml
  echo "Created config.yaml — add your plates and plate_roi."
fi

if [[ ! -f authorized_plates.txt ]]; then
  cp authorized_plates.example.txt authorized_plates.txt
  echo "Created authorized_plates.txt — add your plates."
fi

mkdir -p logs models

echo "==> systemd unit (garage-opener.service)"
sudo tee /etc/systemd/system/garage-opener.service > /dev/null <<EOF
[Unit]
Description=Automatic Garage Opener
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$REPO_DIR
Environment=GARAGE_CONFIG=$REPO_DIR/config.yaml
ExecStart=$REPO_DIR/.venv/bin/garage-opener
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

echo "Done. Next steps:"
echo "  1. Place models/detect.tflite (see models/README.md)"
echo "  2. Edit config.yaml and authorized_plates.txt"
echo "  3. Test: source .venv/bin/activate && garage-opener"
echo "  4. Enable: sudo systemctl enable --now garage-opener"
