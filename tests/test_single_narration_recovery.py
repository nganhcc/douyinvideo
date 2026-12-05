"""Regression coverage for the single-video narration timing policy."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import translate_video as video


class NarrationRecoveryTests(unittest.TestCase):
    def make_job(self, duration=49.8, speed=1.5, locked=False):
        return SimpleNamespace(duration=duration, voice_speed=speed, lock_voice_speed=locked,
                               temp=Path('/unused'), translations=['Tôi sẽ giới thiệu công cụ này'])

    def make_line(self, job, start=43920, duration=6.3, index=0):
        return video.Narration(job.translations[0], start, 49760, index, Path('base.wav'),
                               Path('voice.wav'), duration, job.voice_speed)

    def test_final_sentence_adjusts_only_the_needed_clip_within_cap(self):
        job = self.make_job()
        line = self.make_line(job)
        speeds = []

        def measure(baseline, output, speed):
            self.assertEqual(baseline, Path('base.wav'))
            speeds.append(speed)
            return 6.30 * 1.5 / speed

        with patch.object(video, '_measure_voice', side_effect=measure), \
                patch.object(video, '_shorten_narration') as shorten:
            [(audio, start)] = list(video._recover_narration(job, None, [line]))
        shorten.assert_not_called()
        self.assertEqual(len(speeds), 1)
        self.assertGreater(speeds[0], 1.60)
        self.assertLessEqual(speeds[0], 1.65)
        self.assertAlmostEqual(start, 43.92, places=2)
        self.assertLessEqual(start + audio.duration, job.duration)

    def test_prefers_existing_speed_when_reducing_padding_is_enough(self):
        job = self.make_job(duration=5.2)
        line = self.make_line(job, start=1000, duration=4.15)
        with patch.object(video, '_measure_voice') as measure:
            [(audio, start)] = list(video._recover_narration(job, None, [line]))
        measure.assert_not_called()
        self.assertEqual(audio.speed, 1.5)
        self.assertAlmostEqual(start, 1.05)
        self.assertAlmostEqual(start + audio.duration, 5.2)

    def test_reduces_an_earlier_clip_when_delay_accumulates(self):
        job = self.make_job(duration=10)
        lines = [self.make_line(job, start=0, duration=3.65),
                 self.make_line(job, start=2000, duration=1, index=1)]
        with patch.object(video, '_measure_voice', return_value=3.49):
            result = list(video._recover_narration(job, None, lines))
        self.assertGreater(result[0][0].speed, 1.5)
        self.assertEqual(result[1][0].speed, 1.5)
        self.assertGreaterEqual(result[1][1], result[0][1] + result[0][0].duration)
        self.assertLessEqual(result[1][1], 3.5)

    def test_locked_pace_uses_the_same_shortened_text_for_audio_and_subtitles(self):
        job = self.make_job(locked=True)
        line = self.make_line(job)
        with patch.object(video, '_measure_voice') as measure, \
                patch.object(video, '_shorten_narration', return_value='Tôi giới thiệu công cụ') as shorten, \
                patch.object(video, '_synthesize_line', return_value=(Path('short.wav'), Path('short-voice.wav'), 5.5)) as synthesize, \
                patch('sys.stderr'):
            [(audio, start)] = list(video._recover_narration(job, None, [line]))
        measure.assert_not_called()
        shorten.assert_called_once()
        synthesize.assert_called_once_with(job, None, line, 'Tôi giới thiệu công cụ', '-short')
        self.assertEqual(job.translations, ['Tôi giới thiệu công cụ'])
        self.assertEqual(audio.text, job.translations[0])
        self.assertEqual(audio.speed, 1.5)
        self.assertLessEqual(start + audio.duration, job.duration)

    def test_reports_shortage_when_recovery_cannot_fit(self):
        job = self.make_job(speed=1.9)
        line = self.make_line(job)
        with patch.object(video, '_measure_voice', return_value=6.1) as measure, \
                patch.object(video, '_shorten_narration', return_value=line.text) as shorten:
            with self.assertRaisesRegex(RuntimeError, r'43.92–49.76s: còn thiếu 0.220s'):
                list(video._recover_narration(job, None, [line]))
        self.assertEqual(measure.call_args.args[-1], 2.0)
        shorten.assert_called_once()
