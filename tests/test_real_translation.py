"""Opt-in end-to-end check for the marked real-speech acceptance fixture."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class RealTranslationTests(unittest.TestCase):
    @unittest.skipUnless(os.environ.get('TTVIDEO_REAL_FIXTURE'), 'requires prepared local models and marked fixture')
    def test_cinematic_quality_is_preserved_in_translation(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'result.mp4'
            result = subprocess.run([sys.executable, str(ROOT / 'translate_video.py'), os.environ['TTVIDEO_REAL_FIXTURE'], '--output', str(output)], env=os.environ.copy(), capture_output=True, text=True, timeout=600)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(output.is_file())
            self.assertIn('95', result.stdout)
            self.assertIn('điện ảnh', result.stdout.lower(), result.stdout)
            self.assertNotIn('场景文字', result.stdout)


@unittest.skipUnless(os.environ.get('TTVIDEO_REAL_FIXTURES_DIR'), 'requires labelled OCR fixtures and local models')
class RealOcrFixtureTests(unittest.TestCase):
    def run_video(self, name):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'result.mp4'
            video = Path(os.environ['TTVIDEO_REAL_FIXTURES_DIR']) / name
            result = subprocess.run([sys.executable, str(ROOT / 'translate_video.py'), str(video), '--output', str(output)],
                                    env=os.environ.copy(), capture_output=True, text=True, timeout=1200)
            return result, output.is_file()

    def test_complex_picture_without_original_subtitle(self):
        result, exists = self.run_video('no-original-subtitle.mp4')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(exists)

    def test_one_frame_original_subtitle_fails_safely(self):
        result, exists = self.run_video('short-original-subtitle.mp4')
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertFalse(exists)
        self.assertIn('phụ đề gốc', result.stderr.lower())

    def test_original_subtitle_and_scene_text(self):
        result, exists = self.run_video('long-original-subtitle.mp4')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(exists)
        self.assertNotIn('场景文字', result.stdout)


@unittest.skipUnless(os.environ.get('TTVIDEO_REAL_DIFFICULT_SPEECH'), 'requires local Whisper, OCR, Qwen3 and voice models')
class RealDifficultSpeechTests(unittest.TestCase):
    def test_synthetic_speech_sources(self):
        fixtures = ROOT / 'tests' / 'fixtures' / 'difficult-speech'
        for name in ('noisy-matching-caption.mp4', 'clear-different-caption.mp4'):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                output = Path(directory) / 'result.mp4'
                result = subprocess.run([sys.executable, str(ROOT / 'translate_video.py'), str(fixtures / name), '--output', str(output)],
                                        env=os.environ.copy(), capture_output=True, text=True, timeout=600)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue(output.is_file())
                self.assertIn('今天给大家推荐一个网站 | Việt', result.stdout)
