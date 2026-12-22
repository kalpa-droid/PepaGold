#!/usr/bin/env bash
# setup_piper_github.sh — Installs native GitHub rhasspy/piper neural IPA engine + ES/EN voices
# Source repo: https://github.com/rhasspy/piper (MIT License)
set -euo pipefail

PIPER_HOME="${PIPER_HOME:-/home/mappo/.gemini/antigravity/brain/928f0553-aa3f-49a7-b769-d752efb0c6a4/scratch/piper}"
mkdir -p "$PIPER_HOME/voices"

if [ ! -x "$PIPER_HOME/piper/piper" ]; then
  echo "[piper] Downloading rhasspy/piper (Linux x86_64) from GitHub..."
  curl -sL "https://github.com/rhasspy/piper/releases/download/2023.11.14-2/piper_linux_x86_64.tar.gz" -o "$PIPER_HOME/piper.tar.gz"
  tar -xzf "$PIPER_HOME/piper.tar.gz" -C "$PIPER_HOME"
  rm -f "$PIPER_HOME/piper.tar.gz"
fi

BASE_HF="https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0"
download_voice() {
  local rel="$1"
  local name="$2"
  if [ ! -f "$PIPER_HOME/voices/$name.onnx" ]; then
    echo "[piper] Downloading voice $name..."
    curl -sL "$BASE_HF/$rel/$name.onnx" -o "$PIPER_HOME/voices/$name.onnx"
    curl -sL "$BASE_HF/$rel/$name.onnx.json" -o "$PIPER_HOME/voices/$name.onnx.json"
  fi
  # Generate raw-IPA config (phoneme_type = "text") for direct IPA phoneme synthesis
  python3 -c "
import json, pathlib
p = pathlib.Path('$PIPER_HOME/voices/$name.onnx.json')
cfg = json.loads(p.read_text())
cfg['phoneme_type'] = 'text'
pathlib.Path('$PIPER_HOME/voices/$name-raw.onnx.json').write_text(json.dumps(cfg))
"
}

download_voice "en/en_US/amy/medium" "en_US-amy-medium"
download_voice "es/es_MX/claude/high" "es_MX-claude-high"
echo "[piper] Ready at $PIPER_HOME"
