"""Exercise the preview HTTP boundary with real, tiny video fixtures; no models."""
import io
import json
import os
from pathlib import Path
import select
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
import urllib.error
import urllib.parse
import urllib.request

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import webui
from translate_video import subtitle_image
from web_translation import video_signature, write_json_atomic


class PreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory()
        cls.root = Path(cls.directory.name)
        for name, size in [('wide.mp4', '320x180'), ('tall.mp4', '180x320')]:
            subprocess.run([
                'ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', f'color=red:s={size}:r=10:d=1',
                '-f', 'lavfi', '-i', f'color=blue:s={size}:r=10:d=1',
                '-filter_complex', '[0:v][1:v]concat=n=2:v=1:a=0', '-c:v', 'libx264',
                '-pix_fmt', 'yuv420p', str(cls.root / name)], check=True, capture_output=True)
        cls.inputs = patch.object(webui, 'INPUT_DIR', cls.root)
        cls.inputs.start()
        cls.server = webui.ThreadingHTTPServer(('127.0.0.1', 0), webui.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f'http://127.0.0.1:{cls.server.server_port}'

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()
        cls.inputs.stop()
        cls.directory.cleanup()

    def request(self, route, **query):
        url = self.base + route + '?' + urllib.parse.urlencode(query)
        try:
            with urllib.request.urlopen(url) as response:
                return response.status, response.headers, response.read()
        except urllib.error.HTTPError as error:
            return error.code, error.headers, error.read()

    def test_info_and_actual_scene_selection_on_both_aspect_ratios(self):
        for name, size in [('wide.mp4', (320, 180)), ('tall.mp4', (180, 320))]:
            with self.subTest(video=name):
                status, _, body = self.request('/video-info', name=name)
                self.assertEqual(status, 200)
                info = json.loads(body)
                self.assertEqual((info['width'], info['height']), size)
                self.assertAlmostEqual(info['duration'], 2, places=1)
                for time, color in [(.2, 'red'), (1.5, 'blue'), (2, 'blue')]:
                    status, headers, body = self.request('/preview-frame', name=name, time=time)
                    self.assertEqual(status, 200, body)
                    self.assertEqual(headers['Content-Type'], 'image/jpeg')
                    with Image.open(io.BytesIO(body)) as image:
                        self.assertEqual(image.size, size)
                        red, _, blue = image.getpixel((10, 10))
                        self.assertGreater(red if color == 'red' else blue, 200)
                        self.assertLess(blue if color == 'red' else red, 30)

    def test_subtitle_pixels_match_export_renderer(self):
        font = webui.FONT_CHOICES[webui.DEFAULT_FONT_KEY][1]
        for name, size, style in [(name, size, style)
                for name, size in [('wide.mp4', (320, 180)), ('tall.mp4', (180, 320))]
                for style in ({}, dict(subtitle_color='#FF0088', subtitle_background_color='#123456', subtitle_background=True),
                              dict(subtitle_color='#00FFAA', subtitle_background_color='#123456', subtitle_background=False))]:
            with self.subTest(video=name, style=style):
                query = {key: str(value).lower() if isinstance(value, bool) else value for key, value in style.items()}
                status, headers, body = self.request('/preview-subtitle', name=name,
                    text='Việt Nam rất đẹp', position=.8, scale=1.5, font=webui.DEFAULT_FONT_KEY, **query)
                self.assertEqual(status, 200, body)
                expected_path = self.root / 'expected.png'
                subtitle_image('Việt Nam rất đẹp', *size, expected_path, round(size[1] * .8), 1.5, font, **style)
                with Image.open(io.BytesIO(body)) as actual, Image.open(expected_path) as expected:
                    self.assertEqual(actual.tobytes(), expected.tobytes())
                    bounds = actual.getbbox()
                    self.assertEqual(json.loads(headers['X-Subtitle-Bounds']),
                        [bounds[0] / size[0], bounds[1] / size[1], bounds[2] / size[0], bounds[3] / size[1]])

    def test_invalid_requests_fail_clearly(self):
        cases = [('/preview-frame', {'time': '-1'}), ('/preview-frame', {'time': 'nan'}),
                 ('/preview-frame', {'time': '3'}),
                 ('/preview-subtitle', {'text': ''}),
                 ('/preview-subtitle', {'text': 'Việt Nam', 'subtitle_color': 'red'}),
                 ('/preview-subtitle', {'text': 'Việt Nam', 'subtitle_background_color': '#xyzxyz'}),
                 ('/preview-subtitle', {'text': 'Việt Nam', 'subtitle_background': 'maybe'}),
                 ('/preview-subtitle', {'text': 'Việt Nam', 'position': 'nan'}),
                 ('/preview-subtitle', {'text': 'Việt Nam', 'font': '../../font'}),
                 ('/preview-subtitle', {'text': 'Việt Nam', 'scale': 'inf'}),
                 ('/preview-subtitle', {'text': 'Việt Nam', 'position': '.1', 'scale': '2'}),
                 ('/preview-subtitle', {'text': 'Tiếng Việt ' * 40})]
        for route, query in cases:
            with self.subTest(route=route, query=query):
                status, _, body = self.request(route, name='wide.mp4', **query)
                self.assertEqual(status, 400, body)
                self.assertTrue(json.loads(body)['error'])

    def test_all_preview_routes_reject_files_outside_inputs(self):
        outside = self.root.parent / (self.root.name + '-outside.mp4')
        outside.write_bytes((self.root / 'wide.mp4').read_bytes())
        link = self.root / 'escape.mp4'
        link.symlink_to(outside)
        try:
            for name in [str(outside), '../' + outside.name, 'escape.mp4', 'missing.mp4']:
                for route in ['/video-info', '/preview-frame', '/preview-subtitle']:
                    with self.subTest(name=name, route=route):
                        self.assertEqual(self.request(route, name=name)[0], 400)
        finally:
            outside.unlink()

    def test_frame_failure_is_reported(self):
        webui.probe_video_info((self.root / 'wide.mp4').resolve())
        with patch.object(webui, 'run_web_command', return_value=subprocess.CompletedProcess([], 1, b'', b'failed')):
            status, _, body = self.request('/preview-frame', name='wide.mp4')
        self.assertEqual(status, 500)
        self.assertIn('Không lấy được', json.loads(body)['error'])

    def test_shutdown_releases_port_and_stops_active_video_processes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            marker = root / 'stage-port'
            probe = root / 'ffprobe'
            probe.write_text(
                '#!/usr/bin/env python3\n'
                'import socket, subprocess, sys, time\n'
                'from pathlib import Path\n'
                'with socket.create_server(("127.0.0.1", 0)) as server:\n'
                '    subprocess.Popen([sys.executable, "-c", "import time; time.sleep(10)"],\n'
                '                     pass_fds=(server.fileno(),))\n'
                f'    marker = Path({str(marker)!r})\n'
                '    marker.with_suffix(".tmp").write_text(str(server.getsockname()[1]))\n'
                '    marker.with_suffix(".tmp").replace(marker)\n'
                '    time.sleep(10)\n')
            probe.chmod(0o755)
            env = dict(os.environ, TTVIDEO_WEBUI_PORT='0', PATH=str(root) + os.pathsep + os.environ['PATH'])
            command = [
                sys.executable, '-u', '-c',
                'from pathlib import Path; import sys, webui; '
                'webui.INPUT_DIR, webui.OUTPUT_DIR = map(Path, sys.argv[1:]); webui.main()',
                str(self.root), str(root),
            ]
            with subprocess.Popen(command, cwd=webui.ROOT, env=env, text=True, stdout=subprocess.PIPE) as server:
                try:
                    self.assertTrue(select.select([server.stdout], [], [], 5)[0], 'Web UI did not start')
                    base = server.stdout.readline().split()[2]
                    data = urllib.parse.urlencode(dict(video='wide.mp4', translation_mode='local')).encode()
                    with urllib.request.urlopen(base + '/run', data=data, timeout=3) as response:
                        self.assertEqual(response.status, 200)
                    deadline = time.monotonic() + 4
                    while not marker.is_file() and time.monotonic() < deadline:
                        time.sleep(.025)
                    self.assertTrue(marker.is_file(), 'Video probe did not start')
                    stage_port = int(marker.read_text())
                    with socket.create_connection(('127.0.0.1', stage_port), timeout=1):
                        pass

                    with urllib.request.urlopen(base + '/shutdown', data=b'', timeout=3) as response:
                        self.assertEqual(response.status, 200)
                        self.assertTrue(json.load(response)['ok'])
                    web_port = urllib.parse.urlsplit(base).port
                    for port in (web_port, stage_port):
                        with self.assertRaises(ConnectionRefusedError):
                            socket.create_connection(('127.0.0.1', port), timeout=1)
                    self.assertEqual(server.wait(timeout=5), 0)
                    with webui.ThreadingHTTPServer(('127.0.0.1', web_port), webui.Handler):
                        pass
                finally:
                    if server.poll() is None:
                        server.kill()

    def test_batch_endpoints_are_removed_from_web_ui(self):
        self.assertEqual(self.request('/batch-status')[0], 404)
        with self.assertRaises(urllib.error.HTTPError) as exc:
            urllib.request.urlopen(self.base + '/run-batch', data=b'{}')
        self.assertEqual(exc.exception.code, 404)

    def test_page_serves_the_shared_preview_editor_as_a_module(self):
        status, _, page = self.request('/')
        self.assertEqual(status, 200)
        self.assertIn(b'<script type="module" src="/batch.js"></script>', page)
        status, headers, batch = self.request('/batch.js')
        self.assertEqual(status, 200)
        self.assertEqual(headers.get_content_type(), 'application/javascript')
        self.assertIn(b"from '/preview-editor.js'", batch)
        status, headers, editor = self.request('/preview-editor.js')
        self.assertEqual(status, 200)
        self.assertEqual(headers.get_content_type(), 'application/javascript')
        self.assertIn(b'export function createPreviewEditor', editor)

    def test_web_batch_checks_answers_separately_and_exports_only_ready_videos(self):
        def post(action, body):
            req = urllib.request.Request(f'{self.base}/batch-web/{action}',
                                         data=json.dumps(body).encode(),
                                         headers={'Content-Type': 'application/json'})
            try:
                with urllib.request.urlopen(req) as response:
                    return response.status, json.load(response)
            except urllib.error.HTTPError as error:
                return error.code, json.load(error)

        def status(video, expected):
            deadline = time.monotonic() + 3
            while time.monotonic() < deadline:
                code, _, body = self.request('/batch-web')
                self.assertEqual(code, 200)
                task = json.loads(body).get(video)
                if task and task['state'] == expected:
                    return task
                time.sleep(.025)
            self.fail(f'{video}: expected {expected}, found {task}')

        def prepare(job_id, video, output, params, *, web_phase):
            if video.name == 'tall.mp4' and not allow_tall.is_set():
                webui.jobs[job_id]['log'].append('Lỗi nhận dạng thử nghiệm')
                return
            write_json_atomic(cache / job_id / 'checkpoint.json', {
                'segments': [{'text': '你好'}, {'text': '再见'}],
                'prompt': job_id,
                'video_signature': video_signature(video),
            })

        def export(command, **kwargs):
            directories = [Path(path) for path in command[4:]]
            exported.append([path.name for path in directories])
            for path in directories:
                if path.name == tall and exported.count([tall]) == 1:
                    webui.WebTranslationTask(path).request_shorter_translation(1, 1, '你好', 'Xin chào')
                elif path.name == tall and exported.count([tall]) == 2:
                    webui.WebTranslationTask(path).request_shorter_translation(2, 1, '再见', 'Tạm biệt')
                else:
                    write_json_atomic(path / 'completed.json', True)
            return subprocess.CompletedProcess(command, 0, '', '')

        def answer(video, job_id, request_id, **lines):
            payload = json.dumps({'request_id': request_id, 'translations': [
                {'id': int(key.removeprefix('id')), 'translation': value} for key, value in lines.items()
            ]})
            return post('answer', {'video': video, 'id': job_id, 'answer': payload})

        allow_tall = threading.Event()
        exported = []
        with tempfile.TemporaryDirectory() as tmp:
            cache = Path(tmp)
            with (
                patch.object(webui, 'WEB_TRANSLATION_DIR', cache),
                patch.object(webui, 'OUTPUT_DIR', cache),
                patch.object(webui, 'run_job', side_effect=prepare),
                patch.object(webui, 'run_web_command', side_effect=export),
            ):
                code, created = post('prepare', {'videos': [
                    {'video': 'wide.mp4', 'output': 'wide-vi', 'voice_speed': 1.3, 'subtitle_length': 'auto'},
                    {'video': 'tall.mp4', 'output': 'tall-vi', 'voice_speed': 1.6},
                    {'video': 'missing.mp4'},
                ]})
                self.assertEqual(code, 200)
                self.assertIn('error', created['missing.mp4'])
                wide = status('wide.mp4', 'waiting')['id']
                self.assertEqual(status('tall.mp4', 'prepare_failed')['message'], 'Lỗi nhận dạng thử nghiệm')
                allow_tall.set()
                code, retry = post('prepare', {'videos': [{'video': 'tall.mp4'}]})
                self.assertEqual(code, 200)
                tall = retry['tall.mp4']['id']
                self.assertNotEqual(tall, created['tall.mp4']['id'])
                status('tall.mp4', 'waiting')
                self.assertEqual(answer('wide.mp4', wide, tall, id1='Xin chào')[0], 400)
                code, partial = answer('wide.mp4', wide, wide, id1='Xin chào')
                self.assertEqual((code, partial['state']), (200, 'supplement'))
                missing_prompt = json.loads((cache / wide / 'supplement.json').read_text())['request_id']
                self.assertEqual(answer('wide.mp4', wide, missing_prompt, id2='Tạm biệt')[1]['state'], 'ready')
                self.assertEqual(status('wide.mp4', 'ready')['params']['voice_speed'], 1.3)
                self.assertEqual(post('export', {})[1]['count'], 1)
                status('wide.mp4', 'completed')
                status('tall.mp4', 'waiting')
                self.assertEqual(answer('tall.mp4', tall, tall, id1='Xin chào', id2='Tạm biệt')[1]['state'], 'ready')
                self.assertEqual(post('export', {})[1]['count'], 1)
                first_repair = status('tall.mp4', 'repair')['repair']['request_id']
                self.assertEqual(answer('tall.mp4', tall, first_repair, id1='Xin chào')[0], 400)
                self.assertEqual(answer('tall.mp4', tall, first_repair, id1='Chào bạn')[1]['state'], 'ready')
                self.assertEqual(json.loads((cache / tall / 'translations.json').read_text()), ['Chào bạn', 'Tạm biệt'])
                self.assertEqual(post('export', {})[1]['count'], 1)
                task = status('tall.mp4', 'repair')
                request_id = task['repair']['request_id']
                self.assertEqual(task['repair'], {'request_id': request_id, 'source': '再见',
                                                 'translation': 'Tạm biệt', 'target_words': 1})
                self.assertTrue(task['prompt'])
                repair = {'video': 'tall.mp4', 'id': tall, 'request_id': request_id, 'translation': ' Hẹn gặp lại '}
                self.assertEqual(post('repair', {**repair, 'request_id': first_repair})[0], 400)
                for invalid in (' ', '再见', 'Tạm biệt'):
                    self.assertEqual(post('repair', {**repair, 'translation': invalid})[0], 400)
                self.assertEqual(post('repair', repair)[1]['state'], 'queued')
                status('tall.mp4', 'completed')
                self.assertEqual(json.loads((cache / tall / 'translations.json').read_text()),
                                 ['Chào bạn', 'Hẹn gặp lại'])
                self.assertEqual(post('repair', repair)[0], 400)
                for queue in webui.batch_queues.values():
                    queue.join()
                self.assertEqual(exported, [[wide], [tall], [tall], [tall]])

    def test_web_translation_defaults_are_saved_and_restored(self):
        submitted = {}
        ready = threading.Event()

        def capture(job_id, video_path, output_path, settings, *, web_phase):
            submitted[web_phase] = settings.as_saved()
            ready.set()

        with tempfile.TemporaryDirectory() as directory, \
                patch.object(webui, 'WEB_TRANSLATION_DIR', Path(directory)), \
                patch.object(webui, 'OUTPUT_DIR', Path(directory)), \
                patch.object(webui, 'run_job', side_effect=capture):
            data = urllib.parse.urlencode(dict(video='wide.mp4', output='default-preview-test.mp4')).encode()
            with urllib.request.urlopen(self.base + '/run', data=data) as response:
                job_id = json.load(response)['job_id']
            self.addCleanup(webui.jobs.pop, job_id, None)
            self.assertTrue(ready.wait(timeout=2))
            params = submitted['prepare']
            self.assertEqual(params['voice_name'], 'Xuân Vĩnh')
            self.assertEqual(params['voice_speed'], 1.2)
            self.assertEqual(params['voice_volume'], 1.0)
            self.assertEqual(params['original_volume'], .07)
            self.assertEqual(params['subtitle_length'], '4')
            self.assertIs(params['lock_voice_speed'], False)
            self.assertEqual(params['subtitle_color'], '#FFFF00')
            self.assertEqual(params['subtitle_background_color'], '#000000')
            self.assertIs(params['subtitle_background'], True)

            ready.clear()
            webui.jobs.pop(job_id)
            checkpoint = Path(directory, job_id, 'checkpoint.json')
            checkpoint.write_text(json.dumps({'segments': [{}, {}], 'prompt': 'Prompt mẫu'}))
            answer = json.dumps({'request_id': job_id, 'translations': [{'id': 1, 'translation': 'Xin chào'}]})
            request = urllib.request.Request(self.base + '/web-translation',
                data=json.dumps({'job_id': job_id, 'answer': answer}).encode(),
                headers={'Content-Type': 'application/json'})
            output = Path(directory, 'default-preview-test.mp4')
            output.write_bytes(b'existing video')
            with self.assertRaises(urllib.error.HTTPError) as conflict:
                urllib.request.urlopen(request)
            self.assertEqual(conflict.exception.code, 409)
            self.assertEqual(output.read_bytes(), b'existing video')
            output.unlink()
            with self.assertRaises(urllib.error.HTTPError) as incomplete:
                urllib.request.urlopen(request)
            self.assertEqual(incomplete.exception.code, 400)
            self.assertIn('thiếu ID 2', json.load(incomplete.exception)['error'])
            self.assertFalse(ready.is_set())
            checkpoint.write_text(json.dumps({'segments': [{}], 'prompt': 'Prompt mẫu'}))
            with urllib.request.urlopen(request) as response:
                self.assertEqual(response.status, 200)
            self.assertTrue(ready.wait(timeout=2))
            self.assertEqual(submitted['finish'], params)

    def test_submit_keeps_selected_parameters_and_never_uses_sample_text(self):
        submitted = {}
        finished = threading.Event()
        def capture(job_id, video_path, output_path, settings):
            submitted.update(settings.as_saved())
            finished.set()
        data = urllib.parse.urlencode(dict(video='wide.mp4', output='preview-test-output.mp4',
            subtitle_position='.72', font_scale='1.5', font_style='arial_bold',
            translation_mode='local', subtitle_length='auto',
            subtitle_color='#ABCDEF', subtitle_background_color='#112233', subtitle_background='false',
            voice_speed='1.7', voice_speed_policy='locked', voice_volume='.6', original_volume='.2', voice_name='Mai Anh',
            preview_text='Không đưa câu này vào video')).encode()
        with patch.object(webui, 'run_job', side_effect=capture) as run:
            with urllib.request.urlopen(self.base + '/run', data=data) as response:
                self.assertEqual(response.status, 200)
            self.assertTrue(finished.wait(timeout=2))
            self.assertTrue(run.called)
        self.assertEqual(submitted['subtitle_position'], .72)
        self.assertEqual(submitted['subtitle_length'], 'auto')
        self.assertEqual(submitted['font_scale'], 1.5)
        self.assertEqual(submitted['font_path'], str(webui.FONT_CHOICES['arial_bold'][1]))
        self.assertEqual(submitted['subtitle_color'], '#ABCDEF')
        self.assertEqual(submitted['subtitle_background_color'], '#112233')
        self.assertIs(submitted['subtitle_background'], False)
        self.assertEqual(submitted['voice_speed'], 1.7)
        self.assertEqual(submitted['voice_name'], 'Mai Anh')
        self.assertIs(submitted['lock_voice_speed'], True)
        self.assertEqual(submitted['voice_volume'], .6)
        self.assertEqual(submitted['original_volume'], .2)
        self.assertNotIn('preview_text', submitted)


if __name__ == '__main__':
    unittest.main()
