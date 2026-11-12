#!/bin/sh
# Prepare OCR dependencies and pinned local models without using shared caches.
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
OCR_PYTHON=${PYTHON_FOR_OCR:-python3.11}
"$OCR_PYTHON" -c 'import sys; assert sys.version_info[:2] == (3, 11), "PaddleOCR setup requires Python 3.11"'
mkdir -p "$ROOT/.models/ocr-pip-cache" "$ROOT/.models/ocr-hf-cache" "$ROOT/.models/ocr-paddle-cache" "$ROOT/.models/ocr-xdg-cache"
export PIP_CACHE_DIR="$ROOT/.models/ocr-pip-cache"
export HF_HOME="$ROOT/.models/ocr-hf-cache"
export HF_HUB_CACHE="$HF_HOME/hub"
export HF_XET_CACHE="$HF_HOME/xet"
export HF_HUB_OFFLINE=0
export XDG_CACHE_HOME="$ROOT/.models/ocr-xdg-cache"
export PADDLE_PDX_CACHE_HOME="$ROOT/.models/ocr-paddle-cache"
export HF_HUB_DISABLE_IMPLICIT_TOKEN=1
"$OCR_PYTHON" -m venv "$ROOT/.venv-ocr"
"$ROOT/.venv-ocr/bin/python" -m pip install -r "$ROOT/requirements-ocr.txt"
"$ROOT/.venv-ocr/bin/hf" download PaddlePaddle/PP-OCRv5_server_det --revision ca867c897ecbca8873081573a802ad70d499cb94 --local-dir "$ROOT/.models/paddleocr/PP-OCRv5_server_det" 'config.json' 'inference.json' 'inference.pdiparams' 'inference.yml' 'README.md'
"$ROOT/.venv-ocr/bin/hf" download PaddlePaddle/PP-OCRv5_server_rec --revision b26c3587fda8da3c8ec0ce357214b4d661ff1558 --local-dir "$ROOT/.models/paddleocr/PP-OCRv5_server_rec" 'config.json' 'inference.json' 'inference.pdiparams' 'inference.yml' 'README.md'
"$ROOT/.venv-ocr/bin/python" "$ROOT/scripts/verify_ocr_models.py"
printf '%s\n' 'OCR đã sẵn sàng trong .venv-ocr và .models/paddleocr.'
