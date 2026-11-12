#!/usr/bin/env python3
"""Extract OCR and detector regions on every decoded video frame."""
import json
import os
from pathlib import Path
import subprocess
import sys


def intersects(a, b):
    left, top = max(a[0], b[0]), max(a[1], b[1])
    right, bottom = min(a[2], b[2]), min(a[3], b[3])
    return left < right and top < bottom


def main():
    video, duration, directory = sys.argv[1:]
    root = Path(__file__).resolve().parent
    model_root = Path(os.environ.get('TTVIDEO_OCR_MODELS', str(root / '.models/paddleocr')))
    detector = model_root / 'PP-OCRv5_server_det'
    recognizer = model_root / 'PP-OCRv5_server_rec'
    if not all((path / 'inference.json').is_file() and (path / 'inference.pdiparams').is_file() for path in (detector, recognizer)):
        raise RuntimeError(f'Thiếu model PaddleOCR tại {model_root}; cần chuẩn bị model local')
    os.environ['PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK'] = 'True'
    os.environ['PADDLE_PDX_CACHE_HOME'] = str(root / '.models/ocr-paddle-cache')
    os.environ['HF_HOME'] = str(root / '.models/ocr-hf-cache')
    os.environ['HF_HUB_CACHE'] = str(root / '.models/ocr-hf-cache/hub')
    os.environ['HF_XET_CACHE'] = str(root / '.models/ocr-hf-cache/xet')
    os.environ['XDG_CACHE_HOME'] = str(root / '.models/ocr-xdg-cache')
    os.environ['HF_HUB_OFFLINE'] = '1'
    import numpy as np
    from paddleocr import PaddleOCR
    ocr = PaddleOCR(text_detection_model_dir=str(detector), text_recognition_model_dir=str(recognizer),
                    use_doc_orientation_classify=False, use_doc_unwarping=False, use_textline_orientation=False)
    metadata = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
        'stream=width,height:frame=best_effort_timestamp_time', '-of', 'json', video], check=True, capture_output=True, text=True).stdout)
    stream = metadata['streams'][0]
    width, height = int(stream['width']), int(stream['height'])
    timestamps = [float(frame['best_effort_timestamp_time']) for frame in metadata['frames']]
    if not timestamps or any(b <= a for a, b in zip(timestamps, timestamps[1:])):
        raise RuntimeError('Timestamp frame không hợp lệ cho kiểm tra phụ đề gốc')
    first = timestamps[0]
    results = []
    command = ['ffmpeg', '-v', 'error', '-i', video, '-map', '0:v:0', '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'bgr24', 'pipe:1']
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
        try:
            for time in timestamps:
                data = proc.stdout.read(width * height * 3)
                if len(data) != width * height * 3:
                    raise RuntimeError('Không giải mã đủ frame để kiểm tra phụ đề gốc')
                result = ocr.predict(np.frombuffer(data, dtype=np.uint8).reshape(height, width, 3))[0]
                recognized = [{'text': text, 'box': [int(n) for n in box], 'confidence': float(score)}
                              for text, box, score in zip(result['rec_texts'], result['rec_boxes'], result['rec_scores'])]
                detected = []
                for poly in result['dt_polys']:
                    coords = np.asarray(poly)
                    detected.append([int(coords[:, 0].min()), int(coords[:, 1].min()),
                                     int(coords[:, 0].max()), int(coords[:, 1].max())])
                unrecognized = any(not any(intersects(box, item['box']) for item in recognized) for box in detected)
                results.append({'time': time - first, 'detector_checked': True, 'unrecognized': unrecognized,
                                'boxes': recognized + [{'text': '', 'box': box} for box in detected]})
            if proc.stdout.read(1):
                raise RuntimeError('Số frame video không khớp timestamp khi kiểm tra phụ đề gốc')
            if proc.wait() != 0:
                raise RuntimeError(proc.stderr.read().decode(errors='replace'))
        except BaseException:
            proc.kill()
            raise
    print(json.dumps(results, ensure_ascii=False))


if __name__ == '__main__':
    main()
