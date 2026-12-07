"""Regression coverage through the narration alignment interface."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from narration import (
    NarrationAudio, NarrationInput, ShorterTranslationRequired, align_narration, align_sequentially,
)
from export_settings import ExportSettings
import translate_video
from web_translation import WebTranslationTask


class NarrationRecoveryTests(unittest.TestCase):
    text = 'Tôi sẽ giới thiệu công cụ này'

    def input(self, start=43920, end=49760, text=None):
        return NarrationInput(text or self.text, start, end)

    def audio(self, durations):
        return NarrationAudio(Path('/unused'), Mock(), Mock(side_effect=durations))

    def test_final_sentence_adjusts_only_the_needed_clip_within_cap(self):
        def measure(baseline, output, speed):
            self.assertEqual(baseline, Path('/unused/baseline-0.wav'))
            return 6.30 * 1.5 / speed

        audio = self.audio(measure)
        shorten = Mock()
        [clip] = list(align_narration([self.input()], audio, duration=49.8, speed=1.5,
                                     lock_speed=False, shorten=shorten))
        shorten.assert_not_called()
        audio.synthesize.assert_called_once()
        self.assertEqual(audio.measure.call_count, 2)
        self.assertGreater(clip.speed, 1.60)
        self.assertLessEqual(clip.speed, 1.65)
        self.assertAlmostEqual(clip.start, 43.92, places=2)
        self.assertLessEqual(clip.start + clip.duration, 49.8)

    def test_prefers_existing_speed_when_reducing_padding_is_enough(self):
        audio = self.audio([4.15])
        [clip] = list(align_narration([self.input(start=1000)], audio, duration=5.2,
                                     speed=1.5, lock_speed=False))
        audio.measure.assert_called_once()
        self.assertEqual(clip.speed, 1.5)
        self.assertAlmostEqual(clip.start, 1.05)
        self.assertAlmostEqual(clip.start + clip.duration, 5.2)

    def test_reduces_an_earlier_clip_when_delay_accumulates(self):
        audio = self.audio([3.65, 1, 3.49])
        inputs = [self.input(start=0), self.input(start=2000)]
        first, second = align_narration(inputs, audio, duration=10, speed=1.5, lock_speed=False)
        self.assertGreater(first.speed, 1.5)
        self.assertEqual(second.speed, 1.5)
        self.assertGreaterEqual(second.start, first.start + first.duration)
        self.assertLessEqual(second.start, 3.5)

    def test_locked_pace_returns_the_text_actually_synthesized(self):
        audio = self.audio([6.3, 5.5])
        shorter = 'Tôi giới thiệu công cụ'
        shorten = Mock(return_value=shorter)
        with patch('sys.stderr'):
            [clip] = list(align_narration([self.input()], audio, duration=49.8, speed=1.5,
                                         lock_speed=True, shorten=shorten))
        shorten.assert_called_once()
        self.assertEqual(shorten.call_args.args[1:], (0, 6300, 5880))
        self.assertTrue(all(call.args[-1] == 1.5 for call in audio.measure.call_args_list))
        text, baseline, _ = audio.synthesize.call_args.args
        self.assertEqual(text, clip.text)
        self.assertEqual(clip.text, shorter)
        self.assertEqual(baseline, Path('/unused/baseline-0-short.wav'))
        self.assertEqual(clip.voice, Path('/unused/voice-0-short.wav'))
        self.assertLessEqual(clip.start + clip.duration, 49.8)

    def test_reports_shortage_when_recovery_cannot_fit(self):
        audio = self.audio([6.3, 6.1])
        shorten = Mock(return_value=self.text)
        with self.assertRaisesRegex(RuntimeError, r'43.92–49.76s: còn thiếu 0.220s'):
            list(align_narration([self.input()], audio, duration=49.8, speed=1.9,
                                 lock_speed=False, shorten=shorten))
        self.assertEqual(audio.measure.call_args.args[-1], 2.0)
        shorten.assert_called_once()

    def test_web_translation_needs_a_shorter_answer_for_the_affected_segment(self):
        text = 'Chào mừng bạn tới Việt Nam'
        audio = self.audio([2])
        with self.assertRaises(ShorterTranslationRequired) as caught:
            list(align_narration([self.input(start=0, end=1000, text=text)], audio,
                                 duration=1, speed=1.5, lock_speed=True))
        self.assertEqual(caught.exception.segment_id, 1)
        self.assertEqual(caught.exception.target_words, 3)
        self.assertEqual(caught.exception.translation, text)
        audio.synthesize.assert_called_once()
        audio.measure.assert_called_once()

    def test_sequential_policy_repeats_at_requested_pace_and_never_cuts_speech(self):
        audio = self.audio([2, 1.5, 1.1])
        with self.assertRaisesRegex(RuntimeError, 'không vừa sau 3 lượt'):
            list(align_sequentially([self.input(start=0, end=1000)], audio, duration=1, speed=1.5))
        self.assertEqual(audio.synthesize.call_count, 3)
        self.assertEqual([call.args[-1] for call in audio.measure.call_args_list], [1.5, 1.5, 1.5])


class NarrationPipelineTests(unittest.TestCase):
    def job(self, directory):
        job = translate_video.Job(directory / 'source.mp4', directory / 'output.mp4',
                                  ExportSettings(lock_voice_speed=True), recover=True)
        job.temp, job.duration = directory, 1
        job.visual = {'width': 320, 'height': 240}
        job.segments = [{'text': '你好', 'offsets': {'from': 0, 'to': 1000}, 'source_ids': [1]}]
        job.translations = ['Chào mừng bạn tới Việt Nam']
        return job

    def test_pipeline_renders_subtitles_from_the_same_text_as_the_measured_audio(self):
        with tempfile.TemporaryDirectory() as directory:
            job = self.job(Path(directory))
            worker = Mock()
            shorter = 'Chào bạn'
            with (
                patch.object(translate_video.importlib.metadata, 'version', return_value='3.7.1'),
                patch.object(translate_video, '_measure_voice', side_effect=[2, .8]),
                patch.object(translate_video, '_call_batch', return_value=[shorter]),
                patch.object(translate_video, 'subtitle_image') as render,
                patch('sys.stdout'), patch('sys.stderr'),
            ):
                translate_video.tts_job(job, worker)
            self.assertFalse(job.failed)
            self.assertEqual(worker.synthesize.call_args.args[0], shorter)
            self.assertEqual(render.call_args.args[0], shorter)
            [(voice, [(caption, cue_start, cue_end)], start, end)] = job.clips
            self.assertEqual(voice.name, 'voice-0-short.wav')
            self.assertEqual(caption.name, 'caption-0-0.png')
            self.assertEqual((cue_start, cue_end), (start, end))
            self.assertAlmostEqual(end - start, .8)

    def test_pipeline_saves_web_revision_request_without_calling_local_shortener(self):
        with tempfile.TemporaryDirectory() as directory:
            job = self.job(Path(directory))
            task = WebTranslationTask(Path(directory) / 'web')
            task.create({})
            task.save_checkpoint([], job.segments)
            job.web_translation = task.directory
            with (
                patch.object(translate_video.importlib.metadata, 'version', return_value='3.7.1'),
                patch.object(translate_video, '_measure_voice', return_value=2),
                patch.object(translate_video, '_call_batch') as call_model,
                patch('sys.stderr'),
            ):
                translate_video.tts_job(job, Mock())
            call_model.assert_not_called()
            self.assertTrue(job.failed)
            self.assertEqual(task.single_status(active=False)['state'], 'repair')
            repair = json.loads((task.directory / 'repair.json').read_text())
            self.assertEqual((repair['id'], repair['target_words'], repair['translation']),
                             (1, 3, job.translations[0]))
