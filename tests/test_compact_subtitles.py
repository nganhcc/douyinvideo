import math
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import translate_video as video


class CompactSubtitleTests(unittest.TestCase):
    def test_accented_displays_and_outline_fit_real_video_safe_bounds(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            for width, height in ((922, 576), (640, 480)):
                for bottom in (height - round(height * .09), round(height * .78)):
                    for text in ('Cấp độ điện ảnh', '95 phút điện ảnh', 'ĐẶC BIỆT QUAN TRỌNG'):
                        with self.subTest(size=(width, height), bottom=bottom, text=text):
                            chunks = video.subtitle_chunks(text, width, height, temp, 0, bottom)
                            self.assertEqual(chunks, [text])
                            path = temp / 'render.png'
                            video.subtitle_image(chunks[0], width, height, path, bottom)
                            with Image.open(path) as image:
                                bounds = image.getbbox()
                            self.assertGreaterEqual(bounds[0], math.ceil(width * .06))
                            self.assertLessEqual(bounds[2], width - math.ceil(width * .06))
                            self.assertGreaterEqual(bounds[1], max(4, round(height * .02)))
                            self.assertLessEqual(bounds[3], bottom)

    def test_two_accented_lines_fit_without_clipping(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'two-lines.png'
            bottom = 576 - round(576 * .09)
            # Four long syllables require two lines at this frame width.
            video.subtitle_image('NGHIÊNG NGHIÊNG NGHIÊNG NGHIÊNG', 180, 576, path, bottom)
            with Image.open(path) as image:
                bounds = image.getbbox()
            self.assertLessEqual(bounds[3], bottom)
            self.assertGreaterEqual(bounds[1], round(576 * .02))
            self.assertGreater(bounds[3] - bounds[1], video.subtitle_font_size(576))

    def test_font_is_half_the_previous_size_including_minimum(self):
        for height in (240, 480, 720, 1080, 1920):
            with self.subTest(height=height):
                previous = max(16, round(height * .045))
                self.assertLessEqual(abs(video.subtitle_font_size(height) - previous / 2), .5)

    def test_short_displays_preserve_all_text_on_all_aspect_ratios(self):
        with tempfile.TemporaryDirectory() as directory:
            for size in ((240, 320), (320, 240), (240, 240)):
                for text in ('Việt Nam', 'Hôm nay trời rất đẹp',
                             'Trí tuệ nhân tạo giúp chúng ta làm việc.',
                             'Một hai ba bốn năm sáu bảy tám chín'):
                    with self.subTest(size=size, text=text):
                        bottom = size[1] - round(size[1] * .09)
                        chunks = video.subtitle_chunks(text, *size, Path(directory), 0, bottom)
                        self.assertEqual(' '.join(chunks), text)
                        self.assertTrue(all(1 <= len(chunk.split()) <= 4 for chunk in chunks))
                        if len(text.split()) >= 6:
                            self.assertTrue(all(3 <= len(chunk.split()) <= 4 for chunk in chunks))

    def test_single_display_needs_no_split(self):
        self.assertEqual(video.align_subtitle_chunks(['Xin chào'], 1.2), [0.0, 1.2])

    def test_boundaries_split_proportionally_to_word_count(self):
        chunks = ['Hôm nay trời đẹp', 'chúng ta đi']
        boundaries = video.align_subtitle_chunks(chunks, 2.4)
        self.assertEqual(boundaries, [0.0, 2.4 * 4 / 7, 2.4])

    def test_boundaries_are_increasing_and_end_at_duration(self):
        chunks = ['Một hai ba', 'bốn năm sáu', 'bảy']
        boundaries = video.align_subtitle_chunks(chunks, 9.0)
        self.assertEqual(len(boundaries), len(chunks) + 1)
        self.assertEqual(boundaries[0], 0.0)
        self.assertEqual(boundaries[-1], 9.0)
        self.assertTrue(all(a < b for a, b in zip(boundaries, boundaries[1:])))

    def test_subtitle_stream_switches_at_the_cue_boundaries_and_clears_gaps(self):
        from PIL import Image

        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory)
            first, second = temp / 'first.png', temp / 'second.png'
            Image.new('RGBA', (32, 32), 'white').save(first)
            Image.new('RGBA', (32, 32), 'gray').save(second)
            # Fractional transitions around frame times must not be rounded
            # to the PNG demuxer's default 25 fps clock.
            cues = [(first, .101, .25), (second, .25, .349), (first, .401, .499)]
            job = SimpleNamespace(temp=temp, visual={'width': 32, 'height': 32},
                                  duration=.6, clips=[(None, cues, 0, .6)])
            manifest = video.write_subtitle_timeline(job)
            frames = subprocess.check_output([
                'ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=black:s=32x32:r=20:d=0.6',
                '-f', 'concat', '-safe', '0', '-i', str(manifest),
                '-filter_complex', '[0:v][1:v]overlay=0:0', '-pix_fmt', 'yuv420p',
                '-f', 'rawvideo', '-',
            ])
            luminance = list(frames[::32 * 32 * 3 // 2])
            black, white, gray = 16, 235, 126
            self.assertEqual(luminance, [black, black, black, white, white, gray,
                                         gray, black, black, white, black, black])
