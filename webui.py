#!/usr/bin/env python3
"""Giao diện web cục bộ để chỉnh tham số và chạy translate_video.py cho từng video.

Chạy: python3 webui.py
Mở trình duyệt: http://127.0.0.1:8787
"""
from contextlib import contextmanager
from dataclasses import replace
from functools import lru_cache
import html
import json
import math
import os
from queue import Queue
import signal
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from export_settings import ExportSettings, OutOfRange, PRESET_VOICES
from web_translation import AnswerUnavailable, WebTranslationTask

ROOT = Path(__file__).resolve().parent
INPUT_DIR = ROOT / 'inputs'
OUTPUT_DIR = ROOT / 'outputs'
INPUT_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)
VIDEO_EXTENSIONS = {'.mp4', '.mov', '.mkv', '.webm', '.avi', '.m4v'}
FONTS_DIR = Path('/System/Library/Fonts/Supplemental')
SYSTEM_FONTS_DIR = Path('/System/Library/Fonts')
# key -> (nhãn hiển thị, đường dẫn font dùng khi render thật, font-family CSS để xem trước).
# Chỉ gồm font đã kiểm tra có đủ glyph dấu tiếng Việt (ví dụ Arial Black/Impact/Trebuchet MS
# Bold thiếu glyph ă/ơ/ư và các tổ hợp dấu nên bị lỗi hiển thị, không đưa vào đây).
FONT_CHOICES = {
    'verdana_bold': ('Verdana Bold (mặc định)', FONTS_DIR / 'Verdana Bold.ttf', 'Verdana, sans-serif'),
    'arial_bold': ('Arial Bold', FONTS_DIR / 'Arial Bold.ttf', 'Arial, sans-serif'),
    'tahoma_bold': ('Tahoma Bold', FONTS_DIR / 'Tahoma Bold.ttf', 'Tahoma, sans-serif'),
    'avenir_next_bold': ('Avenir Next Bold', SYSTEM_FONTS_DIR / 'Avenir Next.ttc', '"Avenir Next", sans-serif'),
}
DEFAULT_FONT_KEY = 'verdana_bold'
WEB_EXPORT_DEFAULTS = ExportSettings(
    voice_name='Xuân Vĩnh', voice_speed=1.2, voice_volume=1.0, original_volume=.07,
    font_path=FONT_CHOICES[DEFAULT_FONT_KEY][1], subtitle_length='4',
)


DEMO_TEXT = 'Xin chào, tôi là giọng đọc minh hoạ cho video của bạn.'
VOICE_DEMO_DIR = ROOT / '.cache' / 'voice_demos'
VOICE_DEMO_DIR.mkdir(parents=True, exist_ok=True)
demo_lock = threading.Lock()

WEB_TRANSLATION_DIR = ROOT / '.cache' / 'web_translations'
jobs = {}
jobs_lock = threading.Lock()
web_processes = set()
process_lock = threading.Lock()
stopping = threading.Event()
shutdown_finished = threading.Event()
batch_queues = {}


def signal_process_group(process, sig):
    try:
        os.killpg(process.pid, sig)
    except ProcessLookupError:
        pass


@contextmanager
def web_process(command, **kwargs):
    with process_lock:
        if stopping.is_set():
            raise RuntimeError('Server đang tắt.')
        process = subprocess.Popen(command, start_new_session=True, **kwargs)
        web_processes.add(process)
    try:
        with process:
            yield process
    finally:
        with process_lock:
            web_processes.discard(process)


def run_web_command(command, *, timeout=None, **kwargs):
    with web_process(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kwargs) as process:
        try:
            stdout, stderr = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            signal_process_group(process, signal.SIGKILL)
            process.communicate()
            raise
        return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)


def stop_web_processes():
    with process_lock:
        stopping.set()
        processes = list(web_processes)

    # Terminate the Python pipeline through its stage and TTS worker cleanup.
    for process in processes:
        signal_process_group(process, signal.SIGTERM)
    deadline = time.monotonic() + 3
    for process in processes:
        try:
            process.wait(timeout=max(0, deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            pass
        signal_process_group(process, signal.SIGKILL)
        process.wait()


def ensure_voice_demo(voice_name):
    path = VOICE_DEMO_DIR / f'{voice_name}.wav'
    with demo_lock:
        if path.is_file():
            return path
        worker = r"""
import sys
from vieneu import Vieneu
tts = Vieneu(mode='v3turbo', backend='onnx', device='cpu', precision='fp32', threads=5)
tts.get_preset_voice(sys.argv[2])
audio = tts.infer(sys.argv[1], voice=sys.argv[2], temperature=0.8)
tts.save(audio, sys.argv[3])
"""
        env = dict(os.environ)
        env['HF_HUB_OFFLINE'] = '1'
        env['HF_HUB_DISABLE_TELEMETRY'] = '1'
        env.setdefault('HF_HUB_CACHE', str(ROOT / '.models' / 'hf-voice'))
        tmp_path = path.with_suffix('.tmp.wav')
        result = run_web_command([sys.executable, '-c', worker, DEMO_TEXT, voice_name, str(tmp_path)],
                                 cwd=str(ROOT), env=env, text=True)
        if result.returncode != 0:
            raise RuntimeError(result.stderr.strip() or 'không tạo được giọng demo')
        tmp_path.replace(path)
        return path


def list_videos(directory):
    return sorted(p.name for p in directory.iterdir() if p.is_file() and p.suffix.lower() in VIDEO_EXTENSIONS)


def source_video(name):
    path = (INPUT_DIR / name).resolve()
    if (not name or INPUT_DIR.resolve() not in path.parents or not path.is_file()
            or path.suffix.lower() not in VIDEO_EXTENSIONS):
        raise ValueError('Video không hợp lệ')
    return path


@lru_cache(maxsize=32)
def _probe_video(path, modified, size):
    result = run_web_command(
        ['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
         'stream=width,height:format=duration', '-of', 'json', str(path)],
        text=True, timeout=15)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or 'ffprobe lỗi')
    info = json.loads(result.stdout)
    streams = info.get('streams') or []
    if not streams:
        raise RuntimeError('video không có luồng hình ảnh')
    width, height = int(streams[0]['width']), int(streams[0]['height'])
    duration = float(info.get('format', {}).get('duration', 0))
    if width <= 0 or height <= 0 or not math.isfinite(duration) or duration <= 0:
        raise RuntimeError('Thông tin video không hợp lệ')
    return width, height, duration


def probe_video_info(path):
    stat = path.stat()
    return _probe_video(path, stat.st_mtime_ns, stat.st_size)


def probe_video_dimensions(video_path):
    return probe_video_info(video_path)[:2]


def run_job(job_id, video_path, output_path, settings, *, web_phase=None):
    job = jobs[job_id]
    command = [sys.executable, str(ROOT / 'translate_video.py'), str(video_path),
               '--output', str(output_path), *settings.cli_args()]
    if web_phase:
        command += [f'--{web_phase}-web-translation', str(WEB_TRANSLATION_DIR / job_id)]
    job['command'] = ' '.join(command)
    try:
        with web_process(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, bufsize=1, cwd=str(ROOT)) as process:
            for line in process.stdout:
                with jobs_lock:
                    job['log'].append(line.rstrip('\n'))
        with jobs_lock:
            job['done'] = True
            job['success'] = process.returncode == 0
            job['log'].append(f'--- Kết thúc (mã {process.returncode}) ---')
    except Exception as exc:
        with jobs_lock:
            job['done'] = True
            job['success'] = False
            job['log'].append(f'Lỗi khởi chạy: {exc}')


def job_metadata(video_path, output_path, output_name, settings):
    return {'video': str(video_path), 'output': str(output_path), 'output_name': output_name,
            'params': settings.as_saved()}


def read_job_form(get):
    video_path = source_video(get('video', ''))
    output_name = get('output', '').strip() or video_path.stem + '-vi.mp4'
    if not output_name.lower().endswith('.mp4'):
        output_name += '.mp4'
    output_path = (OUTPUT_DIR / output_name).resolve()
    if Path(output_name).name != output_name or output_path.parent != OUTPUT_DIR.resolve() or output_path.exists():
        raise ValueError('Tên file đầu ra không hợp lệ hoặc đã tồn tại')
    defaults = WEB_EXPORT_DEFAULTS
    font_style = get('font_style', DEFAULT_FONT_KEY)
    if font_style not in FONT_CHOICES:
        raise ValueError('Kiểu chữ không hợp lệ')
    policy = get('voice_speed_policy', 'auto')
    length = get('subtitle_length', defaults.subtitle_length)
    if policy not in ('auto', 'locked') or length not in ('4', 'auto'):
        raise ValueError('Chế độ nhịp đọc hoặc giới hạn chữ phụ đề không hợp lệ')
    settings = replace(
        defaults, subtitle_position=float(get('subtitle_position', defaults.subtitle_position)),
        voice_speed=float(get('voice_speed', defaults.voice_speed)),
        voice_volume=float(get('voice_volume', defaults.voice_volume)),
        original_volume=float(get('original_volume', defaults.original_volume)),
        font_scale=float(get('font_scale', defaults.font_scale)), font_path=FONT_CHOICES[font_style][1],
        voice_name=get('voice_name', defaults.voice_name), lock_voice_speed=policy == 'locked',
        subtitle_length=length, **parse_subtitle_style(get),
    )
    try:
        settings.validate(minimum_position=.1, check_font=False)
    except OutOfRange as exc:
        raise ValueError(f'Tham số {exc.field} vượt phạm vi cho phép') from exc
    return video_path, output_path, output_name, settings


def find_web_translation_task(job_id):
    if len(job_id) != 32 or not all(char in '0123456789abcdef' for char in job_id):
        raise ValueError('Tác vụ không tồn tại.')
    task = WebTranslationTask(WEB_TRANSLATION_DIR / job_id)
    if not task.exists():
        raise ValueError('Tác vụ không tồn tại.')
    return task


def web_translation_status(job_id):
    task = find_web_translation_task(job_id)
    meta = task.metadata()
    job = jobs.get(job_id, {})
    return {'log': list(job.get('log', [])), 'output_name': meta['output_name'],
            **task.single_status(active=job.get('done') is False)}


def batch_job_status(directory, meta):
    task = WebTranslationTask(directory)
    job = jobs.get(task.id, {})
    log = job.get('log', [])
    settings = ExportSettings.from_saved(meta['params'])
    font_style = next((key for key, (_, path, _) in FONT_CHOICES.items()
                       if path == settings.font_path), DEFAULT_FONT_KEY)
    phase = job.get('phase', 'prepare') if job.get('done') is False else None
    status = task.batch_status(
        Path(meta['video']), Path(meta['output']), active_phase=phase, queued=job.get('queued', False),
        prepare_error=next((line for line in reversed(log) if 'Lỗi' in line), 'Nhận dạng chưa hoàn tất.'),
        export_error=job.get('error'), notice=job.get('notice', ''),
    )
    return {'id': task.id, 'video': meta['source_name'], 'output': meta['output_name'],
            'params': settings.as_saved(), 'font_style': font_style, 'log': list(log[-25:]), **status}


def batch_tasks():
    tasks = {}
    for task in WebTranslationTask.list_in(WEB_TRANSLATION_DIR):
        try:
            meta = task.metadata()
            if not meta.get('batch'):
                continue
            name = meta['source_name']
            current = tasks.get(name)
            if current is None or meta['created_ns'] > current[1]['created_ns']:
                tasks[name] = (task.directory, meta)
        except (OSError, ValueError, KeyError):
            continue
    return tasks


def batch_status():
    return {name: batch_job_status(directory, meta) for name, (directory, meta) in batch_tasks().items()}


def run_batch_export(directories):
    with jobs_lock:
        submitted = {directory: jobs[directory.name] for directory in directories}
    command = [sys.executable, '-u', str(ROOT / 'translate_video.py'),
               '--export-web-translations', *(str(directory) for directory in directories)]
    error = ''
    disk_full = False
    try:
        result = run_web_command(command, cwd=str(ROOT), text=True)
        disk_full = result.returncode == 75 or 'No space left on device' in result.stderr
        if result.returncode and not disk_full:
            error = (result.stderr.strip().splitlines() or ['Tiến trình xuất đã dừng.'])[-1]
    except Exception as exc:
        error = str(exc)
    with jobs_lock:
        for directory, job in submitted.items():
            job['done'] = True
            task = WebTranslationTask(directory)
            if task.has_export_result():
                continue
            if disk_full:
                job['notice'] = 'Đã dừng lượt xuất vì hết dung lượng. Giải phóng bộ nhớ rồi bấm xuất tiếp.'
            elif not task.has_export_error() and not error:
                job['error'] = 'Tiến trình xuất đã dừng trước khi video hoàn tất.'
            else:
                job['error'] = error
    return disk_full


def batch_worker(queue, phase):
    while not stopping.is_set():
        directories = queue.get()
        try:
            if stopping.is_set():
                return
            with jobs_lock:
                for directory in directories:
                    jobs[directory.name]['queued'] = False
            if phase == 'prepare':
                directory, = directories
                meta = WebTranslationTask(directory).metadata()
                run_job(directory.name, Path(meta['video']), Path(meta['output']),
                        ExportSettings.from_saved(meta['params']),
                        web_phase='prepare')
                with jobs_lock:
                    jobs[directory.name]['done'] = True
            elif run_batch_export(directories):
                with jobs_lock:
                    while not queue.empty():
                        for directory in queue.get_nowait():
                            jobs[directory.name]['done'] = True
                            jobs[directory.name]['notice'] = 'Lượt xuất tạm dừng vì hết dung lượng.'
                        queue.task_done()
        except Exception as exc:
            with jobs_lock:
                for directory in directories:
                    jobs[directory.name].update(done=True, error=str(exc), log=[f'Lỗi: {exc}'])
        finally:
            queue.task_done()


def enqueue_batch(phase, directories):
    if not directories:
        return
    if phase not in batch_queues:
        queue = batch_queues[phase] = Queue()
        threading.Thread(target=batch_worker, args=(queue, phase), daemon=True).start()
    for directory in directories:
        jobs[directory.name] = {'log': [], 'done': False, 'phase': phase, 'queued': True}
    batch_queues[phase].put(directories)


PAGE = """<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8">
<title>Dịch video Trung -> Việt</title>
<style>
  body {{ font-family: -apple-system, sans-serif; max-width: 720px; margin: 2rem auto; padding: 0 1rem; color: #1a1a1a; }}
  h1 {{ font-size: 1.3rem; }}
  label {{ display: block; margin-top: 1rem; font-weight: 600; }}
  #web_jobs_label[hidden] {{ display: none; }}
  .hint {{ font-weight: 400; color: #666; font-size: .85rem; }}
  select, input[type=number], input[type=text] {{ width: 100%; padding: .4rem; box-sizing: border-box; }}
  input[type=range] {{ width: 80%; vertical-align: middle; }}
  .row {{ display: flex; align-items: center; gap: .5rem; }}
  .row output {{ width: 4rem; text-align: right; }}
  button {{ margin-top: 1.5rem; padding: .6rem 1.2rem; font-size: 1rem; cursor: pointer; }}
  #log {{ background: #111; color: #d7ffd7; font-family: monospace; font-size: .8rem; padding: .8rem;
          height: 320px; overflow-y: auto; white-space: pre-wrap; margin-top: 1rem; border-radius: 4px; }}
  .status {{ margin-top: .5rem; font-weight: 600; }}
  .ok {{ color: #1a7f1a; }}
  .err {{ color: #c0262c; }}
  .row button {{ margin-top: 0; white-space: nowrap; }}
  .topbar {{ display: flex; justify-content: space-between; align-items: center; }}
  #stop_btn {{ margin-top: 0; background: #c0262c; color: #fff; border: none; border-radius: 4px; }}
  .preview-wrap {{ display: flex; gap: 1rem; align-items: flex-start; margin-top: .6rem; }}
  .preview-controls {{ flex: 1; min-width: 0; }}
  .preview-stage {{ flex: 1.3; min-width: 0; background: #111; border-radius: 8px; padding: .7rem; color: #eee; }}
  #preview_box {{ position: relative; width: 100%; aspect-ratio: 9 / 16; background: #222; overflow: hidden; }}
  #preview_frame, #preview_sub {{ position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; }}
  #preview_drag {{ position: absolute; margin: 0; padding: 0; background: transparent; border: 1px dashed #fff9;
                     border-radius: 3px; min-height: 12px; cursor: ns-resize; touch-action: none; }}
  #preview_drag:focus-visible {{ outline: 2px solid #52baff; }}
  #preview_box.loading #preview_frame {{ opacity: .4; }}
  #preview_time {{ width: 100%; }}
  .preview-stage .hint {{ color: #ccc; }}
  #preview_message, #subtitle_message {{ min-height: 1.3em; margin-top: .4rem; font-size: .85rem; }}
  .batch-actions {{ position: sticky; top: 0; z-index: 2; display: flex; flex-wrap: wrap; gap: .6rem;
                    padding: .85rem 0; background: #fff; border-bottom: 1px solid #ddd; }}
  .batch-actions button, .video-task button {{ margin-top: 0; }}
  .batch-actions button {{ border: 1px solid #333; border-radius: 5px; background: #222; color: #fff; }}
  button:disabled {{ opacity: .55; cursor: default; }}
  .video-task {{ border: 1px solid #ddd; border-radius: 8px; margin: .8rem 0; padding: .9rem; overflow-wrap: anywhere; }}
  .video-task h2 {{ font-size: 1.02rem; margin: 0; }}
  .task-heading, .task-tools {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: .6rem; }}
  .task-heading label {{ display: inline-flex; align-items: center; gap: .35rem; margin: 0; }}
  .video-task textarea {{ width: 100%; box-sizing: border-box; margin: .25rem 0; }}
  .task-translation:has(.manual-repair:not([hidden])) {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 19rem), 1fr)); gap: 1rem;
  }}
  .repair-source {{ white-space: pre-wrap; }}
  .video-task pre {{ white-space: pre-wrap; max-height: 14rem; overflow: auto; }}
  .video-task form {{ border-top: 1px solid #ddd; margin-top: .8rem; }}
  .video-task form #video_field, .video-task form #mode_field, .video-task form #run_video {{ display: none; }}
  #single_video {{ margin-top: 1.2rem; }}
  [hidden] {{ display: none !important; }}
  @media (max-width: 580px) {{ .preview-wrap {{ flex-direction: column; }} .preview-stage {{ width: 100%; box-sizing: border-box; }} }}

</style>
</head>
<body>
<div class="topbar">
  <h1>Dịch video Trung -> Việt</h1>
  <button type="button" id="stop_btn">⏹ Tắt server</button>
</div>

<section id="batch_web" aria-label="Dịch nhiều video qua web">
  <p>Chọn video trong <code>inputs/</code>. Có thể chỉnh riêng từng video trước khi tạo prompt.</p>
  <div class="batch-actions">
    <button type="button" id="prepare_all" disabled>Tạo prompt cho video đã chọn</button>
    <button type="button" id="export_ready" disabled>Xuất video sẵn sàng</button>
  </div>
  <p id="batch_message" role="status"></p>
  <div id="video_tasks"></div>
</section>
<template id="video_task_template">
  <article class="video-task">
    <div class="task-heading">
      <label><input type="checkbox" class="select-video" checked><span class="video-name"></span></label>
      <button type="button" class="edit-video">Chỉnh thông số và xem trước</button>
    </div>
    <p class="hint video-settings"></p>
    <div class="editor-slot"></div>
    <p class="task-state" role="status"></p>
    <div class="task-tools">
      <button type="button" class="retry-video" hidden>Thử lại</button>
      <a class="video-download" hidden>Tải video</a>
    </div>
    <div class="task-translation" hidden>
      <div>
        <label>Prompt cho ChatGPT hoặc Claude
          <textarea class="video-prompt" rows="4" readonly></textarea>
        </label>
        <button type="button" class="copy-prompt">Sao chép prompt</button>
        <label>JSON trả về
          <textarea class="video-answer" rows="4" spellcheck="false"></textarea>
        </label>
        <span class="hint answer-message" role="status"></span>
      </div>
      <section class="manual-repair" aria-label="Tự sửa câu dịch" hidden>
        <strong>Lời thoại tiếng Trung</strong>
        <p class="repair-source" lang="zh"></p>
        <p class="hint repair-hint"></p>
        <label>Tự sửa câu tiếng Việt
          <textarea class="repair-text" rows="4"></textarea>
        </label>
        <button type="button" class="save-repair">Lưu và thử xuất lại</button>
        <span class="hint repair-message" role="status"></span>
      </section>
    </div>
    <details class="video-log" hidden><summary>Tiến trình</summary><pre></pre></details>
  </article>
</template>

<details id="single_video">
<summary>Dịch một video (Ollama hoặc tác vụ web trước đây)</summary>
<div id="form_home">
<form id="form">
  <label id="video_field">Video đầu vào (từ thư mục <code>inputs/</code>)
    <select name="video" id="video">{video_options}</select>
    <span class="hint">Copy video cần dịch vào thư mục inputs/ rồi bấm tải lại trang.</span>
  </label>

  <label>Tên file đầu ra (trong thư mục <code>outputs/</code>)
    <input type="text" name="output" id="output" placeholder="vd: clip1-vi.mp4">
  </label>

  <label>Giọng đọc tiếng Việt
    <div class="row">
      <select name="voice_name" id="voice_name">{voice_options}</select>
      <button type="button" id="demo_btn">▶ Nghe thử</button>
    </div>
    <audio id="demo_player" controls style="width:100%;margin-top:.4rem;display:none"></audio>
    <span class="hint" id="demo_hint"></span>
  </label>

  <div class="preview-wrap">
    <div class="preview-controls">
      <label>Vị trí phụ đề (mép dưới, tính từ đỉnh khung hình)
        <div class="row">
          <input type="range" name="subtitle_position" id="subtitle_position" min="0.1" max="1" step="0.01" value="{subtitle_position}">
          <output for="subtitle_position" id="out_subtitle_position">{subtitle_position}</output>
        </div>
      </label>

      <label>Cỡ chữ phụ đề (hệ số nhân, 0.5-2.0)
        <div class="row">
          <input type="range" name="font_scale" id="font_scale" min="0.5" max="2.0" step="0.05" value="{font_scale}">
          <output for="font_scale" id="out_font_scale">{font_scale}</output>
        </div>
      </label>

      <label>Kiểu chữ phụ đề
        <select name="font_style" id="font_style">{font_style_options}</select>
      </label>
      <label>Giới hạn chữ mỗi lượt phụ đề
        <select name="subtitle_length" id="subtitle_length">
          {subtitle_length_options}
        </select>
      </label>
      {subtitle_style_controls}
      <label>Phụ đề mẫu (chỉ dùng xem trước)
        <input type="text" id="preview_text" value="Phụ đề demo của bạn" maxlength="500">
      </label>
      <span class="hint">Kéo khối chữ lên xuống hoặc dùng thanh trượt. Vị trí áp dụng cho toàn video. Thiết lập từng video được giữ đến khi tải lại trang.</span>
    </div>
    <div class="preview-stage">
      <div id="preview_box" class="loading">
        <img id="preview_frame" alt="Khung hình video đang chọn" hidden>
        <img id="preview_sub" alt="" hidden>
        <button type="button" id="preview_drag" aria-label="Kéo vị trí phụ đề; dùng phím lên xuống để tinh chỉnh" hidden></button>
      </div>
      <label for="preview_time">Thời điểm xem trước</label>
      <input type="range" id="preview_time" min="0" max="0" step="0.1" value="0" disabled>
      <output id="preview_clock">0:00.0 / 0:00.0</output>
      <div id="preview_message" role="status" aria-live="polite"></div>
      <div id="subtitle_message" role="status" aria-live="polite"></div>
    </div>
  </div>

  <label>Tốc độ đọc giọng Việt (0.5–2.0×)
    <div class="row">
      <input type="range" name="voice_speed" id="voice_speed" min="0.5" max="2.0" step="0.05" value="{voice_speed}">
      <output for="voice_speed" id="out_voice_speed">{voice_speed}</output>
    </div>
  </label>

  <label>Khi câu đọc quá dài
    <select name="voice_speed_policy" id="voice_speed_policy">
      <option value="auto">Cho phép tăng nhịp tối đa 10%</option>
      <option value="locked">Khóa nhịp đọc</option>
    </select>
  </label>

  <label>Âm lượng giọng Việt (0-1)
    <div class="row">
      <input type="range" name="voice_volume" id="voice_volume" min="0" max="1" step="0.01" value="{voice_volume}">
      <output for="voice_volume" id="out_voice_volume">{voice_volume}</output>
    </div>
  </label>

  <label>Âm lượng giọng gốc tiếng Trung (0-1)
    <div class="row">
      <input type="range" name="original_volume" id="original_volume" min="0" max="1" step="0.01" value="{original_volume}">
      <output for="original_volume" id="out_original_volume">{original_volume}</output>
    </div>
  </label>

  <label id="mode_field">Cách dịch
    <select name="translation_mode" id="translation_mode">
      <option value="web" selected>Dịch qua web</option>
      <option value="local">Dịch local (Ollama)</option>
    </select>
  </label>
  <button type="submit" id="run_video">Nhận dạng lời thoại</button>
</form>
</div>

<div class="status" id="status"></div>
<label id="web_jobs_label" hidden>Tác vụ dịch qua web
  <select id="web_jobs"><option value="">Chọn tác vụ để tiếp tục</option></select>
</label>
<section id="web_translation_panel" hidden>
  <label for="web_prompt">Prompt để dán vào ChatGPT hoặc Claude</label>
  <textarea id="web_prompt" rows="7" readonly style="width:100%;box-sizing:border-box"></textarea>
  <button type="button" id="copy_web_prompt">Sao chép prompt</button>
  <label for="web_answer">JSON trả về</label>
  <textarea id="web_answer" rows="6" spellcheck="false" style="width:100%;box-sizing:border-box"></textarea>
  <button type="button" id="submit_web_answer">Kiểm tra và chạy tiếp</button>
  <span class="hint" id="web_answer_message" role="status"></span>
</section>
<pre id="log"></pre>
</details>

<datalist id="subtitle_palette">
  <option value="#FFFF00"><option value="#FFFFFF"><option value="#000000">
  <option value="#FF0000"><option value="#00FF00"><option value="#0080FF">
</datalist>
<script>
const demoBtn = document.getElementById('demo_btn');
const demoPlayer = document.getElementById('demo_player');
const demoHint = document.getElementById('demo_hint');
demoBtn.addEventListener('click', async () => {{
  const voice = document.getElementById('voice_name').value;
  demoHint.textContent = 'Đang tạo giọng demo...';
  demoBtn.disabled = true;
  try {{
    demoPlayer.src = '/voice-demo/' + encodeURIComponent(voice);
    demoPlayer.style.display = 'block';
    await demoPlayer.play();
    demoHint.textContent = '';
  }} catch (err) {{
    demoHint.textContent = 'Lỗi tạo giọng demo: ' + err;
  }} finally {{
    demoBtn.disabled = false;
  }}
}});

const stopBtn = document.getElementById('stop_btn');
stopBtn.addEventListener('click', async () => {{
  if (!confirm('Tắt server và dừng các tác vụ đang chạy?')) return;
  stopBtn.disabled = true;
  stopBtn.textContent = 'Đang tắt...';
  try {{
    const response = await fetch('/shutdown', {{ method: 'POST' }});
    if (!response.ok) throw new Error('Không gửi được lệnh tắt server.');
    const message = document.createElement('p');
    message.textContent = response.status === 200
      ? 'Server đã tắt. Có thể đóng tab này.'
      : 'Server đang tắt. Có thể đóng tab này.';
    document.body.replaceChildren(message);
  }} catch (err) {{
    document.getElementById('batch_message').textContent = 'Không xác nhận được lệnh tắt server.';
    stopBtn.disabled = false;
    stopBtn.textContent = '⏹ Tắt server';
  }}
}});

const form = document.getElementById('form');
const statusEl = document.getElementById('status');
const logEl = document.getElementById('log');
const translationMode = document.getElementById('translation_mode');
const runVideo = document.getElementById('run_video');
const webJobsLabel = document.getElementById('web_jobs_label');
const webJobs = document.getElementById('web_jobs');
const webPanel = document.getElementById('web_translation_panel');
const webPrompt = document.getElementById('web_prompt');
const webAnswer = document.getElementById('web_answer');
const webAnswerMessage = document.getElementById('web_answer_message');
const submitWebAnswer = document.getElementById('submit_web_answer');
let polling = null;
let activeWebJob = '';

translationMode.addEventListener('change', () => {{
  runVideo.textContent = translationMode.value === 'web' ? 'Nhận dạng lời thoại' : 'Chạy dịch video';
}});

async function refreshWebJobs() {{
  const response = await fetch('/web-translations');
  if (!response.ok) return;
  const pending = await response.json();
  webJobs.length = 1;
  for (const task of pending) webJobs.add(new Option(task.output_name, task.job_id));
  webJobs.value = activeWebJob;
  webJobsLabel.hidden = pending.length === 0;
}}

async function showWebJob(jobId) {{
  try {{
    const response = await fetch('/web-translation?job=' + encodeURIComponent(jobId));
    const task = await response.json();
    if (activeWebJob !== jobId) return;
    if (!response.ok) throw new Error(task.error);
    logEl.textContent = task.log.join('\\n');
    statusEl.className = 'status';
    webPanel.hidden = task.state !== 'waiting' && task.state !== 'repair';
    if (task.state === 'running') {{
      statusEl.textContent = 'Đang xử lý ' + task.output_name + '…';
      setTimeout(() => activeWebJob === jobId && showWebJob(jobId), 1000);
    }} else if (task.state === 'completed') {{
      const link = document.createElement('a');
      link.href = '/download/' + encodeURIComponent(task.output_name);
      link.textContent = task.output_name;
      statusEl.className = 'status ok';
      statusEl.replaceChildren('Hoàn tất: ', link);
      refreshWebJobs();
    }} else if (task.state === 'failed') {{
      statusEl.className = 'status err';
      statusEl.textContent = 'Nhận dạng thất bại. Xem log bên dưới.';
    }} else {{
      statusEl.textContent = task.state === 'repair'
        ? task.output_name + ' cần câu ngắn hơn ở đoạn ' + task.segment_id
        : task.output_name + ' đang chờ bản dịch web';
      webPrompt.value = task.prompt;
    }}
  }} catch (err) {{
    if (activeWebJob !== jobId) return;
    statusEl.className = 'status err';
    statusEl.textContent = err.message;
  }}
}}

function selectWebJob(jobId) {{
  if (polling) clearInterval(polling);
  activeWebJob = jobId;
  webPanel.hidden = true;
  webAnswer.value = '';
  webAnswerMessage.textContent = '';
  history.replaceState(null, '', jobId ? '#web-' + jobId : location.pathname);
  if (jobId) showWebJob(jobId);
  else {{
    statusEl.textContent = '';
    logEl.textContent = '';
  }}
}}

webJobs.addEventListener('change', () => selectWebJob(webJobs.value));
document.getElementById('copy_web_prompt').addEventListener('click', async () => {{
  try {{
    await navigator.clipboard.writeText(webPrompt.value);
    webAnswerMessage.textContent = 'Đã sao chép prompt.';
  }} catch {{
    webPrompt.focus();
    webPrompt.select();
    webAnswerMessage.textContent = 'Prompt đã được chọn. Dùng phím tắt để sao chép.';
  }}
}});
submitWebAnswer.addEventListener('click', async () => {{
  const jobId = activeWebJob;
  submitWebAnswer.disabled = true;
  try {{
    const response = await fetch('/web-translation', {{
      method: 'POST', headers: {{'Content-Type': 'application/json'}},
      body: JSON.stringify({{job_id: jobId, answer: webAnswer.value}})
    }});
    const payload = await response.json();
    if (activeWebJob !== jobId) return;
    if (!response.ok) throw new Error(payload.error);
    webAnswer.value = '';
    webAnswerMessage.textContent = '';
    showWebJob(jobId);
  }} catch (err) {{
    if (activeWebJob === jobId) webAnswerMessage.textContent = err.message;
  }} finally {{
    submitWebAnswer.disabled = false;
  }}
}});

const restoredWebJob = location.hash.match(/^#web-([a-f0-9]{{32}})$/);
if (restoredWebJob) selectWebJob(restoredWebJob[1]);
refreshWebJobs();

form.addEventListener('submit', async (e) => {{
  e.preventDefault();
  if (form.parentElement.id !== 'form_home') return;
  selectWebJob('');
  const data = new URLSearchParams(new FormData(form));
  statusEl.textContent = 'Đang khởi chạy...';
  statusEl.className = 'status';
  logEl.textContent = '';
  const res = await fetch('/run', {{ method: 'POST', body: data }});
  const payload = await res.json();
  if (!res.ok) {{
    statusEl.textContent = 'Lỗi: ' + (payload.error || 'không rõ');
    statusEl.className = 'status err';
    return;
  }}
  const jobId = payload.job_id;
  if (data.get('translation_mode') === 'web') {{
    selectWebJob(jobId);
    refreshWebJobs();
    return;
  }}
  statusEl.textContent = 'Đang chạy (job ' + jobId + ')...';
  polling = setInterval(async () => {{
    const r = await fetch('/status?job=' + jobId);
    const s = await r.json();
    logEl.textContent = s.log.join('\\n');
    logEl.scrollTop = logEl.scrollHeight;
    if (s.done) {{
      clearInterval(polling);
      if (s.success) {{
        statusEl.innerHTML = 'Hoàn tất: <a href="/download/' + encodeURIComponent(s.output_name) + '">' + s.output_name + '</a>';
        statusEl.className = 'status ok';
      }} else {{
        statusEl.textContent = 'Thất bại, xem log bên dưới.';
        statusEl.className = 'status err';
      }}
    }}
  }}, 1500);
}});

</script>
<script type="module" src="/batch.js"></script>
</body>
</html>
"""


def subtitle_style_controls():
    fields = []
    for key, label in [('subtitle_color', 'Màu chữ phụ đề'),
                       ('subtitle_background_color', 'Màu nền phụ đề')]:
        default = getattr(WEB_EXPORT_DEFAULTS, key)
        fields.append(f'<label>{label}<div class="row subtitle-color-field">'
                      f'<input type="color" id="{key}" name="{key}" value="{default}" list="subtitle_palette" aria-label="{label}">'
                      f'<input type="text" value="{default}" pattern="#[0-9a-fA-F]{{6}}" maxlength="7" '
                      f'required aria-label="Mã HEX {label.lower()}" style="width:8rem"></div></label>')
    background_options = ''.join(
        f'<option value="{str(value).lower()}"{" selected" if value == WEB_EXPORT_DEFAULTS.subtitle_background else ""}>{label}</option>'
        for value, label in [(True, 'Có nền'), (False, 'Không nền')])
    fields.append(f'<label>Nền phụ đề<select id="subtitle_background" name="subtitle_background">'
                  f'{background_options}</select></label>')
    return ''.join(fields)


def parse_subtitle_style(get):
    color = get('subtitle_color', WEB_EXPORT_DEFAULTS.subtitle_color)
    background_color = get('subtitle_background_color', WEB_EXPORT_DEFAULTS.subtitle_background_color)
    background = get('subtitle_background', WEB_EXPORT_DEFAULTS.subtitle_background)
    if isinstance(background, str):
        if background not in ('true', 'false'):
            raise ValueError('Bật/tắt nền phụ đề không hợp lệ')
        background = background == 'true'
    return dict(subtitle_color=color, subtitle_background_color=background_color, subtitle_background=background)


def render_page():
    videos = list_videos(INPUT_DIR)
    if videos:
        options = ''.join(f'<option value="{html.escape(v)}">{html.escape(v)}</option>' for v in videos)
    else:
        options = '<option value="">(không có video nào trong inputs/)</option>'
    voice_options = ''.join(
        f'<option value="{html.escape(v)}"{" selected" if v == WEB_EXPORT_DEFAULTS.voice_name else ""}>{html.escape(v)}</option>'
        for v in PRESET_VOICES)
    font_style_options = ''.join(
        f'<option value="{key}"{" selected" if key == DEFAULT_FONT_KEY else ""}>{html.escape(label)}</option>'
        for key, (label, _path, _css) in FONT_CHOICES.items())
    font_css_families = {key: css for key, (_label, _path, css) in FONT_CHOICES.items()}
    defaults = WEB_EXPORT_DEFAULTS
    subtitle_length_options = ''.join(
        f'<option value="{value}"{" selected" if value == defaults.subtitle_length else ""}>{label}</option>'
        for value, label in [('4', 'Tối đa 4 chữ'), ('auto', 'Tự gom chữ vừa tối đa 2 dòng')])
    return PAGE.format(subtitle_style_controls=subtitle_style_controls(), video_options=options, voice_options=voice_options,
                       font_style_options=font_style_options, font_css_families_json=json.dumps(font_css_families),
                       subtitle_length_options=subtitle_length_options, subtitle_position=defaults.subtitle_position,
                       font_scale=defaults.font_scale, voice_speed=defaults.voice_speed, voice_volume=defaults.voice_volume,
                       original_volume=defaults.original_volume)


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        if url.path in ('/batch.js', '/preview-editor.js'):
            filename = 'webui_batch.js' if url.path == '/batch.js' else 'webui_preview.js'
            body = (ROOT / filename).read_bytes()
            self.send_response(200)
            self.send_header('Content-Type', 'application/javascript; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif url.path == '/batch-web':
            try:
                with jobs_lock:
                    payload = batch_status()
                self._send_json(200, payload)
            except (OSError, ValueError, KeyError) as exc:
                self._send_json(500, {'error': str(exc)})
        elif url.path == '/web-translation':
            job_id = urllib.parse.parse_qs(url.query).get('job', [''])[0]
            try:
                with jobs_lock:
                    status = web_translation_status(job_id)
            except (OSError, ValueError) as exc:
                self._send_json(404, {'error': str(exc)})
            else:
                self._send_json(200, status)
        elif url.path == '/web-translations':
            pending = []
            with jobs_lock:
                for task in sorted(WebTranslationTask.list_in(WEB_TRANSLATION_DIR), key=lambda task: task.id):
                    active = jobs.get(task.id, {}).get('done') is False
                    if not task.pending_single(active=active):
                        continue
                    try:
                        metadata = task.metadata()
                        if metadata.get('batch'):
                            continue
                        pending.append({'job_id': task.id, 'output_name': metadata['output_name']})
                    except (OSError, ValueError, KeyError):
                        continue
            self._send_json(200, pending)
        elif self.path == '/' or self.path.startswith('/?'):
            body = render_page().encode()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path.startswith('/status'):
            job_id = self.path.split('job=', 1)[-1]
            with jobs_lock:
                job = jobs.get(job_id)
                if not job:
                    self._send_json(404, {'error': 'job không tồn tại'})
                    return
                self._send_json(200, {'log': list(job['log']), 'done': job['done'],
                                       'success': job.get('success'), 'output_name': job['output_name']})
        elif urllib.parse.urlparse(self.path).path in ('/video-info', '/preview-frame', '/preview-subtitle'):
            self._handle_preview()
        elif self.path.startswith('/voice-demo/'):
            name = urllib.parse.unquote(self.path[len('/voice-demo/'):])
            if name not in PRESET_VOICES:
                self.send_response(404)
                self.end_headers()
                return
            try:
                target = ensure_voice_demo(name)
            except Exception as exc:
                self._send_json(500, {'error': str(exc)})
                return
            self.send_response(200)
            self.send_header('Content-Type', 'audio/wav')
            self.send_header('Content-Length', str(target.stat().st_size))
            self.end_headers()
            with target.open('rb') as f:
                while chunk := f.read(1 << 20):
                    self.wfile.write(chunk)
        elif self.path.startswith('/download/'):
            name = self.path[len('/download/'):]
            name = urllib.parse.unquote(name)
            target = (OUTPUT_DIR / name).resolve()
            if OUTPUT_DIR.resolve() not in target.parents or not target.is_file():
                self.send_response(404)
                self.end_headers()
                return
            self.send_response(200)
            self.send_header('Content-Type', 'video/mp4')
            self.send_header('Content-Length', str(target.stat().st_size))
            self.send_header('Content-Disposition',
                             "attachment; filename*=UTF-8''" + urllib.parse.quote(target.name))
            self.end_headers()
            with target.open('rb') as f:
                while chunk := f.read(1 << 20):
                    self.wfile.write(chunk)
        else:
            self.send_response(404)
            self.end_headers()

    def _send_image(self, data, content_type, bounds=None):
        self.send_response(200)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        if bounds is not None:
            self.send_header('X-Subtitle-Bounds', json.dumps(bounds))
        self.end_headers()
        self.wfile.write(data)

    def _handle_preview(self):
        url = urllib.parse.urlparse(self.path)
        query = urllib.parse.parse_qs(url.query, keep_blank_values=True)
        def get(key, default=''):
            return query.get(key, [default])[0]
        try:
            path = source_video(get('name'))
            width, height, duration = probe_video_info(path)
            if url.path == '/video-info':
                self._send_json(200, {'width': width, 'height': height, 'duration': duration})
                return
            if url.path == '/preview-frame':
                time = float(get('time', '0'))
                if not math.isfinite(time) or not 0 <= time <= duration:
                    raise ValueError('Thời điểm không hợp lệ')
                # The duration marks the end, rather than the start of a decodable frame.
                time = min(time, max(0, duration - .1))
                result = run_web_command(
                    ['ffmpeg', '-v', 'error', '-noautorotate', '-ss', str(time), '-i', str(path),
                     '-frames:v', '1', '-f', 'image2pipe', '-vcodec', 'mjpeg', 'pipe:1'],
                    timeout=20)
                if result.returncode or not result.stdout:
                    raise RuntimeError('Không lấy được khung hình video')
                self._send_image(result.stdout, 'image/jpeg')
                return
            position = float(get('position', '.91'))
            scale = float(get('scale', '1'))
            font = get('font', DEFAULT_FONT_KEY)
            text = get('text').strip()
            if (not math.isfinite(position) or not .1 <= position <= 1
                    or not math.isfinite(scale) or not .5 <= scale <= 2
                    or font not in FONT_CHOICES or not text or len(text) > 500):
                raise ValueError('Tham số phụ đề mẫu không hợp lệ')
            style = parse_subtitle_style(get)
            from translate_video import subtitle_image, SubtitlePlacementError
            from PIL import Image
            with tempfile.TemporaryDirectory(prefix='ttvideo-preview-') as directory:
                target = Path(directory) / 'subtitle.png'
                try:
                    subtitle_image(text, width, height, target, round(height * position),
                                   scale, FONT_CHOICES[font][1], **style)
                except (RuntimeError, SubtitlePlacementError) as exc:
                    raise ValueError(str(exc)) from exc
                with Image.open(target) as image:
                    left, top, right, bottom = image.getbbox()
                bounds = [left / width, top / height, right / width, bottom / height]
                self._send_image(target.read_bytes(), 'image/png', bounds)
        except (ValueError, OverflowError) as exc:
            self._send_json(400, {'error': str(exc)})
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
            self._send_json(500, {'error': str(exc)})

    def do_POST(self):
        if self.path == '/shutdown':
            with process_lock:
                already_stopping = stopping.is_set()
                stopping.set()
            if already_stopping:
                self._send_json(202, {'ok': True})
                return
            try:
                self.server.shutdown()
                self.server.server_close()
                stop_web_processes()
                self._send_json(200, {'ok': True})
            finally:
                shutdown_finished.set()
            return
        if self.path == '/web-translation':
            self._handle_web_translation()
            return
        if self.path in ('/batch-web/prepare', '/batch-web/answer', '/batch-web/repair', '/batch-web/export'):
            self._handle_batch()
            return
        if self.path != '/run':
            self.send_response(404)
            self.end_headers()
            return
        length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(length).decode('utf-8', errors='replace')
        parsed = urllib.parse.parse_qs(body)
        def form_get(key, default=''):
            values = parsed.get(key)
            return values[0] if values else default
        try:
            video_path, output_path, output_name, settings = read_job_form(form_get)
        except (ValueError, TypeError) as exc:
            self._send_json(400, {'error': str(exc)})
            return

        translation_mode = form_get('translation_mode', 'web')
        if translation_mode not in ('local', 'web'):
            self._send_json(400, {'error': 'Chế độ dịch không hợp lệ'})
            return
        web_mode = translation_mode == 'web'
        job_id = uuid.uuid4().hex if web_mode else uuid.uuid4().hex[:8]
        with jobs_lock:
            if web_mode:
                directory = WEB_TRANSLATION_DIR / job_id
                try:
                    WebTranslationTask(directory).create(job_metadata(video_path, output_path, output_name, settings))
                except OSError as exc:
                    self._send_json(500, {'error': f'Không lưu được tác vụ: {exc}'})
                    return
            jobs[job_id] = {'log': [], 'done': False, 'success': None, 'output_name': output_name}
        thread = threading.Thread(target=run_job, args=(job_id, video_path, output_path, settings),
                                  kwargs={'web_phase': 'prepare'} if web_mode else None, daemon=True)
        thread.start()
        self._send_json(200, {'job_id': job_id})

    def _json_body(self):
        if self.headers.get_content_type() != 'application/json':
            raise ValueError('Nội dung gửi phải là JSON.')
        length = int(self.headers.get('Content-Length', 0))
        if not 0 < length <= 4 * 1024 * 1024:
            raise ValueError('Nội dung trống hoặc vượt quá 4 MB.')
        return json.loads(self.rfile.read(length))

    def _handle_batch(self):
        try:
            body = self._json_body()
            with jobs_lock:
                if stopping.is_set():
                    raise ValueError('Server đang tắt.')
                tasks = batch_tasks()
                if self.path == '/batch-web/prepare':
                    result = self._prepare_batch(body['videos'], tasks)
                elif self.path in ('/batch-web/answer', '/batch-web/repair'):
                    name, job_id = body['video'], body['id']
                    directory, meta = tasks[name]
                    if directory.name != job_id:
                        raise ValueError('Tác vụ chưa sẵn sàng nhận bản dịch.')
                    state = batch_job_status(directory, meta)['state']
                    task = WebTranslationTask(directory)
                    if self.path == '/batch-web/repair':
                        task.accept_manual_repair(body['translation'], body['request_id'],
                                                  state=state, output=Path(meta['output']))
                        enqueue_batch('finish', [directory])
                    elif task.accept_answer(body['answer'], state=state, batch=True):
                        jobs.pop(directory.name, None)
                    result = batch_job_status(directory, meta)
                else:
                    requested = body.get('retry')
                    states = ('ready',) if requested is None else ('finish_failed',)
                    directories = [directory for directory, meta in tasks.values()
                                   if (requested is None or requested == directory.name)
                                   and batch_job_status(directory, meta)['state'] in states]
                    for directory in directories:
                        WebTranslationTask(directory).start_export()
                    enqueue_batch('finish', directories)
                    result = {'count': len(directories)}
            self._send_json(200, result)
        except (KeyError, ValueError, TypeError, AttributeError) as exc:
            self._send_json(400, {'error': str(exc)})
        except OSError as exc:
            self._send_json(500, {'error': str(exc)})

    def _prepare_batch(self, forms, tasks):
        if not isinstance(forms, list):
            raise ValueError('Danh sách video không hợp lệ.')
        results = {}
        for form in forms:
            name = form.get('video') if isinstance(form, dict) else None
            if not isinstance(name, str) or not name or name in results:
                continue
            try:
                current = tasks.get(name)
                if current and batch_job_status(*current)['state'] not in ('prepare_failed', 'source_changed', 'completed'):
                    raise ValueError('Video đã có tác vụ đang xử lý hoặc chờ dịch.')
                video, output, output_name, settings = read_job_form(form.get)
                if any(other_name != name and metadata['output'] == str(output)
                       and batch_job_status(directory, metadata)['state'] not in ('completed', 'source_changed')
                       for other_name, (directory, metadata) in tasks.items()):
                    raise ValueError('Tên file đầu ra đã được chọn cho video khác.')
                directory = WEB_TRANSLATION_DIR / uuid.uuid4().hex
                meta = job_metadata(video, output, output_name, settings)
                meta.update(batch=True, source_name=name, created_ns=time.time_ns())
                WebTranslationTask(directory).create(meta)
                tasks[name] = directory, meta
                enqueue_batch('prepare', [directory])
                results[name] = {'id': directory.name}
            except (ValueError, TypeError, OSError) as exc:
                results[name] = {'error': str(exc)}
        return results

    def _handle_web_translation(self):
        try:
            body = self._json_body()
            job_id, answer = body['job_id'], body['answer']
            if not isinstance(job_id, str) or not isinstance(answer, str):
                raise ValueError('Tác vụ hoặc bản dịch không hợp lệ.')
            with jobs_lock:
                task = find_web_translation_task(job_id)
                meta = task.metadata()
                if meta.get('batch'):
                    raise ValueError('Hãy dán bản dịch trong khung của video.')
                status = task.single_status(active=jobs.get(job_id, {}).get('done') is False)
                output = Path(meta['output'])
                settings = ExportSettings.from_saved(meta['params'])
                task.accept_answer(answer, state=status['state'], batch=False, output=output)
                jobs[job_id] = {'log': [], 'done': False, 'success': None, 'output_name': meta['output_name']}
        except AnswerUnavailable as exc:
            self._send_json(409, {'error': str(exc)})
            return
        except (ValueError, TypeError, KeyError) as exc:
            self._send_json(400, {'error': str(exc)})
            return
        except OSError as exc:
            self._send_json(500, {'error': f'Không lưu được bản dịch: {exc}'})
            return
        thread = threading.Thread(target=run_job, args=(job_id, Path(meta['video']), output, settings),
                                  kwargs={'web_phase': 'finish'}, daemon=True)
        thread.start()
        self._send_json(200, {'job_id': job_id})

    def log_message(self, format, *args):
        pass


def main():
    port = int(os.environ.get('TTVIDEO_WEBUI_PORT', '8787'))
    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    print(f'Web UI: http://127.0.0.1:{server.server_port}  (Ctrl+C để dừng)')
    try:
        server.serve_forever(poll_interval=0.1)
    except KeyboardInterrupt:
        pass
    finally:
        if stopping.is_set():
            shutdown_finished.wait()
        else:
            server.server_close()
            stop_web_processes()


if __name__ == '__main__':
    main()
