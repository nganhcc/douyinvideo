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


