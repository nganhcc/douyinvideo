import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import signal
import time
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

ROOT = Path(__file__).resolve().parents[1]


class FakeOllamaHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"models":[{"name":"qwen3:8b"}]}')

    def log_message(self, *args):
        pass


class SubtitleCommandTests(unittest.TestCase):
    def run_clip(self, unmatched=False, overlap=False, static=False, han_translation=False, empty=False, no_boxes=False, near=False, high=False, complex_clear=False, unknown=False, unclear=False, unresolved=False, clear_difference=False, disagreement=False, moving=False, size=None, changing_scene=False, strong_disagreement=False, low_multi=False, streamed=False, silent_hallucination=False, quiet_unclear=False, zero_hallucination=False, leading_silence=False, progress=False, cancel=False, ocr_timeout=False, sampled=False, excessive_samples=False, schedule=None, sampled_worker=False, placement=None, ocr_case=None):
        try:
            import PIL  # noqa
            import numpy  # noqa
            import importlib.metadata
            if importlib.metadata.version('vieneu') != '3.7.1':
                self.skipTest('requires voice environment')
        except (ImportError, importlib.metadata.PackageNotFoundError):
            self.skipTest('requires voice environment')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            video, output, model = root / 'video.mp4', root / 'result.mp4', root / 'model.bin'
            model.touch()
            # White rectangle marks the original subtitle; blue marks unrelated scene text.
            background = 'testsrc2=size=320x240:rate=10' if complex_clear else 'color=black:size=320x240:rate=10'
            if size:
                background = f'color=black:size={size[0]}x{size[1]}:rate=10'
            filter_graph = 'null' if complex_clear or size else "drawbox=x=60:y=190:w=200:h=15:color=white:t=fill:enable='between(t,0.5,2.5)',drawbox=x=20:y=60:w=90:h=15:color=blue:t=fill"
            if moving:
                filter_graph = "drawbox=x=60:y=190:w=200:h=12:color=white:t=fill:enable='between(t,0.5,2.5)',drawbox=x=60:y=205:w=200:h=12:color=white:t=fill:enable='between(t,0.5,2.5)',drawbox=x=60:y=150:w=200:h=12:color=white:t=fill:enable='between(t,3,4.5)',drawbox=x=60:y=165:w=200:h=12:color=white:t=fill:enable='between(t,3,4.5)'"
            if sampled_worker == 'same-frame':
                background = background.replace('rate=10', 'rate=1')
            if sampled_worker == 'vfr':
                filter_graph += ",select='not(eq(mod(n,3),1))'"
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', background, '-f', 'lavfi', '-i', ('sine=frequency=1000:sample_rate=22050,volume=0.01,volume=0:enable=\'gte(t,3)\'' if silent_hallucination or zero_hallucination else 'sine=frequency=1000:sample_rate=22050,volume=0.01,volume=0:enable=\'lt(t,2)\'' if leading_silence else 'sine=frequency=1000:sample_rate=22050,volume=0.01'), '-vf', filter_graph, '-t', str(placement.get('duration', 5)) if placement else str(schedule['duration']) if schedule else '0.2' if sampled_worker == 'short' else '0.8' if sampled_worker == 'same-frame' else '5', '-c:v', 'mpeg4', '-fps_mode', 'vfr', '-c:a', 'aac', str(video)], check=True)
            fake_bin = root / 'bin'
            fake_bin.mkdir()
            whisper = fake_bin / 'whisper-cli'
            whisper.write_text("#!/usr/bin/env python3\nimport json,sys\np=sys.argv[sys.argv.index('-of')+1]\nopen(p+'.json','w').write(json.dumps({'transcription':[{'text':'你好世界','offsets':{'from':500,'to':2500}}]}))\n")
            if silent_hallucination or quiet_unclear or zero_hallucination:
                whisper.write_text("#!/usr/bin/env python3\nimport json,sys\np=sys.argv[sys.argv.index('-of')+1]\nopen(p+'.json','w').write(json.dumps({'transcription':[{'text':'你好世界','offsets':{'from':500,'to':2500}},{'text':'字','tokens':[{'text':'字','p':0.1}],'offsets':{'from':4000,'to':4800}}]}))\n")
            if leading_silence:
                whisper.write_text(whisper.read_text().replace("'from':500", "'from':0"))
            if zero_hallucination:
                whisper.write_text(whisper.read_text().replace("'to':4800", "'to':4000"))
            if low_multi:
                whisper.write_text(whisper.read_text().replace("'text':'你好世界'", "'text':'今天给大家推荐你的网站','tokens':[{'text':'今天给大家推荐','p':0.99},{'text':'你的','p':0.25},{'text':'网站','p':0.99}]"))
            if strong_disagreement:
                whisper.write_text(whisper.read_text().replace("'text':'你好世界'", "'text':'有一帮人在那藏着椰子','tokens':[{'text':'有一帮人在那藏着椰子','p':0.99}]"))
            if unclear or unresolved or clear_difference or disagreement:
                whisper.write_text(whisper.read_text().replace("'text':'你好世界'", "'text':'你好世畀','tokens':[{'text':'[_BEG_]','p':0.5},{'text':'你好世','p':0.99},{'text':'畀','p':0.1},{'text':'[_TT_50]','p':0.1}]"))
            if disagreement:
                whisper.write_text(whisper.read_text().replace("'p':0.1", "'p':0.57"))
            if clear_difference:
                whisper.write_text(whisper.read_text().replace("'p':0.1", "'p':0.99"))
            if sampled_worker:
                whisper.write_text(whisper.read_text().replace("'from':500", "'from':0" if sampled_worker in ('short', 'same-frame') else "'from':550").replace("'to':2500", "'to':100" if sampled_worker in ('short', 'same-frame') else "'to':2500"))
            if schedule:
                whisper.write_text("#!/usr/bin/env python3\nimport json,sys\np=sys.argv[sys.argv.index('-of')+1]\nopen(p+'.json','w').write(" + repr(json.dumps({'transcription': schedule['fragments']})) + ")\n")
            if placement:
                whisper.write_text("#!/usr/bin/env python3\nimport json,sys\np=sys.argv[sys.argv.index('-of')+1]\nopen(p+'.json','w').write(" + repr(json.dumps({'transcription': placement['fragments']})) + ")\n")
            whisper.chmod(0o755)
            (root / 'vieneu.py').write_text("import numpy as np, wave\nclass Vieneu:\n def __init__(self, **kw): pass\n def get_preset_voice(self, name): return {}\n def infer(self, text, **kw): return np.sin(np.arange(44100)*0.03).astype('float32') * 0.2\n def save(self, audio, path):\n  with wave.open(str(path), 'wb') as f:\n   f.setnchannels(1); f.setsampwidth(2); f.setframerate(22050); f.writeframes((audio*32767).astype('<i2').tobytes())\n")
            if quiet_unclear or schedule:
                (root / 'vieneu.py').write_text((root / 'vieneu.py').read_text().replace('np.arange(44100)', 'np.arange(22050)'))
            # OCR adapter is a substitute for the local model, and reports the two marked regions.
            ocr = root / 'ocr.py'
            ocr.write_text("import json,sys\njson.dump([{'time':0.0,'boxes':[{'text':'广告','box':[20,60,110,75]}]},{'time':1.0,'boxes':[{'text':'广告','box':[20,60,110,75]},{'text':'你好世界','box':[60,190,260,205],'confidence':0.99}]},{'time':2.0,'boxes':[{'text':'广告','box':[20,60,110,75]},{'text':'你好世界','box':[60,190,260,205],'confidence':0.99}]},{'time':3.0,'boxes':[{'text':'广告','box':[20,60,110,75]}]}],sys.stdout)\n")
            if low_multi:
                ocr.write_text(ocr.read_text().replace('你好世界', '今天给大家推荐一个网站'))
            if strong_disagreement:
                ocr.write_text(ocr.read_text().replace('你好世界', '有一帮人在那藏着掖着'))
            if changing_scene:
                ocr.write_text(ocr.read_text().replace("{'time':2.0,'boxes':[{'text':'广告'", "{'time':2.0,'boxes':[{'text':'网站'"))
            if unresolved:
                ocr.write_text("import json; print(json.dumps([{'time': t, 'detector_checked': True, 'boxes': []} for t in (0,1,2,3)]))")
            if unmatched:
                ocr.write_text(ocr.read_text().replace('你好世界', '完全不同'))
            if overlap:
                ocr.write_text(ocr.read_text().replace('[20,60,110,75]', '[120,150,200,165]'))
            if static:
                ocr.write_text("import json; print(json.dumps([{'time': t, 'boxes': [{'text': '你好世界', 'box': [60,140,260,155]}]} for t in (0,1,2,3)]))")
            if high:
                ocr.write_text(ocr.read_text().replace('[60,190,260,205]', '[10,50,210,65]'))
            if near:
                ocr.write_text(ocr.read_text().replace('[20,60,110,75]', '[120,145,200,160]'))
            if empty:
                ocr.write_text("print('[]')")
            if no_boxes:
                ocr.write_text("import json; print(json.dumps([{'time':t,'boxes':[]} for t in (0,1,2,3)]))")
            if complex_clear:
                ocr.write_text("import json; print(json.dumps([{'time':t/10,'detector_checked':True,'boxes':[]} for t in range(50)]))")
            if unknown:
                ocr.write_text("import json; print(json.dumps([{'time': t, 'detector_checked': True, 'unrecognized': t == 1, 'boxes': []} for t in (0,1,2)]))")
            if size:
                ocr.write_text("import json; print(json.dumps([{'time':t/10,'detector_checked':True,'boxes':[]} for t in range(50)]))")
            if moving:
                whisper.write_text("#!/usr/bin/env python3\nimport json,sys\np=sys.argv[sys.argv.index('-of')+1]\nopen(p+'.json','w').write(json.dumps({'transcription':[{'text':'你好世界。','offsets':{'from':500,'to':1500}},{'text':'再见朋友。','offsets':{'from':3000,'to':4000}}]}))\n")
                ocr.write_text("import json; print(json.dumps([{'time':t,'boxes':([{'text':'你好世界','box':[60,190,260,202]},{'text':'你好世界','box':[60,205,260,217]}] if t in (1,2) else [{'text':'再见朋友','box':[60,150,260,162]},{'text':'再见朋友','box':[60,165,260,177]}] if t in (3,4) else [])} for t in range(5)]))")
            if placement:
                ocr.write_text("import json; print(" + repr(json.dumps(placement['frames'])) + ")")
            if streamed or (placement and placement.get('sampled')):
                original = ocr.read_text()
                ocr.write_text("import contextlib,io,json,sys,pathlib\nout=io.StringIO()\nwith contextlib.redirect_stdout(out):\n" + ''.join(' ' + line + '\n' for line in original.splitlines()) + "frames=json.loads(out.getvalue())\np=pathlib.Path(sys.argv[3])/'ocr-frames.jsonl'\np.write_text(''.join(json.dumps(frame,ensure_ascii=False)+'\\n' for frame in frames))\nprint(json.dumps({'jsonl':str(p),'count':len(frames)}))\n")
            if placement and placement.get('sampled'):
                ocr.write_text(ocr.read_text().replace("{'jsonl':str(p),'count':len(frames)}", "{'version':1,'scope':'sampled','requested_count':len(json.load(open(sys.argv[4]))['samples']),'jsonl':str(p),'count':len(frames)}"))
            if schedule:
                ocr.write_text("import json,sys\nm=json.load(open(sys.argv[4]))\nassert m['samples']==" + repr(schedule['samples']) + "\nassert m['extra_samples']==" + repr(schedule['extra']) + "\nprint('OCR schedule accepted',file=sys.stderr,flush=True)\nsys.exit(23)\n")
            if excessive_samples:
                ocr.write_text("import json,sys,pathlib\np=pathlib.Path(sys.argv[3])/'ocr-frames.jsonl'\nframes=[{'time':t/10,'detector_checked':True,'boxes':[]} for t in range(50)]\np.write_text(''.join(json.dumps(f)+'\\n' for f in frames))\nprint(json.dumps({'version':1,'scope':'sampled','requested_count':2,'jsonl':str(p),'count':50}))\n")
            if ocr_case:
                if ocr_case == 'partial':
                    ocr.write_text("import json,sys,pathlib\np=pathlib.Path(sys.argv[3])/'ocr-frames.jsonl'\np.write_text(json.dumps({'time':1,'boxes':[]})+'\\n'+'bad json\\n')\nprint(json.dumps({'version':1,'scope':'sampled','requested_count':2,'jsonl':str(p),'count':2}))\n")
                elif ocr_case == 'failed':
                    ocr.write_text("import sys; print('worker failed',file=sys.stderr); sys.exit(2)")
                else:
                    ocr.write_text("print('invalid json')")
            if sampled:
                ocr.write_text("import json,sys\nmanifest=json.load(open(sys.argv[4]))\nassert manifest['version']==1 and manifest['scope']=='sampled'\nassert manifest['extra_budget']==3\nassert manifest['samples']==[{'time':1.0,'purposes':['position']},{'time':2.5,'purposes':['position']}]\nprint('OCR manifest accepted: 2 samples',file=sys.stderr)\n" + ocr.read_text())
            if cancel or ocr_timeout:
                marker = root / 'orphan'
                ocr.write_text("import subprocess,sys,time\nsubprocess.Popen([sys.executable,'-c'," + repr("import time; time.sleep(2); open(" + repr(str(marker)) + ",'w').write('leaked')") + "])\nprint('OCR LIVE 中文', file=sys.stderr, flush=True)\ntime.sleep(30)\n")
            if progress:
                # The OCR worker waits for the CLI consumer to see stderr while
                # stdout already exceeds a pipe buffer. Buffered forwarding fails.
                ocr.write_text("import sys,time,pathlib\nprint(' ' * 100000, end='', flush=True)\nprint('OCR LIVE 中文', file=sys.stderr, flush=True)\np=pathlib.Path(" + repr(str(root / 'observed')) + ")\nend=time.monotonic()+3\nwhile not p.exists() and time.monotonic()<end: time.sleep(.02)\nif not p.exists(): sys.exit(1)\n" + ocr.read_text())
            class Handler(FakeOllamaHandler):
                def do_POST(self):
                    payload = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                    if schedule:
                        self.send_response(200); self.end_headers()
                        self.wfile.write(json.dumps({'message': {'content': json.dumps([{'id': item['id'], 'translation': 'Xin chao'} for item in json.loads(payload['messages'][1]['content'])['segments']])}}).encode())
                        return
                    if placement:
                        self.send_response(200); self.end_headers()
                        self.wfile.write(json.dumps({'message': {'content': json.dumps([{'id': i + 1, 'translation': text} for i, text in enumerate(placement['translations'])])}}).encode())
                        return
                    self.send_response(200); self.end_headers(); self.wfile.write(json.dumps({"message":{"content":json.dumps([{"id":1,"translation":"Xin 你好" if han_translation else "Xin chao"}] + ([{"id":2,"translation":"Tam biet"}] if moving else [{"id":2,"translation":"Tam biet"}] if quiet_unclear else []))}}).encode())
                def log_message(self, *args): pass
            server = HTTPServer(('127.0.0.1', 0), Handler)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            env = dict(os.environ, TTVIDEO_WHISPER_MODEL=str(model), TTVIDEO_OLLAMA_PORT=str(server.server_port), PYTHONPATH=str(root), PATH=str(fake_bin) + os.pathsep + os.environ['PATH'], TTVIDEO_OCR_COMMAND=str(ocr))
            if sampled_worker:
                # Substitute the external OCR runtime, exercising the real worker
                # through the public translation command with real FFmpeg pixels.
                (root / 'paddleocr.py').write_text("""from types import SimpleNamespace
class Predictor:
 def __init__(self): self.batch_sampler=SimpleNamespace(batch_size=1)
 def __call__(self, images, **kwargs): yield from ()
class PaddleOCR:
 def __init__(self, **kwargs):
  self.paddlex_pipeline=SimpleNamespace(_pipeline=SimpleNamespace(text_det_model=Predictor(),text_rec_model=Predictor()))
 def predict(self, pixels):
  p=self.paddlex_pipeline._pipeline
  list(p.text_det_model(pixels)); list(p.text_rec_model([],return_word_box=False))
  return [{'rec_texts':[],'rec_boxes':[],'rec_scores':[],'dt_polys':[]}]
""")
                for name in ('PP-OCRv5_server_det', 'PP-OCRv5_server_rec'):
                    directory = root / 'models' / name
                    directory.mkdir(parents=True)
                    for filename in ('inference.json', 'inference.pdiparams'):
                        (directory / filename).touch()
                env.update(TTVIDEO_OCR_COMMAND=str(ROOT / 'subtitle_ocr.py'),
                           TTVIDEO_OCR_MODELS=str(root / 'models'), TTVIDEO_OCR_TENSOR_CACHE='0')
            if ocr_case == 'missing-models':
                env.pop('TTVIDEO_OCR_COMMAND')
                env.update(TTVIDEO_OCR_PYTHON=sys.executable, TTVIDEO_OCR_MODELS=str(root / 'missing'))
            if ocr_case == 'missing-runtime':
                env.pop('TTVIDEO_OCR_COMMAND')
                env['TTVIDEO_OCR_PYTHON'] = str(root / 'missing-python')
            if ocr_timeout:
                env['TTVIDEO_OCR_TIMEOUT'] = '.2'
            try:
                command = [sys.executable, str(ROOT / 'translate_video.py'), str(video), '--output', str(output)]
                if progress or cancel or ocr_timeout:
                    with subprocess.Popen(command, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as proc:
                        def observe():
                            lines = []
                            for line in proc.stderr:
                                lines.append(line)
                                if 'OCR LIVE 中文' in line:
                                    (root / 'observed').touch()
                                    if cancel:
                                        proc.send_signal(signal.SIGINT)
                            return ''.join(lines)
                        captured = []
                        reader = threading.Thread(target=lambda: captured.append(observe()))
                        reader.start()
                        stdout = proc.stdout.read()
                        proc.wait(timeout=15)
                        reader.join(timeout=5)
                        result = subprocess.CompletedProcess(command, proc.returncode, stdout, captured[0])
                    self.assertTrue((root / 'observed').exists(), result.stderr)
                else:
                    result = subprocess.run(command, env=env, capture_output=True, text=True)
            finally:
                server.shutdown(); server.server_close()
            if sampled_worker == 'same-frame':
                self.assertIn('OCR samples 1/1 video=0.000/', result.stderr)
                self.assertIn('"requested_samples": 2', result.stderr)
                self.assertIn('"completed_samples": 1', result.stderr)
                self.assertIn('"detector_calls": 1', result.stderr)
                return
            if sampled_worker == 'short':
                self.assertIn('OCR samples 1/1 video=0.100/', result.stderr)
                self.assertIn('"requested_samples": 1', result.stderr)
                self.assertIn('"completed_samples": 1', result.stderr)
                self.assertIn('"detector_calls": 1', result.stderr)
                return
            if schedule:
                self.assertIn('OCR schedule accepted', result.stderr)
                self.assertIn('OCR fallback:', result.stderr)
                if schedule['duration'] > 1:
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertTrue(output.is_file())
                return
            if excessive_samples:
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn('Ngân sách/kết quả OCR lấy mẫu không hợp lệ', result.stderr)
                self.assertTrue(output.exists())
                return
            if cancel or ocr_timeout:
                self.assertEqual(result.returncode, 0, result.stderr) if ocr_timeout else self.assertNotEqual(result.returncode, 0)
                time.sleep(2.1)
                self.assertFalse(marker.exists(), 'OCR grandchild survived CLI interrupt')
                self.assertEqual(output.exists(), bool(ocr_timeout))
                if ocr_timeout:
                    self.assertIn('Hết thời gian', result.stderr)
                return
            if han_translation:
                timing = [json.loads(line.removeprefix('PIPELINE_TIMING ')) for line in result.stderr.splitlines() if line.startswith('PIPELINE_TIMING ')][-1]
                self.assertEqual(timing['status'], 'failed')
                self.assertEqual(timing['failed_phase'], 'translation')
                self.assertIn('asr', timing['phases_seconds'])
                self.assertIn('ocr', timing['phases_seconds'])
                self.assertNotIn('tts_alignment', timing['phases_seconds'])
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(output.exists())
                self.assertIn('lời thoại' if unresolved or disagreement or strong_disagreement or quiet_unclear else 'bản dịch' if han_translation else 'phụ đề gốc', result.stderr.lower())
                return
            self.assertEqual(result.returncode, 0, result.stderr)
            timing = [json.loads(line.removeprefix('PIPELINE_TIMING ')) for line in result.stderr.splitlines() if line.startswith('PIPELINE_TIMING ')][-1]
            self.assertEqual(timing['status'], 'success')
            self.assertEqual(set(timing['phases_seconds']), {'preflight', 'asr', 'ocr', 'translation', 'tts_alignment', 'encode_validation'})
            self.assertTrue(all(value >= 0 for value in timing['phases_seconds'].values()))
            self.assertGreaterEqual(timing['total_seconds'], sum(timing['phases_seconds'].values()) - .01)
            if ocr_case:
                self.assertIn('OCR fallback:', result.stderr)
                self.assertIn('你好世界 | Việt', result.stdout)
                self.assertTrue(output.is_file())
                return
            if quiet_unclear:
                self.assertIn('字 | Việt', result.stdout)
                return
            if placement:
                for source in placement.get('sources', []):
                    self.assertIn(source + ' | Việt', result.stdout)
                from PIL import Image
                for n, (timestamp, minimum, maximum) in enumerate(placement['positions']):
                    frame = root / f'placement-{n}.png'
                    subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(timestamp), '-i', str(output), '-frames:v', '1', str(frame)], check=True)
                    image = Image.open(frame).convert('RGB')
                    yellow = [y for y in range(image.height) for x in range(image.width)
                              if (lambda pixel: pixel[0] > 170 and pixel[1] > 140 and pixel[2] < 100)(image.getpixel((x, y)))]
                    self.assertTrue(yellow, f'No caption at {timestamp}')
                    self.assertGreaterEqual(max(yellow), minimum)
                    self.assertLessEqual(max(yellow), maximum)
                return
            if sampled_worker:
                self.assertIn('OCR samples 2/2 video=2.600/', result.stderr)
                self.assertIn('OCR samples 1/2 video=1.100/', result.stderr)
                self.assertIn('"detector_calls": 2', result.stderr)
                self.assertIn('"completed_samples": 2', result.stderr)
                return
            if sampled:
                self.assertIn("OCR manifest accepted: 2 samples", result.stderr)
            if leading_silence:
                import re
                match = re.search(r'Việt ([0-9.]+)–', result.stdout)
                self.assertIsNotNone(match)
                self.assertGreaterEqual(float(match.group(1)), 1.8)
                return
            if low_multi:
                self.assertIn('今天给大家推荐一个网站 | Việt', result.stdout)
            if clear_difference:
                self.assertIn('你好世畀 | Việt', result.stdout)
            if unresolved or disagreement:
                self.assertIn('你好世畀 | Việt', result.stdout)
            if strong_disagreement:
                self.assertIn('有一帮人在那藏着椰子 | Việt', result.stdout)
            if unclear:
                self.assertIn('你好世界 | Việt', result.stdout)
                self.assertNotIn('你好世畀 | Việt', result.stdout)
            if complex_clear:
                return
            if size:
                from PIL import Image
                frame = root / 'size.png'
                subprocess.run(['ffmpeg', '-v', 'error', '-ss', '1.0', '-i', str(output), '-frames:v', '1', str(frame)], check=True)
                image = Image.open(frame).convert('RGB')
                self.assertEqual(image.size, size)
                yellow = [(x, y) for y in range(size[1]) for x in range(size[0])
                          if (lambda p: p[0] > 170 and p[1] > 140 and p[2] < 100)(image.getpixel((x, y)))]
                self.assertTrue(yellow)
                self.assertGreaterEqual(min(x for x, _ in yellow), size[0] * .06)
                self.assertLess(max(x for x, _ in yellow), size[0] * .94)
                self.assertGreaterEqual(min(y for _, y in yellow), size[1] * .02)
                self.assertLess(max(y for _, y in yellow), size[1] * .91)
                return
            if moving:
                from PIL import Image
                positions = []
                for n, timestamp in enumerate((1.0, 3.5)):
                    frame = root / f'moving-{n}.png'
                    subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(timestamp), '-i', str(output), '-frames:v', '1', str(frame)], check=True)
                    image = Image.open(frame).convert('RGB')
                    yellow = [(x, y) for y in range(240) for x in range(320)
                              if (lambda p: p[0] > 170 and p[1] > 140 and p[2] < 100)(image.getpixel((x, y)))]
                    self.assertTrue(yellow)
                    positions.append(max(y for _, y in yellow))
                self.assertGreater(positions[0], 200)
                self.assertLess(positions[1], 150)
                self.assertLess(positions[1], positions[0] - 20)
                return
            frame = root / 'frame.png'
            subprocess.run(['ffmpeg', '-v', 'error', '-ss', '1.2', '-i', str(output), '-frames:v', '1', str(frame)], check=True)
            from PIL import Image
            image = Image.open(frame).convert('RGB')
            yellow = [(x,y) for y in range(240) for x in range(320) if (lambda p: p[0]>170 and p[1]>140 and p[2]<100)(image.getpixel((x,y)))]
            self.assertTrue(yellow)
            self.assertGreater(max(y for _, y in yellow), 200)
            self.assertLessEqual(max(y for _, y in yellow), 218)
            self.assertGreater(image.getpixel((160,197))[0], 200)
            self.assertGreater(image.getpixel((50,67))[2], 150)

    def test_optional_ocr_failures_keep_asr_without_retry(self):
        for failure in ('malformed', 'partial', 'failed', 'missing-models', 'missing-runtime'):
            with self.subTest(failure=failure):
                self.run_clip(ocr_case=failure)

    def test_sparse_correction_uses_two_actual_observations_without_absence_evidence(self):
        self.run_clip(placement={
            'fragments': [{'text': '你好世畀', 'offsets': {'from': 500, 'to': 2500},
                           'tokens': [{'text': '你好世', 'p': .99}, {'text': '畀', 'p': .1}]}],
            'translations': ['Xin chao'],
            'frames': [{'time': t, 'boxes': [{'text': '你好世界', 'box': [60, 190, 260, 205], 'confidence': .99}]} for t in (1, 2.5)],
            'sampled': True, 'sources': ['你好世界'], 'positions': []})

    def test_conflicting_sampled_corrections_retain_asr(self):
        self.run_clip(placement={
            'fragments': [{'text': '你好世畀', 'offsets': {'from': 500, 'to': 2500},
                           'tokens': [{'text': '你好世', 'p': .99}, {'text': '畀', 'p': .1}]}],
            'translations': ['Xin chao'],
            'frames': [{'time': t, 'boxes': [{'text': caption, 'box': [60, 190, 260, 205], 'confidence': .99}]}
                       for t, caption in ((.7, '你好世界'), (1, '你好世界'), (2, '你好世介'))],
            'sources': ['你好世畀'], 'positions': []})

    def test_one_credible_confident_character_conflict_vetoes_sparse_correction(self):
        self.run_clip(placement={
            'duration': 31,
            'fragments': [{'text': '你好世畀', 'offsets': {'from': 0, 'to': 31000},
                           'tokens': [{'text': '你好世', 'p': .99}, {'text': '畀', 'p': .1}]}],
            'translations': ['Xin chao'],
            'frames': [{'time': t, 'boxes': [{'text': caption, 'box': [60, 190, 260, 205], 'confidence': .99}]}
                       for t, caption in ((.5, '你好世界'), (2, '你好世界'), (30, '你们世畀'))],
            'sampled': True, 'sources': ['你好世畀'], 'positions': []})

    def test_one_credible_multiple_character_conflict_vetoes_sparse_correction(self):
        self.run_clip(placement={
            'fragments': [{'text': '今天你好世界朋反', 'offsets': {'from': 0, 'to': 5000},
                           'tokens': [{'text': '今天你好世界朋', 'p': .99}, {'text': '反', 'p': .1}]}],
            'translations': ['Xin chao'],
            'frames': [{'time': t, 'boxes': [{'text': caption, 'box': [60, 190, 260, 205], 'confidence': .99}]}
                       for t, caption in ((.5, '今天你好世界朋友'), (2, '今天你好世界朋友'), (4, '明天你们世界朋反'))],
            'sources': ['今天你好世界朋反'], 'positions': []})

    def test_credible_inserted_or_deleted_caption_character_vetoes_sparse_correction(self):
        for caption in ('你好世畀啊', '你好世'):
            with self.subTest(caption=caption):
                self.run_clip(placement={
                    'fragments': [{'text': '你好世畀', 'offsets': {'from': 0, 'to': 5000},
                                   'tokens': [{'text': '你好世', 'p': .99}, {'text': '畀', 'p': .1}]}],
                    'translations': ['Xin chao'],
                    'frames': [{'time': t, 'boxes': [{'text': value, 'box': [60, 190, 260, 205], 'confidence': .99}]}
                               for t, value in ((.5, '你好世界'), (2, '你好世界'), (4, caption))],
                    'sources': ['你好世畀'], 'positions': []})

    def test_compensating_caption_insertion_and_deletion_veto_sparse_correction(self):
        self.run_clip(placement={
            'fragments': [{'text': '甲乙丙丁戊己庚辛', 'offsets': {'from': 0, 'to': 5000},
                           'tokens': [{'text': '甲乙丙丁戊己庚', 'p': .99}, {'text': '辛', 'p': .1}]}],
            'translations': ['Xin chao'],
            'frames': [{'time': t, 'boxes': [{'text': caption, 'box': [60, 190, 260, 205], 'confidence': .99}]}
                       for t, caption in ((.5, '甲乙丙丁戊己庚新'), (2, '甲乙丙丁戊己庚新'), (4, '啊甲乙丙丁戊己庚'))],
            'sources': ['甲乙丙丁戊己庚辛'], 'positions': []})

    def test_unrelated_or_low_confidence_ocr_does_not_veto_sparse_correction(self):
        for caption, score, box in (
                ('完全不同', .99, [60, 190, 260, 205]),
                ('你们世畀', .89, [60, 190, 260, 205]),
                ('你们世畀', .99, [60, 60, 260, 75])):
            with self.subTest(caption=caption, score=score, box=box):
                self.run_clip(placement={
                    'fragments': [{'text': '你好世畀', 'offsets': {'from': 0, 'to': 5000},
                                   'tokens': [{'text': '你好世', 'p': .99}, {'text': '畀', 'p': .1}]}],
                    'translations': ['Xin chao'],
                    'frames': [{'time': t, 'boxes': [{'text': '你好世界', 'box': [60, 190, 260, 205], 'confidence': .99}]}
                               for t in (.5, 2)] + [{'time': 4, 'boxes': [{'text': caption, 'box': box, 'confidence': score}]}],
                    'sources': ['你好世界'], 'positions': []})

    def test_sparse_missing_or_unusable_confidence_and_single_observation_keep_asr(self):
        for tokens, score, times in (
                ([{'text': '你好世', 'p': .99}, {'text': '畀', 'p': .1}], .99, (1,)),
                ([{'text': '你好世', 'p': .99}, {'text': '畀', 'p': .1}], None, (1, 2)),
                ([{'text': '你好世', 'p': .99}, {'text': '畀', 'p': float('nan')}], .99, (1, 2)),
                ([{'text': '不匹配', 'p': .1}], .99, (1, 2)),
                ([], .99, (1, 2)),
                (None, .99, (1, 2)),
                ([None], .99, (1, 2)),
                ({'text': '你好世畀', 'p': .1}, .99, (1, 2)),
                ([{'text': '你好世畀', 'p': 'invalid'}], .99, (1, 2)),
                ([{'text': '你好世', 'p': .99}, {'text': '畀', 'p': .1}], float('nan'), (1, 2)),
                ([{'text': '你好世', 'p': .99}, {'text': '畀', 'p': .1}], .99, (1, 1))):
            with self.subTest(tokens=tokens, score=score, times=times):
                self.run_clip(placement={
                    'fragments': [{'text': '你好世畀', 'offsets': {'from': 500, 'to': 2500}, 'tokens': tokens}],
                    'translations': ['Xin chao'],
                    'frames': [{'time': t, 'boxes': [{'text': '你好世界', 'box': [60, 190, 260, 205], 'confidence': score}]} for t in times],
                    'sources': ['你好世畀'], 'positions': []})

    def test_single_sparse_sample_can_place_matching_chinese_subtitle(self):
        self.run_clip(placement={
            'fragments': [{'text': '你好世界。', 'offsets': {'from': 500, 'to': 2500}}],
            'translations': ['Xin chao'],
            'frames': [{'time': .5, 'boxes': [{'text': '你好世界', 'box': [60, 190, 260, 205], 'confidence': .99}]}],
            'positions': [(1.0, 160, 189)]})

    def test_position_is_fixed_for_all_chunks_and_updates_only_for_next_sentence(self):
        self.run_clip(placement={
            'duration': 7,
            'fragments': [{'text': '你好世界。', 'offsets': {'from': 500, 'to': 3500}},
                          {'text': '再见朋友。', 'offsets': {'from': 4000, 'to': 6000}}],
            'translations': ['Xin chao cac ban rat vui duoc gap lai moi nguoi trong video hom nay', 'Tam biet'],
            'frames': [
                {'time': .5, 'boxes': [{'text': '你好世界', 'box': [60, 190, 260, 205]}]},
                {'time': 1.0, 'boxes': [{'text': '你好世界', 'box': [60, 150, 260, 165]}]},
                {'time': 2.0, 'boxes': [{'text': '你好世界', 'box': [60, 180, 260, 195]}]},
                {'time': 3.0, 'unrecognized': True, 'boxes': [{'text': '广告', 'box': [60, 140, 260, 155]}]},
                {'time': 4.1, 'boxes': [{'text': '再见朋友', 'box': [60, 130, 260, 145]}]}],
            'positions': [(1.0, 160, 189), (2.4, 160, 189), (5.0, 150, 179)]})

    def test_high_region_without_room_for_two_lines_uses_bottom_for_whole_sentence(self):
        self.run_clip(size=(320, 96), placement={
            'fragments': [{'text': '你好世界。', 'offsets': {'from': 500, 'to': 2500}}],
            'translations': ['Xin chao cac ban rat vui duoc gap lai moi nguoi'],
            'frames': [{'time': .5, 'boxes': [{'text': '你好世界', 'box': [60, 49, 260, 61]}]}],
            'positions': [(1.0, 70, 87)]})

    def test_trusted_caption_survives_unrecognized_and_low_confidence_scene_rows(self):
        self.run_clip(placement={
            'fragments': [{'text': '你好世界。', 'offsets': {'from': 500, 'to': 2500}}],
            'translations': ['Xin chao'],
            'frames': [{'time': .5, 'unrecognized': True, 'boxes': [
                {'text': '你好世界', 'box': [60, 130, 260, 145], 'confidence': .1},
                {'text': '你好世界', 'box': [60, 190, 260, 205], 'confidence': .99}]}],
            'positions': [(1.0, 160, 189)]})

    def test_portrait_landscape_and_square_preserve_dimensions_and_safe_margins(self):
        for size in ((240, 320), (320, 240), (240, 240)):
            with self.subTest(size=size):
                self.run_clip(size=size)

    def test_uncertain_speech_with_quiet_nonzero_audio_is_not_discarded(self):
        self.run_clip(quiet_unclear=True)

    def test_narration_does_not_start_during_long_exact_silence(self):
        self.run_clip(leading_silence=True)

    def test_zero_duration_asr_in_digital_silence_is_not_narrated(self):
        self.run_clip(zero_hallucination=True)

    def test_asr_text_in_exact_digital_silence_is_not_narrated(self):
        self.run_clip(silent_hallucination=True)

    def test_cli_worker_deduplicates_distinct_requests_for_the_same_frame(self):
        self.run_clip(sampled_worker='same-frame')

    def test_cli_worker_preserves_actual_variable_frame_timestamps(self):
        self.run_clip(sampled_worker='vfr')

    def test_cli_worker_clamps_end_request_to_one_last_short_clip_frame(self):
        self.run_clip(sampled_worker='short')

    def test_cli_worker_observes_only_selected_actual_frame_timestamps(self):
        self.run_clip(sampled_worker=True)

    def test_cli_prioritizes_uncertain_speech_reuses_positions_and_caps_extra_samples(self):
        self.run_clip(schedule={
            'duration': 61, 'extra': 3,
            'fragments': [
                {'text': '你好世界', 'offsets': {'from': start, 'to': end},
                 'tokens': [{'text': '你好世界', 'p': probability}]}
                for start, end, probability in [(500, 2500, .1), (4000, 5000, .3),
                                               (6000, 7000, .1), (8000, 9000, .2),
                                               (10000, 11000, .05)]],
            'samples': [{'time': 1.0, 'purposes': ['position', 'content']},
                        {'time': 2.5, 'purposes': ['position']},
                        {'time': 6.5, 'purposes': ['content']},
                        {'time': 8.5, 'purposes': ['content']},
                        {'time': 10.5, 'purposes': ['content']},
                        {'time': 30.0, 'purposes': ['position']},
                        {'time': 60.0, 'purposes': ['position']}]})

    def test_cli_deduplicates_initial_requests_in_short_clip(self):
        self.run_clip(schedule={
            'duration': .2, 'extra': 0,
            'fragments': [{'text': '你好世界', 'offsets': {'from': 0, 'to': 100}}],
            'samples': [{'time': .2, 'purposes': ['position']}]})

    def test_cli_rejects_sampled_results_exceeding_requested_budget(self):
        self.run_clip(excessive_samples=True)

    def test_cli_requests_two_initial_samples_after_speech(self):
        self.run_clip(sampled=True)

    def test_ocr_timeout_kills_worker_and_children_after_live_progress(self):
        self.run_clip(ocr_timeout=True)

    def test_interrupting_cli_kills_ocr_and_its_children(self):
        self.run_clip(cancel=True)

    def test_ocr_progress_is_visible_before_worker_finishes(self):
        self.run_clip(progress=True)

    def test_streamed_ocr_retains_subtitle_and_scene_text(self):
        self.run_clip(streamed=True)

    def test_original_subtitle_region_can_change_between_sections(self):
        self.run_clip(moving=True)

    def test_intro_without_prior_caption_uses_bottom_and_preserves_scene_text(self):
        self.run_clip()

    def test_unclear_character_uses_repeated_matching_original_subtitle(self):
        self.run_clip(unclear=True)

    def test_changing_unrelated_scene_text_stays_outside_translation(self):
        self.run_clip(changing_scene=True)

    def test_clear_speech_is_not_replaced_by_different_subtitle(self):
        self.run_clip(clear_difference=True)

    def test_subtitle_can_correct_two_characters_in_one_uncertain_token(self):
        self.run_clip(low_multi=True)

    def test_high_confidence_is_not_proof_when_multiple_characters_disagree(self):
        self.run_clip(strong_disagreement=True)

    def test_moderate_confidence_disagreement_retains_asr(self):
        self.run_clip(disagreement=True)

    def test_unclear_speech_without_independent_correction_retains_asr(self):
        self.run_clip(unresolved=True)

    def test_unmatched_chinese_text_uses_bottom_fallback(self):
        self.run_clip(unmatched=True)

    def test_scene_text_overlap_is_accepted(self):
        self.run_clip(overlap=True)

    def test_unchanging_speech_matched_sample_does_not_fail(self):
        self.run_clip(static=True)

    def test_translation_with_chinese_characters_fails_without_publishing(self):
        self.run_clip(han_translation=True)

    def test_no_ocr_frames_keeps_asr_and_publishes(self):
        self.run_clip(empty=True)

    def test_empty_ocr_boxes_do_not_certify_marked_original_as_safe(self):
        self.run_clip(no_boxes=True)

    def test_text_near_caption_does_not_fail_layout(self):
        self.run_clip(near=True)

    def test_unsupported_high_original_region_uses_bottom_fallback(self):
        self.run_clip(high=True)

    def test_complex_picture_without_text_can_use_near_bottom_subtitles(self):
        self.run_clip(complex_clear=True)

    def test_unrecognized_region_uses_bottom_fallback(self):
        self.run_clip(unknown=True)
