"""Style pixels and propagation through CLI and manifest, without running models."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import translate_video as video
import webui


class SubtitleStyleTests(unittest.TestCase):
    def test_background_is_one_solid_padded_box_and_toggle_restores_transparency(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'sub.png'
            for enabled in (True, False):
                video.subtitle_image('NGHIÊNG NGHIÊNG NGHIÊNG NGHIÊNG', 180, 576, path, 500,
                                     subtitle_color='#FF00AA', subtitle_background_color='#123456',
                                     subtitle_background=enabled)
                with Image.open(path) as image:
                    bounds = image.getbbox()
                    colors = {image.getpixel((x, y)) for y in range(image.height) for x in range(image.width)}
                    self.assertIn((255, 0, 170, 255), colors)
                    self.assertIn((0, 0, 0, 255), colors)  # Black outline survives both modes.
                    self.assertEqual(image.getpixel((0, 0))[3], 0)
                    self.assertEqual(bounds[3], 500)
                    alpha = image.getchannel('A').crop(bounds)
                    if enabled:
                        self.assertEqual(image.getpixel((bounds[0], bounds[1])), (18, 52, 86, 255))
                        self.assertEqual(alpha.getextrema(), (255, 255))
                    else:
                        self.assertNotIn((18, 52, 86, 255), colors)
                        self.assertEqual(alpha.getextrema()[0], 0)

    def test_cli_defaults_and_explicit_style_reach_jobs(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'source.mp4'
            source.touch()
            for flags, expected in [([], ('#FFFF00', '#000000', True, None)),
                    (['--subtitle-color', '#112233', '--subtitle-background-color', '#AABBCC',
                      '--no-subtitle-background', '--subtitle-length', '4'], ('#112233', '#AABBCC', False, 4))]:
                with self.subTest(flags=flags), patch.object(sys, 'argv', ['translate_video.py', str(source), *flags]), \
                        patch.object(video, 'run_batch_jobs') as run:
                    self.assertEqual(video.main(), 0)
                    job = run.call_args.args[0][0]
                    self.assertEqual(job.voice_speed, 1.5)
                    self.assertEqual((job.subtitle_color, job.subtitle_background_color, job.subtitle_background,
                                      job.subtitle_max_syllables), expected)

    def test_manifest_inherits_cli_style_and_allows_per_video_overrides(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ('a.mp4', 'b.mp4'):
                (root / name).touch()
            manifest = root / 'jobs.json'
            manifest.write_text(json.dumps([
                dict(video=str(root / 'a.mp4')),
                dict(video=str(root / 'b.mp4'), subtitle_color='#ABCDEF', subtitle_background=False, voice_speed=1.8)]))
            with patch.object(video, 'run_batch_jobs') as run:
                self.assertEqual(video.run_jobs_manifest(manifest, root / 'out', None, .91,
                                 subtitle_background_color='#112233'), 0)
            first, second = run.call_args.args[0]
            self.assertEqual((first.voice_speed, first.subtitle_color, first.subtitle_background), (1.5, '#FFFF00', True))
            self.assertEqual((second.voice_speed, second.subtitle_color, second.subtitle_background), (1.8, '#ABCDEF', False))
            self.assertEqual(first.subtitle_background_color, '#112233')
            self.assertEqual(second.subtitle_background_color, '#112233')

    def test_page_renders_single_video_settings_with_new_defaults(self):
        with patch.object(webui, 'list_videos', return_value=['clip.mp4']):
            page = webui.render_page()
        self.assertIn('id="subtitle_color"', page)
        self.assertIn('<option value="web" selected>Dịch qua web</option>', page)
        self.assertIn('<option value="Xuân Vĩnh" selected>Xuân Vĩnh</option>', page)
        self.assertIn('<option value="4" selected>Tối đa 4 chữ</option>', page)
        self.assertIn('<option value="auto">Tự gom chữ vừa tối đa 2 dòng</option>', page)
        self.assertRegex(page, r'id="voice_speed"[^>]+value="1\.2"')
        self.assertRegex(page, r'id="voice_volume"[^>]+value="1\.0"')
        self.assertRegex(page, r'id="original_volume"[^>]+value="0\.07"')
        self.assertNotIn('Xử lý hàng loạt', page)
