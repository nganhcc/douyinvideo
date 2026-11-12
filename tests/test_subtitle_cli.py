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
    def run_clip(self, unmatched=False, overlap=False, static=False, han_translation=False, empty=False, no_boxes=False, near=False, high=False, complex_clear=False, unknown=False, unclear=False, unresolved=False, clear_difference=False, disagreement=False, moving=False, size=None, changing_scene=False, strong_disagreement=False, low_multi=False, streamed=False, silent_hallucination=False, quiet_unclear=False, zero_hallucination=False, leading_silence=False, progress=False, cancel=False, ocr_timeout=False):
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
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', background, '-f', 'lavfi', '-i', ('sine=frequency=1000:sample_rate=22050,volume=0.01,volume=0:enable=\'gte(t,3)\'' if silent_hallucination or zero_hallucination else 'sine=frequency=1000:sample_rate=22050,volume=0.01,volume=0:enable=\'lt(t,2)\'' if leading_silence else 'sine=frequency=1000:sample_rate=22050,volume=0.01'), '-vf', filter_graph, '-t', '5', '-c:v', 'mpeg4', '-c:a', 'aac', str(video)], check=True)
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
            whisper.chmod(0o755)
            (root / 'vieneu.py').write_text("import numpy as np, wave\nclass Vieneu:\n def __init__(self, **kw): pass\n def get_preset_voice(self, name): return {}\n def infer(self, text, **kw): return np.sin(np.arange(44100)*0.03).astype('float32') * 0.2\n def save(self, audio, path):\n  with wave.open(str(path), 'wb') as f:\n   f.setnchannels(1); f.setsampwidth(2); f.setframerate(22050); f.writeframes((audio*32767).astype('<i2').tobytes())\n")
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
            if streamed:
                original = ocr.read_text()
                ocr.write_text("import contextlib,io,json,sys,pathlib\nout=io.StringIO()\nwith contextlib.redirect_stdout(out):\n" + ''.join(' ' + line + '\n' for line in original.splitlines()) + "frames=json.loads(out.getvalue())\np=pathlib.Path(sys.argv[3])/'ocr-frames.jsonl'\np.write_text(''.join(json.dumps(frame,ensure_ascii=False)+'\\n' for frame in frames))\nprint(json.dumps({'jsonl':str(p),'count':len(frames)}))\n")
            if cancel or ocr_timeout:
                marker = root / 'orphan'
                ocr.write_text("import subprocess,sys,time\nsubprocess.Popen([sys.executable,'-c'," + repr("import time; time.sleep(2); open(" + repr(str(marker)) + ",'w').write('leaked')") + "])\nprint('OCR LIVE 中文', file=sys.stderr, flush=True)\ntime.sleep(30)\n")
            if progress:
                # The OCR worker waits for the CLI consumer to see stderr while
                # stdout already exceeds a pipe buffer. Buffered forwarding fails.
                ocr.write_text("import sys,time,pathlib\nprint(' ' * 100000, end='', flush=True)\nprint('OCR LIVE 中文', file=sys.stderr, flush=True)\np=pathlib.Path(" + repr(str(root / 'observed')) + ")\nend=time.monotonic()+3\nwhile not p.exists() and time.monotonic()<end: time.sleep(.02)\nif not p.exists(): sys.exit(1)\n" + ocr.read_text())
            class Handler(FakeOllamaHandler):
                def do_POST(self):
                    self.rfile.read(int(self.headers['Content-Length']))
                    self.send_response(200); self.end_headers(); self.wfile.write(json.dumps({"message":{"content":json.dumps([{"id":1,"translation":"Xin 你好" if han_translation else "Xin chao"}] + ([{"id":2,"translation":"Tam biet"}] if moving else []))}}).encode())
                def log_message(self, *args): pass
            server = HTTPServer(('127.0.0.1', 0), Handler)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            env = dict(os.environ, TTVIDEO_WHISPER_MODEL=str(model), TTVIDEO_OLLAMA_PORT=str(server.server_port), PYTHONPATH=str(root), PATH=str(fake_bin) + os.pathsep + os.environ['PATH'], TTVIDEO_OCR_COMMAND=str(ocr))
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
            if cancel or ocr_timeout:
                self.assertNotEqual(result.returncode, 0)
                time.sleep(2.1)
                self.assertFalse(marker.exists(), 'OCR grandchild survived CLI interrupt')
                self.assertFalse(output.exists())
                if ocr_timeout:
                    self.assertIn('Hết thời gian', result.stderr)
                return
            if unmatched or overlap or static or han_translation or empty or no_boxes or near or high or unknown or unresolved or disagreement or strong_disagreement or quiet_unclear:
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(output.exists())
                self.assertIn('lời thoại' if unresolved or disagreement or strong_disagreement or quiet_unclear else 'bản dịch' if han_translation else 'phụ đề gốc', result.stderr.lower())
                return
            self.assertEqual(result.returncode, 0, result.stderr)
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
                self.assertLess(positions[0], 190)
                self.assertLess(positions[1], 150)
                self.assertLess(positions[1], positions[0] - 20)
                return
            frame = root / 'frame.png'
            subprocess.run(['ffmpeg', '-v', 'error', '-ss', '1.2', '-i', str(output), '-frames:v', '1', str(frame)], check=True)
            from PIL import Image
            image = Image.open(frame).convert('RGB')
            yellow = [(x,y) for y in range(240) for x in range(320) if (lambda p: p[0]>170 and p[1]>140 and p[2]<100)(image.getpixel((x,y)))]
            self.assertTrue(yellow)
            self.assertLess(max(y for _, y in yellow), 190)
            self.assertGreater(image.getpixel((160,197))[0], 200)
            self.assertGreater(image.getpixel((50,67))[2], 150)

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

    def test_caption_appears_above_original_while_scene_text_is_preserved(self):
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

    def test_moderate_confidence_disagreement_fails_instead_of_guessing(self):
        self.run_clip(disagreement=True)

    def test_unclear_speech_without_independent_correction_fails(self):
        self.run_clip(unresolved=True)

    def test_unmatched_changing_original_text_fails_without_publishing_video(self):
        self.run_clip(unmatched=True)

    def test_scene_text_in_caption_area_fails_without_publishing_video(self):
        self.run_clip(overlap=True)

    def test_unchanging_speech_matched_text_is_ambiguous(self):
        self.run_clip(static=True)

    def test_translation_with_chinese_characters_fails_without_publishing(self):
        self.run_clip(han_translation=True)

    def test_no_ocr_frames_fails_without_publishing(self):
        self.run_clip(empty=True)

    def test_empty_ocr_boxes_do_not_certify_marked_original_as_safe(self):
        self.run_clip(no_boxes=True)

    def test_text_near_caption_needs_safety_margin(self):
        self.run_clip(near=True)

    def test_unsupported_high_original_region_does_not_use_bottom_fallback(self):
        self.run_clip(high=True)

    def test_complex_picture_without_text_can_use_near_bottom_subtitles(self):
        self.run_clip(complex_clear=True)

    def test_unrecognized_text_region_is_not_treated_as_safe(self):
        self.run_clip(unknown=True)
