#!/usr/bin/env python3
"""Extract timed OCR boxes using locally prepared PaddleOCR models."""
import json
import os
from pathlib import Path
import subprocess
import sys


def main():
    video, duration, directory = sys.argv[1:]
    model_root = Path(os.environ.get('TTVIDEO_OCR_MODELS', '.models/paddleocr'))
    detector = model_root / 'PP-OCRv5_server_det'
    recognizer = model_root / 'PP-OCRv5_server_rec'
    if not all((path / 'inference.json').is_file() and (path / 'inference.pdiparams').is_file() for path in (detector, recognizer)):
        raise RuntimeError(f'Thiếu model PaddleOCR tại {model_root}; cần chuẩn bị model local')
    os.environ['PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK'] = 'True'
    os.environ['HF_HUB_OFFLINE'] = '1'
    from PIL import Image, ImageStat
    from paddleocr import PaddleOCR
    ocr = PaddleOCR(text_detection_model_dir=str(detector), text_recognition_model_dir=str(recognizer),
                    use_doc_orientation_classify=False, use_doc_unwarping=False, use_textline_orientation=False)
    frames = Path(directory) / 'ocr-frames'
    frames.mkdir()
    subprocess.run(['ffmpeg', '-v', 'error', '-i', video, '-vf', 'fps=4', str(frames / '%06d.png')], check=True)
    results = []
    for index, path in enumerate(sorted(frames.glob('*.png'))):
        result = ocr.predict(str(path))[0]
        with Image.open(path) as image:
            # Flat frames provide independent evidence of absence of visible text.
            spread = ImageStat.Stat(image.convert('RGB')).extrema
            blank = all(hi - lo <= 6 for lo, hi in spread)
        results.append({'time': (index + .5) / 4, 'blank': blank, 'boxes': [
            {'text': text, 'box': [int(n) for n in box]}
            for text, box in zip(result['rec_texts'], result['rec_boxes'])
        ]})
    print(json.dumps(results, ensure_ascii=False))


if __name__ == '__main__':
    main()
