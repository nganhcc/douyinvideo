import subprocess
import sys
import os
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class FakeOllamaHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"models":[{"name":"qwen3:8b"}]}')

    def log_message(self, *args):
        pass


class CommandTests(unittest.TestCase):
    def test_missing_video_fails_without_publishing_output(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'result.mp4'
            result = subprocess.run(
                [sys.executable, str(ROOT / 'translate_video.py'), str(Path(directory) / 'missing.mp4'), '--output', str(output)],
                capture_output=True, text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('đầu vào', result.stderr.lower())
            self.assertFalse(output.exists())

    def test_corrupt_video_reports_input_error(self):
        with tempfile.TemporaryDirectory() as directory:
            video = Path(directory) / 'corrupt.mp4'
            video.write_text('not a video')
            output = Path(directory) / 'result.mp4'
            result = subprocess.run(
                [sys.executable, str(ROOT / 'translate_video.py'), str(video), '--output', str(output)],
                capture_output=True, text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('không đọc được', result.stderr.lower())
            timing = [json.loads(line.removeprefix('PIPELINE_TIMING ')) for line in result.stderr.splitlines() if line.startswith('PIPELINE_TIMING ')][-1]
            self.assertEqual(timing['status'], 'failed')
            self.assertEqual(timing['failed_phase'], 'preflight')
            self.assertGreaterEqual(timing['total_seconds'], timing['phases_seconds']['preflight'])
            self.assertFalse(output.exists())

    def test_transient_probe_failure_is_retried_then_reports_missing_model(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            video = root / 'video.mp4'
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=size=320x240:rate=10', '-f', 'lavfi', '-i', 'sine', '-t', '1', '-c:v', 'mpeg4', '-c:a', 'aac', str(video)], check=True)
            real_probe = subprocess.check_output(['which', 'ffprobe'], text=True).strip()
            fake = root / 'ffprobe'
            counter = root / 'calls'
            fake.write_text("#!/usr/bin/env python3\nimport os,sys\np=" + repr(str(counter)) + "\nn=int(open(p).read()) if os.path.exists(p) else 0\nopen(p,'w').write(str(n+1))\nif n==0: sys.exit(75)\nos.execv(" + repr(real_probe) + ", [" + repr(real_probe) + "] + sys.argv[1:])\n")
            fake.chmod(0o755)
            env = dict(os.environ, PATH=str(root) + os.pathsep + os.environ['PATH'], TTVIDEO_WHISPER_MODEL=str(root / 'missing.bin'))
            result = subprocess.run([sys.executable, str(ROOT / 'translate_video.py'), str(video)], env=env, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('model whisper', result.stderr.lower())
            self.assertEqual(counter.read_text(), '2')
            self.assertFalse((root / 'video-vi.mp4').exists())

    def test_persistent_temporary_failure_stops_after_three_attempts(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            video = root / 'video.mp4'
            video.touch()
            counter = root / 'calls'
            fake = root / 'ffprobe'
            fake.write_text("#!/usr/bin/env python3\nimport os,sys\np=" + repr(str(counter)) + "\nn=int(open(p).read()) if os.path.exists(p) else 0\nopen(p,'w').write(str(n+1))\nprint('temporary failure', file=sys.stderr)\nsys.exit(75)\n")
            fake.chmod(0o755)
            env = dict(os.environ, PATH=str(root) + os.pathsep + os.environ['PATH'])
            result = subprocess.run([sys.executable, str(ROOT / 'translate_video.py'), str(video)], env=env, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('không đọc được', result.stderr.lower())
            self.assertIn('temporary failure', result.stderr)
            self.assertEqual(counter.read_text(), '3')
            self.assertFalse((root / 'video-vi.mp4').exists())

    def test_timeout_stops_child_processes_and_returns_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            video = root / 'video.mp4'
            video.touch()
            marker = root / 'leaked'
            fake = root / 'ffprobe'
            fake.write_text("#!/usr/bin/env python3\nimport subprocess,sys,time\nsubprocess.Popen([sys.executable,'-c'," + repr("import time; time.sleep(2); open(" + repr(str(marker)) + ",'w').write('leaked')") + "])\ntime.sleep(30)\n")
            fake.chmod(0o755)
            env = dict(os.environ, PATH=str(root) + os.pathsep + os.environ['PATH'], TTVIDEO_STAGE_TIMEOUT='0.2')
            result = subprocess.run([sys.executable, str(ROOT / 'translate_video.py'), str(video)], env=env, capture_output=True, text=True, timeout=5)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('không đọc được', result.stderr.lower())
            self.assertIn('hết thời gian', result.stderr.lower())
            time.sleep(2.1)
            self.assertFalse(marker.exists())

    def test_missing_encoder_is_reported_before_speech_inference(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            video, output, model = root / 'video.mp4', root / 'result.mp4', root / 'model.bin'
            model.touch()
            real_ffmpeg = subprocess.check_output(['which', 'ffmpeg'], text=True).strip()
            subprocess.run([real_ffmpeg, '-v', 'error', '-f', 'lavfi', '-i', 'color=size=320x240:rate=10', '-f', 'lavfi', '-i', 'sine', '-t', '1', '-c:v', 'mpeg4', '-c:a', 'aac', str(video)], check=True)
            (root / 'ffmpeg').write_text("#!/bin/sh\nif [ \"$1\" = -encoders ]; then exit 0; fi\nexec " + real_ffmpeg + " \"$@\"\n")
            (root / 'ffmpeg').chmod(0o755)
            marker = root / 'whisper-was-run'
            (root / 'whisper-cli').write_text("#!/bin/sh\ntouch " + str(marker) + "\nexit 1\n")
            (root / 'whisper-cli').chmod(0o755)
            (root / 'vieneu.py').write_text("class Vieneu:\n def __init__(self, **kw): pass\n def get_preset_voice(self, name): pass\n")
            env = dict(os.environ, PATH=str(root) + os.pathsep + os.environ['PATH'], TTVIDEO_WHISPER_MODEL=str(model), PYTHONPATH=str(root))
            result = subprocess.run([sys.executable, str(ROOT / 'translate_video.py'), str(video), '--output', str(output)], env=env, capture_output=True, text=True, timeout=10)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('libx264', result.stderr)
            self.assertFalse(marker.exists())
            self.assertFalse(output.exists())

    def test_missing_whisper_tool_is_reported_before_voice_loading(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            video, model = root / 'video.mp4', root / 'model.bin'
            model.touch()
            ffmpeg = subprocess.check_output(['which', 'ffmpeg'], text=True).strip()
            ffprobe = subprocess.check_output(['which', 'ffprobe'], text=True).strip()
            subprocess.run([ffmpeg, '-v', 'error', '-f', 'lavfi', '-i', 'color=size=320x240:rate=10', '-f', 'lavfi', '-i', 'sine', '-t', '1', '-c:v', 'mpeg4', '-c:a', 'aac', str(video)], check=True)
            (root / 'ffmpeg').symlink_to(ffmpeg)
            (root / 'ffprobe').symlink_to(ffprobe)
            (root / 'vieneu.py').write_text("raise RuntimeError('voice was loaded')\n")
            env = dict(os.environ, PATH=str(root), TTVIDEO_WHISPER_MODEL=str(model), PYTHONPATH=str(root))
            result = subprocess.run([sys.executable, str(ROOT / 'translate_video.py'), str(video)], env=env, capture_output=True, text=True, timeout=10)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('whisper-cli', result.stderr)
            self.assertNotIn('voice was loaded', result.stderr)

    def test_missing_translation_model_is_reported_before_speech_inference(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            video, output, model = root / 'video.mp4', root / 'result.mp4', root / 'model.bin'
            model.touch()
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=size=320x240:rate=10', '-f', 'lavfi', '-i', 'sine', '-t', '1', '-c:v', 'mpeg4', '-c:a', 'aac', str(video)], check=True)
            marker = root / 'whisper-was-run'
            whisper = root / 'whisper-cli'
            whisper.write_text("#!/bin/sh\ntouch " + str(marker) + "\nexit 1\n")
            whisper.chmod(0o755)
            (root / 'vieneu.py').write_text("class Vieneu:\n def __init__(self, **kw): pass\n def get_preset_voice(self, name): pass\n")
            class Handler(FakeOllamaHandler):
                def do_GET(self):
                    self.send_response(200); self.end_headers(); self.wfile.write(b'{"models":[]}')
                def log_message(self, *args): pass
            server = HTTPServer(('127.0.0.1', 0), Handler)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            env = dict(os.environ, PATH=str(root) + os.pathsep + os.environ['PATH'], TTVIDEO_WHISPER_MODEL=str(model), TTVIDEO_OLLAMA_PORT=str(server.server_port), PYTHONPATH=str(root))
            try:
                result = subprocess.run([sys.executable, str(ROOT / 'translate_video.py'), str(video), '--output', str(output)], env=env, capture_output=True, text=True, timeout=10)
            finally:
                server.shutdown(); server.server_close()
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('qwen3:8b', result.stderr.lower())
            self.assertFalse(marker.exists())
            self.assertFalse(output.exists())

    def test_missing_voice_is_reported_before_speech_inference(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            video, output, model = root / 'video.mp4', root / 'result.mp4', root / 'model.bin'
            model.touch()
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=size=320x240:rate=10', '-f', 'lavfi', '-i', 'sine', '-t', '1', '-c:v', 'mpeg4', '-c:a', 'aac', str(video)], check=True)
            marker = root / 'whisper-was-run'
            whisper = root / 'whisper-cli'
            whisper.write_text("#!/bin/sh\ntouch " + str(marker) + "\nexit 1\n")
            whisper.chmod(0o755)
            (root / 'vieneu.py').write_text("class Vieneu:\n def __init__(self, **kw): raise FileNotFoundError('missing voice')\n")
            env = dict(os.environ, PATH=str(root) + os.pathsep + os.environ['PATH'], TTVIDEO_WHISPER_MODEL=str(model), PYTHONPATH=str(root))
            result = subprocess.run([sys.executable, str(ROOT / 'translate_video.py'), str(video), '--output', str(output)], env=env, capture_output=True, text=True, timeout=10)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('Mai Anh', result.stderr)
            self.assertFalse(marker.exists())
            self.assertFalse(output.exists())

    def test_missing_font_is_reported_before_inference(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            video, output, model = root / 'video.mp4', root / 'result.mp4', root / 'model.bin'
            model.touch()
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=size=320x240:rate=10', '-f', 'lavfi', '-i', 'sine', '-t', '1', '-c:v', 'mpeg4', '-c:a', 'aac', str(video)], check=True)
            marker = root / 'whisper-was-run'
            whisper = root / 'whisper-cli'
            whisper.write_text("#!/bin/sh\ntouch " + str(marker) + "\nexit 1\n")
            whisper.chmod(0o755)
            env = dict(os.environ, PATH=str(root) + os.pathsep + os.environ['PATH'], TTVIDEO_WHISPER_MODEL=str(model), TTVIDEO_FONT=str(root / 'missing.ttf'))
            result = subprocess.run([sys.executable, str(ROOT / 'translate_video.py'), str(video), '--output', str(output)], env=env, capture_output=True, text=True, timeout=10)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('font', result.stderr.lower())
            self.assertFalse(marker.exists())
            self.assertFalse(output.exists())

    def test_missing_model_fails_without_publishing_output(self):
        with tempfile.TemporaryDirectory() as directory:
            video = Path(directory) / 'video.mp4'
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=size=320x240:rate=10', '-f', 'lavfi', '-i', 'sine', '-t', '1', '-c:v', 'mpeg4', '-c:a', 'aac', str(video)], check=True)
            output = Path(directory) / 'result.mp4'
            env = dict(os.environ, TTVIDEO_WHISPER_MODEL=str(Path(directory) / 'missing.bin'))
            result = subprocess.run(
                [sys.executable, str(ROOT / 'translate_video.py'), str(video), '--output', str(output)],
                capture_output=True, text=True, env=env,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('model whisper', result.stderr.lower())
            self.assertFalse(output.exists())

class SuccessTests(unittest.TestCase):
    def test_multiple_segments_play_in_order_without_overlap(self):
        try:
            import PIL, numpy, importlib.metadata
            if importlib.metadata.version('vieneu') != '3.7.1':
                self.skipTest('requires voice environment')
        except (ImportError, importlib.metadata.PackageNotFoundError):
            self.skipTest('requires voice environment')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            video, output, model = root / 'video.mp4', root / 'result.mp4', root / 'model.bin'
            model.touch()
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=size=320x240:rate=10', '-f', 'lavfi', '-i', 'sine=frequency=1000:sample_rate=22050,volume=0.01', '-t', '6.4', '-c:v', 'mpeg4', '-c:a', 'aac', str(video)], check=True)
            fake_bin = root / 'bin'
            fake_bin.mkdir()
            whisper = fake_bin / 'whisper-cli'
            whisper.write_text("#!/usr/bin/env python3\nimport json,sys\np=sys.argv[sys.argv.index('-of')+1]\nopen(p+'.json','w').write(json.dumps({'transcription':[{'text':'第一句。','offsets':{'from':0,'to':1000}},{'text':'第二句。','offsets':{'from':1000,'to':2000}},{'text':'第三句','offsets':{'from':5000,'to':6000}}]}))\n")
            whisper.chmod(0o755)
            (root / 'vieneu.py').write_text("import numpy as np, wave\nclass Vieneu:\n def __init__(self, **kw): pass\n def get_preset_voice(self, name): return {}\n def infer(self, text, **kw): return np.sin(np.arange(44100)*0.03).astype('float32') * 0.2\n def save(self, audio, path):\n  with wave.open(str(path), 'wb') as f:\n   f.setnchannels(1); f.setsampwidth(2); f.setframerate(22050); f.writeframes((audio*32767).astype('<i2').tobytes())\n")
            class Handler(FakeOllamaHandler):
                calls = 0
                def do_POST(self):
                    self.rfile.read(int(self.headers['Content-Length']))
                    Handler.calls += 1
                    # A malformed first answer must be retried, not published.
                    translations = [{'id': 3, 'translation': 'Ba'}, {'id': 1, 'translation': 'Mot'}, {'id': 2, 'translation': 'Hai'}]
                    # JSON objects can contain duplicate IDs; silently keeping the last loses a segment.
                    content = '{"1":"Wrong","1":"Mot","2":"Hai","3":"Ba"}' if Handler.calls == 1 else json.dumps(translations)
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(json.dumps({'message': {'content': content}}).encode())
                def log_message(self, *args): pass
            server = HTTPServer(('127.0.0.1', 0), Handler)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            env = dict(os.environ, TTVIDEO_WHISPER_MODEL=str(model), TTVIDEO_OLLAMA_PORT=str(server.server_port), PYTHONPATH=str(root), PATH=str(fake_bin) + os.pathsep + os.environ['PATH'], http_proxy='http://127.0.0.1:9', no_proxy='', TTVIDEO_TRANSLATION_EDIT_PASS='0', TTVIDEO_OLLAMA_THINK='0')
            try:
                result = subprocess.run([sys.executable, str(ROOT / 'translate_video.py'), str(video), '--output', str(output)], env=env, capture_output=True, text=True)
            finally:
                server.shutdown(); server.server_close()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(Handler.calls, 2)
            self.assertIn('Mot', result.stdout)
            self.assertIn('Hai', result.stdout)
            self.assertIn('Ba', result.stdout)
            decoded = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(output), '-vn', '-ac', '1', '-ar', '22050', '-f', 'f32le', '-'], check=True, capture_output=True).stdout
            samples = numpy.frombuffer(decoded, dtype='<f4')
            # Allow 1.4 s for the final 2 s TTS waveform at the default 1.5×.
            # The last sentence fits only if the preferred 0.2 s delay is relaxed.
            # Check near its end as well as its start, to catch truncation.
            for second in (0.5, 1.7, 5.5, 6.1):
                self.assertGreater(numpy.max(numpy.abs(samples[int(second*22050):int((second+.1)*22050)])), .01)
            self.assertLess(numpy.max(numpy.abs(samples[int(3*22050):int(4*22050)])), .01)
            self.assertAlmostEqual(float(__import__('json').loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_format', '-of', 'json', str(output)]))['format']['duration']), 6.4, delta=.1)

    def test_fragmented_speech_is_translated_as_a_complete_phrase(self):
        try:
            import PIL, numpy, importlib.metadata
            if importlib.metadata.version('vieneu') != '3.7.1':
                self.skipTest('requires voice environment')
        except (ImportError, importlib.metadata.PackageNotFoundError):
            self.skipTest('requires voice environment')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            video, output, model = root / 'video.mp4', root / 'result.mp4', root / 'model.bin'
            model.touch()
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=size=320x240:rate=10', '-f', 'lavfi', '-i', 'sine=frequency=1000:sample_rate=22050,volume=0.01', '-t', '6.4', '-c:v', 'mpeg4', '-c:a', 'aac', str(video)], check=True)
            fake_bin = root / 'bin'
            fake_bin.mkdir()
            whisper = fake_bin / 'whisper-cli'
            whisper.write_text("#!/usr/bin/env python3\nimport json,sys\np=sys.argv[sys.argv.index('-of')+1]\nopen(p+'.json','w').write(json.dumps({'transcription':[{'text':'第一','offsets':{'from':0,'to':1000}},{'text':'句话。','offsets':{'from':1000,'to':2000}},{'text':'第三句','offsets':{'from':5000,'to':6000}}]}))\n")
            whisper.chmod(0o755)
            (root / 'vieneu.py').write_text("import numpy as np, wave\nclass Vieneu:\n def __init__(self, **kw): pass\n def get_preset_voice(self, name): return {}\n def infer(self, text, **kw): return np.sin(np.arange(44100)*0.03).astype('float32') * 0.2\n def save(self, audio, path):\n  with wave.open(str(path), 'wb') as f:\n   f.setnchannels(1); f.setsampwidth(2); f.setframerate(22050); f.writeframes((audio*32767).astype('<i2').tobytes())\n")
            class Handler(FakeOllamaHandler):
                calls = 0
                def do_POST(self):
                    self.rfile.read(int(self.headers['Content-Length']))
                    Handler.calls += 1
                    # A malformed first answer must be retried, not published.
                    translations = [{'id': 1, 'translation': 'Mot cau'}, {'id': 2, 'translation': 'Ba'}]
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(json.dumps({'message': {'content': json.dumps(translations)}}).encode())
                def log_message(self, *args): pass
            server = HTTPServer(('127.0.0.1', 0), Handler)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            env = dict(os.environ, TTVIDEO_WHISPER_MODEL=str(model), TTVIDEO_OLLAMA_PORT=str(server.server_port), PYTHONPATH=str(root), PATH=str(fake_bin) + os.pathsep + os.environ['PATH'], TTVIDEO_TRANSLATION_EDIT_PASS='0', TTVIDEO_OLLAMA_THINK='0')
            try:
                result = subprocess.run([sys.executable, str(ROOT / 'translate_video.py'), str(video), '--output', str(output)], env=env, capture_output=True, text=True)
            finally:
                server.shutdown(); server.server_close()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(Handler.calls, 1)
            self.assertIn('第一句话。', result.stdout)
            self.assertIn('Mot cau', result.stdout)
            self.assertIn('Ba', result.stdout)
            decoded = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(output), '-vn', '-ac', '1', '-ar', '22050', '-f', 'f32le', '-'], check=True, capture_output=True).stdout
            samples = numpy.frombuffer(decoded, dtype='<f4')
            # Allow 1.4 s for the final 2 s TTS waveform at the default 1.5×.
            # The last sentence fits only if the preferred 0.2 s delay is relaxed.
            # Check near its end as well as its start, to catch truncation.
            for second in (0.5, 5.5, 6.1):
                self.assertGreater(numpy.max(numpy.abs(samples[int(second*22050):int((second+.1)*22050)])), .01)
            self.assertLess(numpy.max(numpy.abs(samples[int(3*22050):int(4*22050)])), .01)
            self.assertAlmostEqual(float(__import__('json').loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_format', '-of', 'json', str(output)]))['format']['duration']), 6.4, delta=.1)

    def test_phrase_spanning_five_seconds_is_kept_together(self):
        try:
            import PIL, numpy, importlib.metadata
            if importlib.metadata.version('vieneu') != '3.7.1':
                self.skipTest('requires voice environment')
        except (ImportError, importlib.metadata.PackageNotFoundError):
            self.skipTest('requires voice environment')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            video, output, model = root / 'video.mp4', root / 'result.mp4', root / 'model.bin'
            model.touch()
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=size=320x240:rate=10', '-f', 'lavfi', '-i', 'sine=frequency=1000:sample_rate=22050,volume=0.01', '-t', '9.4', '-c:v', 'mpeg4', '-c:a', 'aac', str(video)], check=True)
            fake_bin = root / 'bin'
            fake_bin.mkdir()
            whisper = fake_bin / 'whisper-cli'
            whisper.write_text("#!/usr/bin/env python3\nimport json,sys\np=sys.argv[sys.argv.index('-of')+1]\nopen(p+'.json','w').write(json.dumps({'transcription':[{'text':'第一','offsets':{'from':0,'to':3000}},{'text':'句话。','offsets':{'from':3000,'to':5500}},{'text':'第三句','offsets':{'from':8000,'to':9000}}]}))\n")
            whisper.chmod(0o755)
            (root / 'vieneu.py').write_text("import numpy as np, wave\nclass Vieneu:\n def __init__(self, **kw): pass\n def get_preset_voice(self, name): return {}\n def infer(self, text, **kw): return np.sin(np.arange(44100)*0.03).astype('float32') * 0.2\n def save(self, audio, path):\n  with wave.open(str(path), 'wb') as f:\n   f.setnchannels(1); f.setsampwidth(2); f.setframerate(22050); f.writeframes((audio*32767).astype('<i2').tobytes())\n")
            class Handler(FakeOllamaHandler):
                calls = 0
                def do_POST(self):
                    self.rfile.read(int(self.headers['Content-Length']))
                    Handler.calls += 1
                    # A malformed first answer must be retried, not published.
                    translations = [{'id': 1, 'translation': 'Mot cau'}, {'id': 2, 'translation': 'Ba'}]
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(json.dumps({'message': {'content': json.dumps(translations)}}).encode())
                def log_message(self, *args): pass
            server = HTTPServer(('127.0.0.1', 0), Handler)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            env = dict(os.environ, TTVIDEO_WHISPER_MODEL=str(model), TTVIDEO_OLLAMA_PORT=str(server.server_port), PYTHONPATH=str(root), PATH=str(fake_bin) + os.pathsep + os.environ['PATH'], TTVIDEO_TRANSLATION_EDIT_PASS='0', TTVIDEO_OLLAMA_THINK='0')
            try:
                result = subprocess.run([sys.executable, str(ROOT / 'translate_video.py'), str(video), '--output', str(output)], env=env, capture_output=True, text=True)
            finally:
                server.shutdown(); server.server_close()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(Handler.calls, 1)
            self.assertIn('第一句话。', result.stdout)
            self.assertIn('Mot cau', result.stdout)
            self.assertIn('Ba', result.stdout)
            decoded = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(output), '-vn', '-ac', '1', '-ar', '22050', '-f', 'f32le', '-'], check=True, capture_output=True).stdout
            samples = numpy.frombuffer(decoded, dtype='<f4')
            # Allow 1.4 s for the final 2 s TTS waveform at the default 1.5×.
            # The last sentence fits only if the preferred 0.2 s delay is relaxed.
            # Check near its end as well as its start, to catch truncation.
            for second in (0.5, 8.5, 9.1):
                self.assertGreater(numpy.max(numpy.abs(samples[int(second*22050):int((second+.1)*22050)])), .01)
            self.assertLess(numpy.max(numpy.abs(samples[int(3*22050):int(4*22050)])), .01)
            self.assertAlmostEqual(float(__import__('json').loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_format', '-of', 'json', str(output)]))['format']['duration']), 9.4, delta=.1)

    def test_many_segments_remain_linked_across_translation_batches(self):
        try:
            import PIL, numpy, importlib.metadata
            if importlib.metadata.version('vieneu') != '3.7.1':
                self.skipTest('requires voice environment')
        except (ImportError, importlib.metadata.PackageNotFoundError):
            self.skipTest('requires voice environment')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            video, output, model = root / 'video.mp4', root / 'result.mp4', root / 'model.bin'
            model.touch()
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=size=320x240:rate=10', '-f', 'lavfi', '-i', 'sine=frequency=1000:sample_rate=22050,volume=0.01', '-t', '15', '-c:v', 'mpeg4', '-c:a', 'aac', str(video)], check=True)
            fake_bin = root / 'bin'
            fake_bin.mkdir()
            whisper = fake_bin / 'whisper-cli'
            whisper.write_text("#!/usr/bin/env python3\nimport json,sys\np=sys.argv[sys.argv.index('-of')+1]\nopen(p+'.json','w').write(json.dumps({'transcription':[{'text':'第%d句'%i,'offsets':{'from':(i-1)*1700,'to':(i-1)*1700+1000}} for i in range(1,9)]}))\n")
            whisper.chmod(0o755)
            (root / 'vieneu.py').write_text("import numpy as np, wave\nclass Vieneu:\n def __init__(self, **kw): pass\n def get_preset_voice(self, name): return {}\n def infer(self, text, **kw): return np.sin(np.arange(44100)*0.03).astype('float32') * 0.2\n def save(self, audio, path):\n  with wave.open(str(path), 'wb') as f:\n   f.setnchannels(1); f.setsampwidth(2); f.setframerate(22050); f.writeframes((audio*32767).astype('<i2').tobytes())\n")
            class Handler(FakeOllamaHandler):
                calls = 0
                def do_POST(self):
                    request = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                    target = json.loads(request['messages'][-1]['content'])['segments']
                    Handler.calls += 1
                    translations = [] if len(target) == 3 and target[0]['id'] == 4 else [{'id': item['id'], 'translation': 'Doan %d' % item['id']} for item in reversed(target)]
                    if len(target) == 1:
                        translations = {str(item['id']): item['translation'] for item in translations}
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(json.dumps({'message': {'content': json.dumps(translations)}}).encode())
                def log_message(self, *args): pass
            server = HTTPServer(('127.0.0.1', 0), Handler)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            env = dict(os.environ, TTVIDEO_WHISPER_MODEL=str(model), TTVIDEO_OLLAMA_PORT=str(server.server_port), PYTHONPATH=str(root), PATH=str(fake_bin) + os.pathsep + os.environ['PATH'], TTVIDEO_TRANSLATION_EDIT_PASS='0', TTVIDEO_OLLAMA_THINK='0')
            try:
                result = subprocess.run([sys.executable, str(ROOT / 'translate_video.py'), str(video), '--output', str(output)], env=env, capture_output=True, text=True)
            finally:
                server.shutdown(); server.server_close()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(Handler.calls, 8)
            for number in range(1, 9):
                line = next(line for line in result.stdout.splitlines() if line.startswith(f'Đoạn {number} nguồn'))
                self.assertIn(f'Doan {number}', line)
            self.assertTrue(output.exists())

    def test_local_pipeline_produces_decodable_video(self):
        try:
            import PIL  # noqa: F401
            import numpy  # noqa: F401
            import importlib.metadata
            if importlib.metadata.version('vieneu') != '3.7.1':
                self.skipTest('requires voice environment')
        except (ImportError, importlib.metadata.PackageNotFoundError):
            self.skipTest('requires voice environment')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            video, output, model = root / 'video.mp4', root / 'result.mp4', root / 'model.bin'
            model.touch()
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=size=320x240:rate=10', '-f', 'lavfi', '-i', 'sine=frequency=1000:sample_rate=22050,volume=0.01', '-t', '5', '-c:v', 'mpeg4', '-c:a', 'aac', str(video)], check=True)
            fake_bin = root / 'bin'
            fake_bin.mkdir()
            whisper = fake_bin / 'whisper-cli'
            whisper.write_text("#!/usr/bin/env python3\nimport json,sys\np=sys.argv[sys.argv.index('-of')+1]\nopen(p+'.json','w').write(json.dumps({'transcription':[{'text':'你好','offsets':{'from':0,'to':1000}}]}))\n")
            whisper.write_text(whisper.read_text().replace("import json,sys\n", "import json,sys,os\nif os.environ.get('RACE_OUTPUT'): open(os.environ['RACE_OUTPUT'], 'w').write('existing')\n"))
            whisper.chmod(0o755)
            (root / 'vieneu.py').write_text("import numpy as np, wave\nclass Vieneu:\n def __init__(self, **kw): pass\n def get_preset_voice(self, name): return {}\n def infer(self, text, **kw): return np.sin(np.arange(44100)*0.03).astype('float32') * 0.2\n def save(self, audio, path):\n  with wave.open(str(path), 'wb') as f:\n   f.setnchannels(1); f.setsampwidth(2); f.setframerate(22050); f.writeframes((audio*32767).astype('<i2').tobytes())\n")
            voice_file = root / 'vieneu.py'
            voice_file.write_text(voice_file.read_text().replace(" def infer(self, text, **kw): return", " def infer(self, text, **kw):\n  import os, errno\n  p=os.environ.get('TTS_FAILURE_COUNTER')\n  if p and not os.path.exists(p):\n   open(p, 'w').write('failed once')\n   raise OSError(errno.EAGAIN, 'temporarily unavailable')\n  return"))
            class Handler(FakeOllamaHandler):
                def do_POST(self):
                    self.rfile.read(int(self.headers['Content-Length']))
                    payload = json.dumps({'message': {'content': json.dumps([{'id': 1, 'translation': 'Xin chao'}])}}).encode()
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(payload)
                def log_message(self, *args):
                    pass
            server = HTTPServer(('127.0.0.1', 0), Handler)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            env = dict(os.environ, TTVIDEO_WHISPER_MODEL=str(model), TTVIDEO_OLLAMA_PORT=str(server.server_port), PYTHONPATH=str(root), PATH=str(fake_bin) + os.pathsep + os.environ['PATH'], TTVIDEO_TRANSLATION_EDIT_PASS='0', TTVIDEO_OLLAMA_THINK='0')
            try:
                raced = root / 'raced.mp4'
                race_env = dict(env, RACE_OUTPUT=str(raced))
                collision = subprocess.run([sys.executable, str(ROOT / 'translate_video.py'), str(video), '--output', str(raced)], env=race_env, capture_output=True, text=True)
                self.assertNotEqual(collision.returncode, 0)
                self.assertEqual(raced.read_text(), 'existing')
                self.assertNotIn('Video hoàn chỉnh', collision.stdout)
                real_ffmpeg = subprocess.check_output(['which', 'ffmpeg'], text=True).strip()
                fake_ffmpeg = fake_bin / 'ffmpeg'
                fake_ffmpeg.write_text("#!/usr/bin/env python3\nimport os,sys,struct\nif 'f32le' in sys.argv and os.environ.get('BAD_AUDIO'):\n open(sys.argv[-1], 'wb').write(struct.pack('<f', float(os.environ['BAD_AUDIO']))*1000); sys.exit(0)\nos.execv(" + repr(real_ffmpeg) + ", [" + repr(real_ffmpeg) + "] + sys.argv[1:])\n")
                fake_ffmpeg.chmod(0o755)
                for invalid in ('0', 'nan', '1.1'):
                    bad = subprocess.run([sys.executable, str(ROOT / 'translate_video.py'), str(video), '--output', str(output)], env=dict(env, BAD_AUDIO=invalid), capture_output=True, text=True)
                    self.assertNotEqual(bad.returncode, 0)
                    self.assertIn('âm thanh', bad.stderr.lower())
                    self.assertFalse(output.exists())
                result = subprocess.run([sys.executable, str(ROOT / 'translate_video.py'), str(video), '--output', str(output)], env=dict(env, TTS_FAILURE_COUNTER=str(root / 'tts-failed')), capture_output=True, text=True)
            finally:
                server.shutdown()
                server.server_close()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(output.is_file())
            subprocess.run(['ffmpeg', '-v', 'error', '-i', str(output), '-f', 'null', '-'], check=True)
            # The synthetic TTS lasts two seconds; at the default 1.5× its audible output lasts 2 / 1.5 s.
            decoded = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(output), '-vn', '-ac', '1', '-ar', '22050', '-f', 'f32le', '-'], check=True, capture_output=True).stdout
            import numpy as np
            samples = np.frombuffer(decoded, dtype='<f4')
            active = np.flatnonzero(np.abs(samples) > 0.01)
            self.assertGreater(active.size, 0)
            self.assertAlmostEqual((active[-1] - active[0]) / 22050, 2 / 1.5, delta=0.03)

    def test_long_caption_is_split_into_successive_cues(self):
        try:
            import PIL  # noqa: F401
            import numpy  # noqa: F401
            import importlib.metadata
            if importlib.metadata.version('vieneu') != '3.7.1':
                self.skipTest('requires voice environment')
        except (ImportError, importlib.metadata.PackageNotFoundError):
            self.skipTest('requires voice environment')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            video, output, model = root / 'video.mp4', root / 'result.mp4', root / 'model.bin'
            model.touch()
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=size=320x240:rate=10', '-f', 'lavfi', '-i', 'sine=frequency=1000:sample_rate=22050,volume=0.01', '-t', '5', '-c:v', 'mpeg4', '-c:a', 'aac', str(video)], check=True)
            fake_bin = root / 'bin'
            fake_bin.mkdir()
            whisper = fake_bin / 'whisper-cli'
            whisper.write_text("#!/usr/bin/env python3\nimport json,sys\np=sys.argv[sys.argv.index('-of')+1]\nopen(p+'.json','w').write(json.dumps({'transcription':[{'text':'你好','offsets':{'from':0,'to':1000}}]}))\n")
            whisper.chmod(0o755)
            (root / 'vieneu.py').write_text("import numpy as np, wave\nclass Vieneu:\n def __init__(self, **kw): pass\n def get_preset_voice(self, name): return {}\n def infer(self, text, **kw): return np.sin(np.arange(44100)*0.03).astype('float32') * 0.2\n def save(self, audio, path):\n  with wave.open(str(path), 'wb') as f:\n   f.setnchannels(1); f.setsampwidth(2); f.setframerate(22050); f.writeframes((audio*32767).astype('<i2').tobytes())\n")
            class Handler(FakeOllamaHandler):
                def do_POST(self):
                    self.rfile.read(int(self.headers['Content-Length']))
                    payload = json.dumps({'message': {'content': json.dumps([{'id': 1, 'translation': 'Xin chao moi nguoi chung ta se cung nhau di dao trong cong vien va ngam nhung bong hoa rat dep vao buoi sang'}])}}).encode()
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(payload)
                def log_message(self, *args):
                    pass
            server = HTTPServer(('127.0.0.1', 0), Handler)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            env = dict(os.environ, TTVIDEO_WHISPER_MODEL=str(model), TTVIDEO_OLLAMA_PORT=str(server.server_port), PYTHONPATH=str(root), PATH=str(fake_bin) + os.pathsep + os.environ['PATH'], TTVIDEO_TRANSLATION_EDIT_PASS='0', TTVIDEO_OLLAMA_THINK='0')
            try:
                result = subprocess.run([sys.executable, str(ROOT / 'translate_video.py'), str(video), '--output', str(output)], env=env, capture_output=True, text=True)
            finally:
                server.shutdown()
                server.server_close()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(output.is_file())
            subprocess.run(['ffmpeg', '-v', 'error', '-i', str(output), '-f', 'null', '-'], check=True)
            frames = []
            for second in (0.4, 1.2):
                image = subprocess.check_output(['ffmpeg', '-v', 'error', '-ss', str(second), '-i', str(output), '-frames:v', '1', '-f', 'image2pipe', '-vcodec', 'png', '-'])
                frames.append(image)
            self.assertNotEqual(frames[0], frames[1])
            # One continuous fake voice lasts ~1.33 s, starting at 0.2 s.
            # The first four-word display ends near 0.42 s on a 10 fps video.
            from PIL import Image
            import io
            masks = []
            for second in (0.4, 0.5, 0.6):
                data = subprocess.check_output(['ffmpeg', '-v', 'error', '-ss', str(second), '-i', str(output), '-frames:v', '1', '-f', 'image2pipe', '-vcodec', 'png', '-'])
                picture = Image.open(io.BytesIO(data)).convert('RGB')
                masks.append({(x, y) for y in range(picture.height) for x in range(picture.width)
                              if (lambda p: p[0] > 170 and p[1] > 140 and p[2] < 100)(picture.getpixel((x, y)))})
            self.assertTrue(all(masks))
            self.assertGreater(len(masks[0] ^ masks[1]), 20)
            self.assertLess(len(masks[1] ^ masks[2]), 20)
            # Many short displays must not multiply the synthesized audio.
            import numpy as np
            decoded = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(output), '-vn', '-ac', '1', '-ar', '22050', '-f', 'f32le', '-'])
            active = np.flatnonzero(np.abs(np.frombuffer(decoded, dtype='<f4')) > .01)
            self.assertGreater((active[-1] - active[0]) / 22050, 1.1)
            self.assertLess((active[-1] - active[0]) / 22050, 1.4)

    def test_batch_processes_every_video_in_input_folder_into_output_folder(self):
        try:
            import PIL, numpy, importlib.metadata
            if importlib.metadata.version('vieneu') != '3.7.1':
                self.skipTest('requires voice environment')
        except (ImportError, importlib.metadata.PackageNotFoundError):
            self.skipTest('requires voice environment')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inputs, outputs, model = root / 'inputs', root / 'outputs', root / 'model.bin'
            inputs.mkdir()
            model.touch()
            for name in ('first.mp4', 'second.mp4'):
                subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=size=320x240:rate=10', '-f', 'lavfi', '-i', 'sine=frequency=1000:sample_rate=22050,volume=0.01', '-t', '3', '-c:v', 'mpeg4', '-c:a', 'aac', str(inputs / name)], check=True)
            # A pre-existing output must be skipped rather than overwritten.
            outputs.mkdir()
            (outputs / 'second-vi.mp4').write_text('existing')
            fake_bin = root / 'bin'
            fake_bin.mkdir()
            whisper = fake_bin / 'whisper-cli'
            whisper.write_text("#!/usr/bin/env python3\nimport json,sys\np=sys.argv[sys.argv.index('-of')+1]\nopen(p+'.json','w').write(json.dumps({'transcription':[{'text':'你好','offsets':{'from':0,'to':900}}]}))\n")
            whisper.chmod(0o755)
            (root / 'vieneu.py').write_text("import numpy as np, wave\nclass Vieneu:\n def __init__(self, **kw): pass\n def get_preset_voice(self, name): return {}\n def infer(self, text, **kw): return np.sin(np.arange(44100)*0.03).astype('float32') * 0.2\n def save(self, audio, path):\n  with wave.open(str(path), 'wb') as f:\n   f.setnchannels(1); f.setsampwidth(2); f.setframerate(22050); f.writeframes((audio*32767).astype('<i2').tobytes())\n")
            class Handler(FakeOllamaHandler):
                def do_POST(self):
                    self.rfile.read(int(self.headers['Content-Length']))
                    payload = json.dumps({'message': {'content': json.dumps([{'id': 1, 'translation': 'Xin chao'}])}}).encode()
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(payload)
                def log_message(self, *args):
                    pass
            server = HTTPServer(('127.0.0.1', 0), Handler)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            env = dict(os.environ, TTVIDEO_WHISPER_MODEL=str(model), TTVIDEO_OLLAMA_PORT=str(server.server_port), PYTHONPATH=str(root), PATH=str(fake_bin) + os.pathsep + os.environ['PATH'], TTVIDEO_TRANSLATION_EDIT_PASS='0', TTVIDEO_OLLAMA_THINK='0')
            try:
                result = subprocess.run([sys.executable, str(ROOT / 'translate_video.py'), str(inputs), '--output', str(outputs)], env=env, capture_output=True, text=True)
            finally:
                server.shutdown()
                server.server_close()
            # "second" was skipped (pre-existing output), so the batch overall fails,
            # but the unrelated "first" video must still have been published.
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('Bỏ qua second.mp4', result.stderr)
            self.assertTrue((outputs / 'first-vi.mp4').is_file())
            self.assertEqual((outputs / 'second-vi.mp4').read_text(), 'existing')
            subprocess.run(['ffmpeg', '-v', 'error', '-i', str(outputs / 'first-vi.mp4'), '-f', 'null', '-'], check=True)

    def test_jobs_manifest_loads_tts_model_once_for_the_whole_batch(self):
        # The old per-segment subprocess reloaded the TTS model for every
        # subtitle; the stage-batched engine must load it exactly once for
        # the whole batch (across both videos, both voices), not once per
        # video and not once per segment.
        try:
            import PIL, numpy, importlib.metadata
            if importlib.metadata.version('vieneu') != '3.7.1':
                self.skipTest('requires voice environment')
        except (ImportError, importlib.metadata.PackageNotFoundError):
            self.skipTest('requires voice environment')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inputs, outputs, model = root / 'inputs', root / 'outputs', root / 'model.bin'
            inputs.mkdir()
            model.touch()
            for name in ('first.mp4', 'second.mp4'):
                subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=size=320x240:rate=10', '-f', 'lavfi', '-i', 'sine=frequency=1000:sample_rate=22050,volume=0.01', '-t', '8', '-c:v', 'mpeg4', '-c:a', 'aac', str(inputs / name)], check=True)
            fake_bin = root / 'bin'
            fake_bin.mkdir()
            whisper = fake_bin / 'whisper-cli'
            # Two fragments per video, spaced well apart: if the TTS model were
            # still reloaded per segment (the old behaviour), that alone would
            # be 4 model loads.
            whisper.write_text("#!/usr/bin/env python3\nimport json,sys\np=sys.argv[sys.argv.index('-of')+1]\nopen(p+'.json','w').write(json.dumps({'transcription':[{'text':'你好。','offsets':{'from':0,'to':900}},{'text':'再见','offsets':{'from':4000,'to':4900}}]}))\n")
            whisper.chmod(0o755)
            counter = root / 'tts-model-loads'
            (root / 'vieneu.py').write_text(
                "import numpy as np, os, wave\n"
                "class Vieneu:\n"
                " def __init__(self, **kw):\n"
                "  with open(os.environ['TTS_INIT_COUNTER'], 'a') as f: f.write('x\\n')\n"
                " def get_preset_voice(self, name): return {}\n"
                " def infer(self, text, **kw): return np.sin(np.arange(44100)*0.03).astype('float32') * 0.2\n"
                " def save(self, audio, path):\n"
                "  with wave.open(str(path), 'wb') as f:\n"
                "   f.setnchannels(1); f.setsampwidth(2); f.setframerate(22050); f.writeframes((audio*32767).astype('<i2').tobytes())\n")
            class Handler(FakeOllamaHandler):
                def do_POST(self):
                    body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                    user_content = json.loads(body['messages'][-1]['content'])
                    translations = [{'id': seg['id'], 'translation': f"Dich {seg['id']}"} for seg in user_content['segments']]
                    payload = json.dumps({'message': {'content': json.dumps(translations)}}).encode()
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(payload)
                def log_message(self, *args):
                    pass
            server = HTTPServer(('127.0.0.1', 0), Handler)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            manifest = root / 'jobs.json'
            manifest.write_text(json.dumps([
                {'video': str(inputs / 'first.mp4'), 'output': str(outputs / 'first-vi.mp4'), 'voice_name': 'Mai Anh'},
                {'video': str(inputs / 'second.mp4'), 'output': str(outputs / 'second-vi.mp4'), 'voice_name': 'Mai Anh'},
            ]))
            env = dict(os.environ, TTVIDEO_WHISPER_MODEL=str(model), TTVIDEO_OLLAMA_PORT=str(server.server_port),
                       PYTHONPATH=str(root), PATH=str(fake_bin) + os.pathsep + os.environ['PATH'],
                       TTVIDEO_TRANSLATION_EDIT_PASS='0', TTVIDEO_OLLAMA_THINK='0', TTS_INIT_COUNTER=str(counter))
            try:
                result = subprocess.run([sys.executable, str(ROOT / 'translate_video.py'), '--jobs-manifest', str(manifest)],
                                         env=env, capture_output=True, text=True)
            finally:
                server.shutdown()
                server.server_close()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((outputs / 'first-vi.mp4').is_file())
            self.assertTrue((outputs / 'second-vi.mp4').is_file())
            # One load for the shared voice preflight check (both jobs use the
            # same voice) plus one for the persistent TTS worker that serves
            # every segment of both videos: 2 total, not one per video/segment
            # (which would be 1 preflight check per video + 4 segments = 6).
            self.assertEqual(counter.read_text().count('x'), 2)


if __name__ == '__main__':
    unittest.main()
