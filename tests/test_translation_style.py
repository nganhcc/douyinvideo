import json
from pathlib import Path
import sys
import tempfile
import unittest
import urllib.error
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import translate_video as video


class FakeResponse:
    def __init__(self, data):
        self._data = data

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self):
        return json.dumps(self._data).encode()


def echo_opener(prefix=''):
    calls = []

    class Opener:
        def open(self, request, timeout=None):
            body = json.loads(request.data)
            calls.append(body)
            segments = json.loads(body['messages'][-1]['content'])['segments']
            translations = [{'id': s['id'], 'translation': f'{prefix}{s["id"]}'} for s in segments]
            return FakeResponse({'message': {'content': json.dumps(translations)}})
    return Opener(), calls


class TranslateFunctionTests(unittest.TestCase):
    def segments(self, count):
        return [{'text': f'第{i}句', 'offsets': {'from': i * 1000, 'to': i * 1000 + 900}} for i in range(1, count + 1)]

    def test_edit_pass_runs_by_default_and_can_be_disabled(self):
        opener, calls = echo_opener('VI')
        with mock.patch.object(video.urllib.request, 'build_opener', return_value=opener), \
                mock.patch.dict('os.environ', {}, clear=False):
            result = video.translate(self.segments(2))
        self.assertEqual(result, ['VI1', 'VI2'])
        self.assertEqual(len(calls), 2)
        self.assertIn('video_transcript', json.loads(calls[1]['messages'][-1]['content']))
        self.assertIn('draft_translation', json.loads(calls[1]['messages'][-1]['content']))

        opener, calls = echo_opener('VI')
        with mock.patch.object(video.urllib.request, 'build_opener', return_value=opener), \
                mock.patch.dict('os.environ', {'TTVIDEO_TRANSLATION_EDIT_PASS': '0'}, clear=False):
            result = video.translate(self.segments(2))
        self.assertEqual(result, ['VI1', 'VI2'])
        self.assertEqual(len(calls), 1)

    def test_context_carries_full_transcript_and_prior_translations(self):
        opener, calls = echo_opener('VI')
        with mock.patch.object(video.urllib.request, 'build_opener', return_value=opener), \
                mock.patch.dict('os.environ', {'TTVIDEO_TRANSLATION_EDIT_PASS': '0'}, clear=False):
            video.translate(self.segments(4))
        first_content = json.loads(calls[0]['messages'][-1]['content'])
        second_content = json.loads(calls[1]['messages'][-1]['content'])
        self.assertEqual(len(first_content['video_transcript']), 4)
        self.assertEqual(second_content['translated_so_far'], ['VI1', 'VI2', 'VI3'])

    def test_failing_batch_is_split_into_single_segments(self):
        calls = []

        class Opener:
            def open(self, request, timeout=None):
                body = json.loads(request.data)
                calls.append(body)
                segments = json.loads(body['messages'][-1]['content'])['segments']
                if len(segments) == 3:
                    return FakeResponse({'message': {'content': '[]'}})
                translations = [{'id': s['id'], 'translation': f'VI{s["id"]}'} for s in segments]
                return FakeResponse({'message': {'content': json.dumps(translations)}})
        with mock.patch.object(video.urllib.request, 'build_opener', return_value=Opener()), \
                mock.patch.dict('os.environ', {'TTVIDEO_TRANSLATION_EDIT_PASS': '0'}, clear=False):
            result = video.translate(self.segments(3))
        self.assertEqual(result, ['VI1', 'VI2', 'VI3'])
        self.assertEqual(len(calls), 6)

    def test_single_video_preserves_valid_edits_and_recovers_only_missing_id(self):
        calls = []

        class Opener:
            def open(self, request, timeout=None):
                body = json.loads(request.data)
                content = json.loads(body['messages'][-1]['content'])
                ids = [segment['id'] for segment in content['segments']]
                editing = 'draft_translation' in content
                calls.append((body, content, ids, editing))
                items = [{'id': i, 'translation': f'{"Biên tập" if editing else "Bản đầu"} {i}'}
                         for i in ids if not editing or i != 2]
                return FakeResponse({'message': {'content': json.dumps(items)}})

        with mock.patch.object(video.urllib.request, 'build_opener', return_value=Opener()), \
                mock.patch.dict('os.environ', {'TTVIDEO_TRANSLATION_EDIT_PASS': '1'}):
            with mock.patch('sys.stderr') as stderr:
                result = video.translate(self.segments(4), recover=True)

        self.assertEqual(result, ['Biên tập 1', 'Bản đầu 2', 'Biên tập 3', 'Biên tập 4'])
        edits = [call for call in calls if call[3]]
        self.assertEqual([call[2] for call in edits], [[1, 2, 3]] * 3 + [[2]] * 3 + [[4]])
        self.assertNotIn('format', edits[0][0])
        self.assertEqual(edits[1][0]['format']['items']['properties']['id']['enum'], [1, 2, 3])
        self.assertEqual(edits[-1][1]['edited_so_far'], result[:3])
        self.assertIn('Dùng bản dịch lượt đầu cho ID 2', str(stderr.write.call_args_list))

    def test_single_video_rejects_duplicate_ids_and_untranslated_items(self):
        items, problems = video._translation_items(
            '[{"id": 1, "translation": "Một"}, {"id": 1, "translation": "Lặp"}, '
            '{"id": 2, "translation": "中文"}, {"id": 4, "translation": "Thừa"}]', {1, 2, 3})
        self.assertEqual(items, {})
        for detail in ('trùng ID 1', 'chữ Hán ở ID 2', 'thiếu ID 3', 'thừa ID 4'):
            self.assertIn(detail, problems)

    def test_single_video_stops_on_unrecoverable_first_pass(self):
        opener = mock.Mock()
        opener.open.side_effect = lambda *a, **kw: FakeResponse({'message': {'content': '[]'}})
        with mock.patch.object(video.urllib.request, 'build_opener', return_value=opener):
            with self.assertRaisesRegex(RuntimeError, 'Dịch .*thiếu ID 1'):
                video.translate(self.segments(1), recover=True)
        self.assertEqual(opener.open.call_count, 3)

    def test_connection_refused_fails_fast_without_retrying(self):
        class Opener:
            def open(self, request, timeout=None):
                raise urllib.error.URLError(ConnectionRefusedError())
        with mock.patch.object(video.urllib.request, 'build_opener', return_value=Opener()):
            with self.assertRaises(RuntimeError):
                video.translate(self.segments(1))

    def test_missing_style_file_falls_back_to_empty_style(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / 'missing.json'
            with mock.patch.dict('os.environ', {'TTVIDEO_TRANSLATION_STYLE': str(missing)}, clear=False):
                style = video.load_translation_style()
        self.assertEqual(style, {'address_terms': '', 'glossary': [], 'examples': []})

    def test_glossary_and_address_terms_are_injected_into_the_prompt(self):
        with tempfile.TemporaryDirectory() as directory:
            style_path = Path(directory) / 'style.json'
            style_path.write_text(json.dumps({'address_terms': "Xưng 'mình', gọi 'bạn'.",
                                               'glossary': [{'zh': '测试', 'vi': 'kiểm thử'}], 'examples': []}))
            opener, calls = echo_opener('VI')
            with mock.patch.object(video.urllib.request, 'build_opener', return_value=opener), \
                    mock.patch.dict('os.environ', {'TTVIDEO_TRANSLATION_STYLE': str(style_path),
                                                    'TTVIDEO_TRANSLATION_EDIT_PASS': '0'}, clear=False):
                video.translate(self.segments(1))
        system_prompt = calls[0]['messages'][0]['content']
        self.assertIn("Xưng 'mình', gọi 'bạn'.", system_prompt)
        self.assertIn('测试 = kiểm thử', system_prompt)

    def test_few_shot_examples_are_sent_as_extra_messages(self):
        with tempfile.TemporaryDirectory() as directory:
            style_path = Path(directory) / 'style.json'
            style_path.write_text(json.dumps({'address_terms': '', 'glossary': [],
                                               'examples': [{'zh': '你好', 'vi': 'Xin chào'}]}))
            opener, calls = echo_opener('VI')
            with mock.patch.object(video.urllib.request, 'build_opener', return_value=opener), \
                    mock.patch.dict('os.environ', {'TTVIDEO_TRANSLATION_STYLE': str(style_path),
                                                    'TTVIDEO_TRANSLATION_EDIT_PASS': '0'}, clear=False):
                video.translate(self.segments(1))
        messages = calls[0]['messages']
        self.assertEqual(len(messages), 4)
        self.assertEqual(messages[1]['role'], 'user')
        self.assertEqual(messages[2]['role'], 'assistant')
        self.assertIn('Xin chào', messages[2]['content'])

    def test_think_mode_defaults_on_and_can_be_disabled(self):
        opener, calls = echo_opener('VI')
        with mock.patch.object(video.urllib.request, 'build_opener', return_value=opener), \
                mock.patch.dict('os.environ', {'TTVIDEO_TRANSLATION_EDIT_PASS': '0'}, clear=False):
            video.translate(self.segments(1))
        self.assertTrue(calls[0]['think'])

        opener, calls = echo_opener('VI')
        with mock.patch.object(video.urllib.request, 'build_opener', return_value=opener), \
                mock.patch.dict('os.environ', {'TTVIDEO_TRANSLATION_EDIT_PASS': '0',
                                                'TTVIDEO_OLLAMA_THINK': '0'}, clear=False):
            video.translate(self.segments(1))
        self.assertFalse(calls[0]['think'])


if __name__ == '__main__':
    unittest.main()
