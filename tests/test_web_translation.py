import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import translate_video
from export_settings import ExportSettings
from translation_content import parse_web_translation
from web_translation import WebTranslationTask, video_signature, write_json_atomic


class WebTranslationTests(unittest.TestCase):
    def test_rejects_an_answer_from_another_prompt(self):
        answer = json.dumps({'request_id': 'old', 'translations': [{'id': 1, 'translation': 'Xin chào'}]})
        with self.assertRaisesRegex(ValueError, 'không khớp'):
            parse_web_translation(answer, 'current', {1})

    def test_import_accepts_fenced_json_with_ids_out_of_order(self):
        response = {'request_id': 'current', 'translations': [
            {'id': 2, 'translation': 'Đến Việt Nam'}, {'id': 1, 'translation': 'Xin chào'},
        ]}
        answer = '```json\n' + json.dumps(response) + '\n```'
        self.assertEqual(parse_web_translation(answer, 'current', {1, 2}),
                         {1: 'Xin chào', 2: 'Đến Việt Nam'})

    def test_import_rejects_duplicate_and_missing_ids(self):
        entries = [{'id': 1, 'translation': 'Xin chào'}] * 2
        answer = json.dumps({'request_id': 'current', 'translations': entries})
        with self.assertRaisesRegex(ValueError, 'trùng ID 1.*thiếu ID 2'):
            parse_web_translation(answer, 'current', {1, 2})

    def test_web_export_retry_reuses_rendered_audio_after_encode_failure(self):
        def synthesize(job, worker):
            voice = job.temp / 'voice.wav'
            caption = job.temp / 'caption.png'
            voice.touch()
            caption.touch()
            job.clips = [(voice, [(caption, 0, 1)], 0, 1)]

        def encode(job, *, candidate_dir, publish):
            self.assertTrue(all(clip[0].is_file() for clip in job.clips))
            if not failures:
                failures.append('encode')
                job.fail(RuntimeError('Ghép video thất bại'))
            else:
                candidate = candidate_dir / 'candidate.mp4'
                candidate.touch()
                publish(candidate, job.output)

        failures = []
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            task = root / 'task'
            task.mkdir()
            source, output = root / 'source.mp4', root / 'output.mp4'
            source.touch()
            write_json_atomic(task / 'checkpoint.json', {
                'segments': [{}], 'video_signature': video_signature(source),
            })
            write_json_atomic(task / 'translations.json', ['Xin chào'])
            with (
                patch.object(translate_video, 'probe_job'),
                patch.object(translate_video, 'tts_job', side_effect=synthesize) as tts,
                patch.object(translate_video, 'encode_job', side_effect=encode),
            ):
                for _ in range(2):
                    job = translate_video.Job(source, output, ExportSettings())
                    job.web_translation = task
                    translate_video.web_export(job, None)
                tts.assert_called_once()
            self.assertTrue(output.is_file())
            self.assertTrue((task / 'completed.json').is_file())
            self.assertFalse((task / 'render').exists())

    def test_batch_recovers_published_output_before_completion_is_recorded(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            task = WebTranslationTask(root / 'task')
            task.create({})
            task.render_directory.mkdir()
            candidate, output = root / 'candidate.mp4', root / 'output.mp4'
            candidate.write_bytes(b'encoded video')
            output.write_bytes(b'other video')
            with self.assertRaises(FileExistsError):
                task.publish(candidate, output)
            self.assertEqual(output.read_bytes(), b'other video')
            self.assertFalse(task.output_published(output))
            output.unlink()
            task.publish(candidate, output)
            candidate.unlink()
            source = root / 'source.mp4'
            self.assertEqual(task.batch_status(source, output, active_phase=None, queued=False,
                                              prepare_error='', export_error='', notice=''),
                             {'state': 'completed'})
            self.assertFalse((task.directory / 'completed.json').exists())
            job = translate_video.Job(source, output, ExportSettings())
            job.web_translation = task.directory
            with patch.object(translate_video, 'encode_job') as encode:
                translate_video.web_export(job, None)
            encode.assert_not_called()
            self.assertEqual(output.read_bytes(), b'encoded video')
            self.assertTrue((task.directory / 'completed.json').is_file())
            self.assertFalse(task.render_directory.exists())

    def test_batch_acceptance_invalidates_render_but_rejected_repair_leaves_it(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'source.mp4'
            source.touch()
            task = WebTranslationTask(root / 'task')
            task.create({})
            signature = video_signature(source)
            task.save_checkpoint(signature, [{'text': '你好'}])
            original = 'Xin chào bạn'
            original_answer = json.dumps({'request_id': task.id, 'translations': {1: original}})
            task.accept_answer(original_answer, state='waiting', batch=True)
            task.render_directory.mkdir()
            task.save_render([])
            task.request_shorter_translation(1, 2, '你好', original)
            task.set_export_error('Lỗi ghép')
            repair = json.loads((task.directory / 'repair.json').read_text())
            rejected = json.dumps({'request_id': repair['request_id'], 'translations': {1: original}})
            with self.assertRaisesRegex(ValueError, 'câu đã rút gọn'):
                task.accept_answer(rejected, state='repair', batch=True)
            self.assertEqual(task.load_render(), [])
            self.assertEqual(task.export_inputs(signature)[1], [original])
            corrected = json.dumps({'request_id': repair['request_id'], 'translations': {1: 'Chào bạn'}})
            self.assertTrue(task.accept_answer(corrected, state='repair', batch=True))
            self.assertEqual(task.export_inputs(signature)[1], ['Chào bạn'])
            self.assertFalse(task.render_directory.exists())
            self.assertFalse(task.has_export_error())
            self.assertEqual(task.batch_status(source, root / 'output.mp4', active_phase=None, queued=False,
                                              prepare_error='', export_error='', notice=''),
                             {'state': 'ready', 'message': ''})
