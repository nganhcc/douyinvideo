"""Style pixels and propagation through CLI and manifest, without running models."""
import io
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
from export_settings import ExportSettings
from web_translation import WebTranslationTask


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
                    settings = run.call_args.args[0][0].settings
                    self.assertEqual(settings.voice_speed, 1.5)
                    self.assertEqual((settings.subtitle_color, settings.subtitle_background_color,
                                      settings.subtitle_background, settings.subtitle_max_syllables), expected)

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
                defaults = ExportSettings(subtitle_background_color='#112233', subtitle_length='4')
                self.assertEqual(video.run_jobs_manifest(manifest, root / 'out', None, defaults), 0)
            first, second = (job.settings for job in run.call_args.args[0])
            self.assertEqual((first.voice_speed, first.subtitle_color, first.subtitle_background), (1.5, '#FFFF00', True))
            self.assertEqual((second.voice_speed, second.subtitle_color, second.subtitle_background), (1.8, '#ABCDEF', False))
            self.assertEqual(first.subtitle_background_color, '#112233')
            self.assertEqual(second.subtitle_background_color, '#112233')
            self.assertEqual(second.subtitle_max_syllables, 4)

    def test_manifest_reports_the_video_and_invalid_field_before_running_jobs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first, second = root / 'first.mp4', root / 'second.mp4'
            first.touch()
            second.touch()
            manifest = root / 'jobs.json'
            output = root / 'out'
            for field, value in [('subtitle_position', 0), ('voice_speed', 2.5), ('voice_volume', False),
                                 ('original_volume', float('nan')), ('font_scale', '1.5'),
                                 ('font_path', str(root / 'missing.ttf')), ('voice_name', 'Unknown')]:
                with self.subTest(field=field):
                    manifest.write_text(json.dumps([{'video': str(first)}, {'video': str(second), field: value}]))
                    with patch.object(video, 'run_batch_jobs') as run, patch('sys.stderr', new_callable=io.StringIO) as error:
                        self.assertEqual(video.run_jobs_manifest(manifest, output, None, ExportSettings()), 1)
                    self.assertIn(f'({second}): {field}:', error.getvalue())
                    run.assert_not_called()
                    self.assertFalse(output.exists())

    def test_legacy_web_task_reopens_with_cli_auto_length_and_existing_values(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            task = WebTranslationTask(root / 'task')
            historical = {
                'subtitle_position': .82, 'voice_name': 'Mai Anh', 'voice_speed': 1.5,
                'voice_volume': .75, 'original_volume': .18, 'font_scale': 1.25,
                'font_path': str(root / 'font.ttf'), 'lock_voice_speed': True,
                'subtitle_color': '#ABCDEF', 'subtitle_background_color': '#123456',
                'subtitle_background': False,
            }
            task.create({'video': str(root / 'source.mp4'), 'output': str(root / 'out.mp4'),
                         'params': historical})
            settings = video.load_web_export(task.directory).settings
            self.assertEqual(settings.as_saved(), {**historical, 'subtitle_length': 'auto'})
            self.assertIsNone(settings.subtitle_max_syllables)
            flags = settings.cli_args()
            self.assertEqual(flags[flags.index('--subtitle-length') + 1], 'auto')
            self.assertIn('--lock-voice-speed', flags)
            self.assertIn('--no-subtitle-background', flags)
            older_settings = ExportSettings.from_saved({
                **historical, 'font_path': '', 'subtitle_max_syllables': 4,
            })
            self.assertIsNone(older_settings.font_path)
            self.assertIsNone(older_settings.subtitle_max_syllables)

    def test_web_and_cli_keep_distinct_subtitle_position_limits(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'source.mp4'
            source.touch()
            with (patch.object(sys, 'argv', ['translate_video.py', str(source), '--subtitle-position', '.05']),
                  patch.object(video, 'run_batch_jobs') as run):
                self.assertEqual(video.main(), 0)
            self.assertEqual(run.call_args.args[0][0].settings.subtitle_position, .05)
            with (patch.object(webui, 'INPUT_DIR', root), patch.object(webui, 'OUTPUT_DIR', root)):
                with self.assertRaisesRegex(ValueError, 'subtitle_position'):
                    webui.read_job_form({'video': source.name, 'subtitle_position': '.05'}.get)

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
