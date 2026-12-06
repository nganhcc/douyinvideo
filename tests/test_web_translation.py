import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import translate_video


class WebTranslationTests(unittest.TestCase):
    def test_rejects_an_answer_from_another_prompt(self):
        answer = json.dumps({'request_id': 'old', 'translations': [{'id': 1, 'translation': 'Xin chào'}]})
        with self.assertRaisesRegex(ValueError, 'không khớp'):
            translate_video.parse_web_translation(answer, 'current', {1})

    def test_import_accepts_fenced_json_with_ids_out_of_order(self):
        response = {'request_id': 'current', 'translations': [
            {'id': 2, 'translation': 'Đến Việt Nam'}, {'id': 1, 'translation': 'Xin chào'},
        ]}
        answer = '```json\n' + json.dumps(response) + '\n```'
        self.assertEqual(translate_video.parse_web_translation(answer, 'current', {1, 2}),
                         {1: 'Xin chào', 2: 'Đến Việt Nam'})

    def test_import_rejects_duplicate_and_missing_ids(self):
        entries = [{'id': 1, 'translation': 'Xin chào'}] * 2
        answer = json.dumps({'request_id': 'current', 'translations': entries})
        with self.assertRaisesRegex(ValueError, 'trùng ID 1.*thiếu ID 2'):
            translate_video.parse_web_translation(answer, 'current', {1, 2})

    def test_overlong_web_translation_requests_a_revision_without_ollama(self):
        job = SimpleNamespace(duration=1, voice_speed=1.5, lock_voice_speed=True)
        line = translate_video.Narration('Chào mừng bạn tới Việt Nam', 0, 1000, 0, duration=2, speed=1.5)
        with patch.object(translate_video, '_shorten_narration') as shorten:
            with self.assertRaises(translate_video.WebTranslationTooLong) as caught:
                list(translate_video._recover_narration(job, None, [line], web_translation=True))
        shorten.assert_not_called()
        self.assertEqual(caught.exception.segment_id, 1)
        self.assertEqual(caught.exception.target_words, 3)

    def test_web_export_retry_reuses_rendered_audio_after_encode_failure(self):
        def synthesize(job, worker):
            voice = job.temp / 'voice.wav'
            caption = job.temp / 'caption.png'
            voice.touch()
            caption.touch()
            job.clips = [(voice, [(caption, 0, 1)], 0, 1)]

        def encode(job, *, candidate_dir, publish_record):
            self.assertTrue(all(clip[0].is_file() for clip in job.clips))
            if not failures:
                failures.append('encode')
                job.fail(RuntimeError('Ghép video thất bại'))
            else:
                job.output.touch()

        failures = []
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            task = root / 'task'
            task.mkdir()
            source, output = root / 'source.mp4', root / 'output.mp4'
            source.touch()
            translate_video.write_json_atomic(task / 'checkpoint.json', {
                'segments': [{}], 'video_signature': translate_video.video_signature(source),
            })
            translate_video.write_json_atomic(task / 'translations.json', ['Xin chào'])
            with (
                patch.object(translate_video, 'probe_job'),
                patch.object(translate_video, 'tts_job', side_effect=synthesize) as tts,
                patch.object(translate_video, 'encode_job', side_effect=encode),
            ):
                for _ in range(2):
                    job = translate_video.Job(source, output, .91)
                    job.web_translation = task
                    translate_video.web_export(job, None)
                tts.assert_called_once()
            self.assertTrue(output.is_file())
            self.assertTrue((task / 'completed.json').is_file())
            self.assertFalse((task / 'render').exists())
