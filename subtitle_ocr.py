#!/usr/bin/env python3
"""Extract OCR and detector regions on every decoded video frame."""
from collections import OrderedDict
import json
import hashlib
import importlib.metadata
import math
import os
from pathlib import Path
import subprocess
import sys
import time as clock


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


class RecognitionTensorCache:
    """Reuse decoded rows only for identical normalized, padded inputs (SHA-256 + shape/dtype key).

    The pinned CTC decoder consumes samples independently with word boxes off.
    Pair the inference and decode hooks so cached logits never occupy memory;
    misses retain their original padded width, dtype and sample order.
    """
    def __init__(self, infer, decode, limit=64 * 1024 * 1024):
        self.infer, self.decode, self.limit = infer, decode, limit
        self.cache, self.size = OrderedDict(), 0
        self.hits = self.misses = self.calls = 0

    def __call__(self, x):
        import numpy as np
        if len(x) != 1 or x[0].ndim != 4:
            return {'passthrough': self.infer(x=x)}
        batch = x[0]
        keys = [(sample.shape, sample.dtype.str, hashlib.sha256(np.ascontiguousarray(sample)).digest()) for sample in batch]
        missing = [i for i, key in enumerate(keys) if key not in self.cache]
        self.hits += len(keys) - len(missing)
        self.misses += len(missing)
        found = {i: self.cache[key] for i, key in enumerate(keys) if key in self.cache}
        for key in keys:
            if key in self.cache:
                self.cache.move_to_end(key)
        predicted = None
        if missing:
            self.calls += 1
            predicted = self.infer(x=[np.ascontiguousarray(batch[missing])])
        return {'keys': keys, 'missing': missing, 'found': found, 'predicted': predicted}

    def decode_batch(self, batch, **kwargs):
        if 'passthrough' in batch:
            return self.decode(batch['passthrough'], **kwargs)
        if kwargs.get('return_word_box', False):
            raise RuntimeError('Exact OCR cache chỉ hỗ trợ recognition không word box')
        keys, missing, found = batch['keys'], batch['missing'], batch['found']
        if missing:
            texts, scores = self.decode(batch['predicted'], **kwargs)
            if len(texts) != len(missing) or len(scores) != len(missing):
                raise RuntimeError('OCR recognizer output không phù hợp exact tensor cache')
            for index, text, score in zip(missing, texts, scores):
                result = (text, score)
                found[index] = result
                key = keys[index]
                size = len(key[2]) + len(text.encode('utf-8')) + 8
                if size <= self.limit and key not in self.cache:
                    while self.cache and (self.size + size > self.limit or len(self.cache) >= 4096):
                        evicted, value = self.cache.popitem(last=False)
                        self.size -= len(evicted[2]) + len(value[0].encode('utf-8')) + 8
                    self.cache[key] = result
                    self.size += size
        return [found[i][0] for i in range(len(keys))], [found[i][1] for i in range(len(keys))]


class TimedPredictor:
    """Measure generator execution, including native inference, without changing batches."""
    def __init__(self, predictor):
        self.predictor = predictor
        self.seconds = 0.0
        self.calls = 0

    def __getattr__(self, name):
        return getattr(self.predictor, name)

    def __call__(self, *args, **kwargs):
        self.calls += 1
        iterator = iter(self.predictor(*args, **kwargs))
        while True:
            started = clock.monotonic()
            try:
                result = next(iterator)
            except StopIteration:
                return
            finally:
                self.seconds += clock.monotonic() - started
            yield result


def main():
    started = clock.monotonic()
    print('OCR initializing local detector/recognizer', file=sys.stderr, flush=True)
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
    tensor_cache = None
    cache_option = os.environ.get('TTVIDEO_OCR_TENSOR_CACHE', '1')
    if cache_option not in ('0', '1'):
        raise RuntimeError('TTVIDEO_OCR_TENSOR_CACHE phải là 0 hoặc 1')
    try:
        pinned_runtime = all(importlib.metadata.version(name) == version for name, version in
                             [('paddleocr', '3.3.3'), ('paddlex', '3.3.13'), ('paddlepaddle', '3.2.2')])
    except importlib.metadata.PackageNotFoundError:
        pinned_runtime = False
    supported_decoder = (pinned_runtime and pipeline.text_rec_model.model_name == 'PP-OCRv5_server_rec'
                         and type(pipeline.text_rec_model.post_op).__name__ == 'CTCLabelDecode'
                         and type(pipeline.text_rec_model.post_op).__module__ == 'paddlex.inference.models.text_recognition.processors'
                         and not getattr(pipeline.text_rec_model, 'return_word_box', False))
    if cache_option == '1' and supported_decoder:
        tensor_cache = RecognitionTensorCache(pipeline.text_rec_model.infer, pipeline.text_rec_model.post_op)
        pipeline.text_rec_model.infer = tensor_cache
        pipeline.text_rec_model.post_op = tensor_cache.decode_batch
    elif cache_option == '1':
        print('OCR exact tensor cache disabled: unsupported recognizer decoder', file=sys.stderr, flush=True)
    detection = TimedPredictor(pipeline.text_det_model)
    recognition = TimedPredictor(pipeline.text_rec_model)
    pipeline.text_det_model = detection
    cache = RecognitionBatchCache(recognition)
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
    with timestamp_path.open(encoding='utf-8') as timestamps:
        total = sum(line.startswith('frame|') for line in timestamps)
    setup_seconds = clock.monotonic() - started
    decode_seconds = write_seconds = pipeline_seconds = 0.0
    frame_cache_hits = 0
    last_progress = clock.monotonic()
    print(f'OCR scanning frame 0/{total}', file=sys.stderr, flush=True)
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
                phase_started = clock.monotonic()
                data = proc.stdout.read(width * height * 3)
                decode_seconds += clock.monotonic() - phase_started
                if len(data) != width * height * 3:
                    raise RuntimeError('Không giải mã đủ frame để kiểm tra phụ đề gốc')
                # Only reuse OCR when every decoded byte is identical to the prior
                # frame. Every timestamp still gets its own complete record.
                if data != previous_pixels:
                    phase_started = clock.monotonic()
                    result = ocr.predict(np.frombuffer(data, dtype=np.uint8).reshape(height, width, 3))[0]
                    pipeline_seconds += clock.monotonic() - phase_started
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
                else:
                    frame_cache_hits += 1
                phase_started = clock.monotonic()
                record = {'time': time - first, **previous_record}
                output.write(json.dumps(record, ensure_ascii=False) + '\n')
                count += 1
                write_seconds += clock.monotonic() - phase_started
                now = clock.monotonic()
                if now - last_progress >= 5 or count == total:
                    elapsed = now - started
                    eta = (now - started - setup_seconds) / count * (total - count) if count >= 3 else None
                    print(f'OCR scanning frame {count}/{total} ({count/total*100:.1f}%) video={time-first:.3f}/{float(duration):.3f}s '
                          f'elapsed={elapsed:.1f}s ETA={eta:.1f}s' if eta is not None else
                          f'OCR scanning frame {count}/{total} ({count/total*100:.1f}%) video={time-first:.3f}/{float(duration):.3f}s elapsed={elapsed:.1f}s ETA=collecting',
                          file=sys.stderr, flush=True)
                    last_progress = now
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
    profile = {'elapsed_seconds': clock.monotonic() - started, 'setup_seconds': setup_seconds,
               'decode_seconds': decode_seconds, 'detection_seconds': detection.seconds,
               'recognition_seconds': recognition.seconds, 'pipeline_seconds': pipeline_seconds,
               'write_seconds': write_seconds, 'detector_calls': detection.calls,
               'recognizer_calls': recognition.calls, 'frame_cache_hits': frame_cache_hits,
               'tensor_cache_bytes': tensor_cache.size if tensor_cache else 0,
               'tensor_cache_hits': tensor_cache.hits if tensor_cache else 0,
               'tensor_cache_misses': tensor_cache.misses if tensor_cache else 0,
               'recognizer_inference_calls': tensor_cache.calls if tensor_cache else recognition.calls}
    print('OCR profile ' + json.dumps(profile), file=sys.stderr, flush=True)
    print(json.dumps({'profile': profile, 'jsonl': str(output_path), 'count': count, 'recognition_cache_hits': cache.hits, 'recognition_cache_misses': cache.misses}))


if __name__ == '__main__':
    main()
