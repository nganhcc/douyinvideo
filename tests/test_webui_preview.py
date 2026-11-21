"""Exercise the preview HTTP boundary with real, tiny video fixtures; no models."""
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
import urllib.error
import urllib.parse
import urllib.request

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import webui
from translate_video import subtitle_image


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
        for name, size in [('wide.mp4', (320, 180)), ('tall.mp4', (180, 320))]:
            with self.subTest(video=name):
                status, headers, body = self.request('/preview-subtitle', name=name,
                    text='Việt Nam rất đẹp', position=.8, scale=1.5, font=webui.DEFAULT_FONT_KEY)
                self.assertEqual(status, 200, body)
                expected_path = self.root / 'expected.png'
                subtitle_image('Việt Nam rất đẹp', *size, expected_path, round(size[1] * .8), 1.5, font)
                with Image.open(io.BytesIO(body)) as actual, Image.open(expected_path) as expected:
                    self.assertEqual(actual.tobytes(), expected.tobytes())
                    bounds = actual.getbbox()
                    self.assertEqual(json.loads(headers['X-Subtitle-Bounds']),
                        [bounds[0] / size[0], bounds[1] / size[1], bounds[2] / size[0], bounds[3] / size[1]])

    def test_invalid_requests_fail_clearly(self):
        cases = [('/preview-frame', {'time': '-1'}), ('/preview-frame', {'time': 'nan'}),
                 ('/preview-frame', {'time': '3'}),
                 ('/preview-subtitle', {'text': ''}),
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
        with patch.object(webui.subprocess, 'run', return_value=subprocess.CompletedProcess([], 1, b'', b'failed')):
            status, _, body = self.request('/preview-frame', name='wide.mp4')
        self.assertEqual(status, 500)
        self.assertIn('Không lấy được', json.loads(body)['error'])

    def test_submit_keeps_selected_parameters_and_never_uses_sample_text(self):
        submitted = {}
        finished = threading.Event()
        def capture(job_id, video_path, output_path, params):
            submitted.update(params)
            finished.set()
        data = urllib.parse.urlencode(dict(video='wide.mp4', output='preview-test-output.mp4',
            subtitle_position='.72', font_scale='1.5', font_style='arial_bold',
            voice_speed='1.7', voice_volume='.6', original_volume='.2', voice_name='Mai Anh',
            preview_text='Không đưa câu này vào video')).encode()
        with patch.object(webui, 'run_job', side_effect=capture) as run:
            with urllib.request.urlopen(self.base + '/run', data=data) as response:
                self.assertEqual(response.status, 200)
            self.assertTrue(finished.wait(timeout=2))
            self.assertTrue(run.called)
        self.assertEqual(submitted['subtitle_position'], .72)
        self.assertEqual(submitted['font_scale'], 1.5)
        self.assertEqual(submitted['font_path'], webui.FONT_CHOICES['arial_bold'][1])
        self.assertEqual(submitted['voice_speed'], 1.7)
        self.assertEqual(submitted['voice_volume'], .6)
        self.assertEqual(submitted['original_volume'], .2)
        self.assertNotIn('preview_text', submitted)


if __name__ == '__main__':
    unittest.main()
