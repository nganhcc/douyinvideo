#!/usr/bin/env python3
"""Verify the exact detector and recognizer files used in local trials."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / '.models' / 'paddleocr'
FILES = {
    'PP-OCRv5_server_det': {
        'inference.pdiparams': '183146fe9d9910352f68482f623bcbbb9fa7b9e8fa1463b9ad288cef00524d2d',
        'inference.json': 'af5876933d8806a1b50d895867e0781e135cd92ff37381992828fc8d1b842d28',
        'inference.yml': '28fb721efc3634fc8aa677e474b9602cb815a91cf569ef357a7a553d7b3ce685',
        'config.json': '436bf19010fe3879477e8599a870a0ec8ccd14ca39056805ec4ed20ab318ec04',
    },
    'PP-OCRv5_server_rec': {
        'inference.pdiparams': '63853f062a5f4089befc16f565a68277618e0da5cb45468b49d11079de0ada77',
        'inference.json': '8e6e12e5d42531840310977fffb58165bf889fc5061408c5a8afdb6985f47fcb',
        'inference.yml': '2c719dba044c4e2228aef8ff92f5f575394d75d24c16de096a33b7cfd902f66d',
        'config.json': '6a780e213d7a830058ae1b6899c62cc13ca9c1f0f04ae39a27ebb2610fae7c51',
    },
}
for model, files in FILES.items():
    for name, expected in files.items():
        path = ROOT / model / name
        with path.open('rb') as source:
            actual = hashlib.file_digest(source, 'sha256').hexdigest()
        if actual != expected:
            raise SystemExit(f'SHA-256 không khớp: {path}')
print('SHA-256 model OCR hợp lệ')
