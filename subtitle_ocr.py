#!/usr/bin/env python3
"""Extract OCR and detector regions on every decoded video frame."""
from collections import OrderedDict
import json
import math
import os
from pathlib import Path
import subprocess
import sys


def intersects(a, b):
    left, top = max(a[0], b[0]), max(a[1], b[1])
    right, bottom = min(a[2], b[2]), min(a[3], b[3])
    return left < right and top < bottom


class RecognitionBatchCache:
    """Reuse only entire identical recognition batches, including their order."""
    def __init__(self, predictor, limit=32 * 1024 * 1024):
        self.predictor, self.limit = predictor, limit
        self.cache, self.size = OrderedDict(), 0
        self.hits = self.misses = 0

    def __call__(self, images, **kwargs):
        if kwargs != {'return_word_box': False}:
            yield from self.predictor(images, **kwargs)
            return
        batch_size = self.predictor.batch_sampler.batch_size
        for start in range(0, len(images), batch_size):
            batch = images[start:start + batch_size]
            key = tuple((image.shape, image.dtype.str, image.tobytes()) for image in batch)
            size = sum(len(item[2]) for item in key)
            if key in self.cache:
                self.hits += 1
                self.cache.move_to_end(key)
                yield from self.cache[key]
                continue
            self.misses += 1
            results = list(self.predictor(batch, **kwargs))
            # The OCR pipeline consumes only these fields with word boxes disabled.
            compact = tuple({'rec_text': result['rec_text'], 'rec_score': result['rec_score'],
                             'vis_font': result['vis_font']} for result in results)
            if size <= self.limit:
                while self.size + size > self.limit or len(self.cache) >= 256:
                    evicted, _ = self.cache.popitem(last=False)
                    self.size -= sum(len(item[2]) for item in evicted)
                self.cache[key] = compact
                self.size += size
            yield from compact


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
    # PaddleX groups recognition crops in fixed, ratio-sorted batches. Cache
    # only an entire byte-identical batch so inference padding and order match.
    pipeline = ocr.paddlex_pipeline._pipeline
    cache = RecognitionBatchCache(pipeline.text_rec_model)
    pipeline.text_rec_model = cache
    metadata = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
        'stream=width,height', '-of', 'json', video], check=True, capture_output=True, text=True).stdout)
    stream = metadata['streams'][0]
    width, height = int(stream['width']), int(stream['height'])
    timestamp_path = Path(directory) / 'ocr-timestamps.txt'
    with timestamp_path.open('w', encoding='utf-8') as timestamps:
        subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
            'frame=best_effort_timestamp_time', '-of', 'compact=p=1:nk=0', video],
            check=True, stdout=timestamps, stderr=subprocess.PIPE)
    first = previous = None
    previous_pixels = previous_record = None
    output_path = Path(directory) / 'ocr-frames.jsonl'
    count = 0
    command = ['ffmpeg', '-v', 'error', '-i', video, '-map', '0:v:0', '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'bgr24', 'pipe:1']
    error_path = Path(directory) / 'ocr-ffmpeg-error.txt'
    with timestamp_path.open(encoding='utf-8') as timestamps, output_path.open('w', encoding='utf-8') as output, error_path.open('w+b') as errors, subprocess.Popen(command, stdout=subprocess.PIPE, stderr=errors) as proc:
        try:
            for line in timestamps:
                if not line.startswith('frame|'):
                    if not line.strip():
                        continue
                    raise RuntimeError('Timestamp frame không hợp lệ cho kiểm tra phụ đề gốc')
                fields = dict(field.split('=', 1) for field in line.rstrip().split('|')[1:] if '=' in field)
                try:
                    time = float(fields['best_effort_timestamp_time'])
                except (ValueError, KeyError):
                    raise RuntimeError('Timestamp frame không hợp lệ cho kiểm tra phụ đề gốc')
                if not math.isfinite(time) or (previous is not None and time <= previous):
                    raise RuntimeError('Timestamp frame không hợp lệ cho kiểm tra phụ đề gốc')
                if first is None:
                    first = time
                previous = time
                data = proc.stdout.read(width * height * 3)
                if len(data) != width * height * 3:
                    raise RuntimeError('Không giải mã đủ frame để kiểm tra phụ đề gốc')
                # Only reuse OCR when every decoded byte is identical to the prior
                # frame. Every timestamp still gets its own complete record.
                if data != previous_pixels:
                    result = ocr.predict(np.frombuffer(data, dtype=np.uint8).reshape(height, width, 3))[0]
                    recognized = [{'text': text, 'box': [int(n) for n in box], 'confidence': float(score)}
                                  for text, box, score in zip(result['rec_texts'], result['rec_boxes'], result['rec_scores'])]
                    detected = []
                    for poly in result['dt_polys']:
                        coords = np.asarray(poly)
                        detected.append([int(coords[:, 0].min()), int(coords[:, 1].min()),
                                         int(coords[:, 0].max()), int(coords[:, 1].max())])
                    unrecognized = any(not any(intersects(box, item['box']) for item in recognized) for box in detected)
                    previous_record = {'detector_checked': True, 'unrecognized': unrecognized,
                                       'boxes': recognized + [{'text': '', 'box': box} for box in detected]}
                    previous_pixels = data
                record = {'time': time - first, **previous_record}
                output.write(json.dumps(record, ensure_ascii=False) + '\n')
                count += 1
            if first is None:
                raise RuntimeError('Timestamp frame không hợp lệ cho kiểm tra phụ đề gốc')
            if proc.stdout.read(1):
                raise RuntimeError('Số frame video không khớp timestamp khi kiểm tra phụ đề gốc')
            if proc.wait() != 0:
                errors.seek(0)
                raise RuntimeError(errors.read().decode(errors='replace'))
        except BaseException:
            proc.kill()
            raise
    print(json.dumps({'jsonl': str(output_path), 'count': count, 'recognition_cache_hits': cache.hits, 'recognition_cache_misses': cache.misses}))


if __name__ == '__main__':
    main()
