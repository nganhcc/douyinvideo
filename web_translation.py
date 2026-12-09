"""Vòng đời của một tác vụ bản dịch web được lưu trên đĩa."""
import json
import os
from pathlib import Path
import shutil
import tempfile
import uuid

from translation_content import parse_web_translation, web_translation_prompt


def write_json_atomic(path, payload):
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            json.dump(payload, stream, ensure_ascii=False)
            stream.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def video_signature(path):
    info = path.stat()
    return [info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns]


class AnswerUnavailable(ValueError):
    """The task cannot accept an answer in its current state."""


class WebTranslationTask:
    """Own the persisted state shared by the Web UI and pipeline processes."""

    def __init__(self, directory):
        self.directory = directory

    @property
    def id(self):
        return self.directory.name

    @staticmethod
    def list_in(root):
        return (WebTranslationTask(path.parent) for path in root.glob('*/job.json'))

    def _read(self, filename):
        return json.loads((self.directory / filename).read_text())

    def _write(self, filename, value):
        write_json_atomic(self.directory / filename, value)

    def _has(self, filename):
        return (self.directory / filename).is_file()

    def _clear(self, *filenames):
        for filename in filenames:
            (self.directory / filename).unlink(missing_ok=True)

    def create(self, metadata):
        self.directory.mkdir(parents=True)
        self._write('job.json', metadata)

    def exists(self):
        return self._has('job.json')

    def metadata(self):
        return self._read('job.json')

    def save_checkpoint(self, source_signature, segments):
        data = [{'id': index, 'text': segment['text']}
                for index, segment in enumerate(segments, start=1)]
        self._write('checkpoint.json', {
            'video_signature': source_signature, 'segments': segments,
            'prompt': web_translation_prompt(self.id, data),
        })

    def export_inputs(self, source_signature):
        checkpoint = self._read('checkpoint.json')
        if checkpoint['video_signature'] != source_signature:
            raise RuntimeError('Video nguồn đã thay đổi. Hãy nhận dạng lại video.')
        return checkpoint['segments'], self._read('translations.json')

    def request_shorter_translation(self, segment_id, target_words, source, translation):
        repair = {
            'request_id': uuid.uuid4().hex, 'id': segment_id,
            'target_words': target_words, 'translation': translation,
        }
        repair['prompt'] = web_translation_prompt(repair['request_id'], [{
            'id': segment_id, 'source': source, 'translation': translation,
        }], repair=repair)
        self._write('repair.json', repair)

    def pending_single(self, *, active):
        return active or (self._has('checkpoint.json') and not self._has('completed.json'))

    def single_status(self, *, active):
        if active:
            return {'state': 'running'}
        if self._has('completed.json'):
            return {'state': 'completed'}
        if not self._has('checkpoint.json'):
            return {'state': 'failed'}
        if self._has('repair.json'):
            repair = self._read('repair.json')
            return {'state': 'repair', 'segment_id': repair['id'], 'prompt': repair['prompt']}
        return {'state': 'waiting', 'prompt': self._read('checkpoint.json')['prompt']}

    def batch_status(self, video, output, *, active_phase, queued, prepare_error, export_error, notice):
        if self._has('completed.json') or self.output_published(output):
            return {'state': 'completed'}
        if active_phase and not (active_phase == 'finish' and self._has('finish_error.json')):
            state = 'queued' if queued else active_phase
            if state == 'finish':
                message = (self._read('progress.json') if self._has('progress.json')
                           else 'Đang chờ trong lượt xuất')
                return {'state': state, 'message': message}
            return {'state': state}
        if not self._has('checkpoint.json'):
            return {'state': 'prepare_failed', 'message': prepare_error}
        checkpoint = self._read('checkpoint.json')
        try:
            if checkpoint['video_signature'] != video_signature(video):
                raise ValueError('Video nguồn đã thay đổi. Hãy tạo prompt mới.')
        except (OSError, ValueError) as exc:
            return {'state': 'source_changed', 'message': str(exc)}
        for state in ('repair', 'supplement'):
            filename = f'{state}.json'
            if self._has(filename):
                fix = self._read(filename)
                if state == 'repair':
                    segment = fix['id']
                    return {
                        'state': 'repair', 'prompt': fix['prompt'], 'message': f'Cần rút gọn đoạn {segment}.',
                        'repair': {
                            'request_id': fix['request_id'], 'source': checkpoint['segments'][segment - 1]['text'],
                            'translation': fix['translation'], 'target_words': fix['target_words'],
                        },
                    }
                return {'state': state, 'prompt': fix['prompt'],
                        'message': fix['message']}
        if self._has('translations.json'):
            if self._has('finish_error.json') or export_error:
                return {'state': 'finish_failed',
                        'message': export_error or self._read('finish_error.json')}
            return {'state': 'ready', 'message': notice}
        return {'state': 'waiting', 'prompt': checkpoint['prompt']}

    def accept_manual_repair(self, translation, request_id, *, state, output):
        if state != 'repair':
            raise AnswerUnavailable('Tác vụ chưa sẵn sàng nhận câu sửa.')
        repair = self._read('repair.json')
        if request_id != repair['request_id']:
            raise AnswerUnavailable('Đoạn cần sửa đã thay đổi. Hãy kiểm tra câu đang hiển thị.')
        answer = json.dumps({'request_id': request_id, 'translations': [
            {'id': repair['id'], 'translation': translation},
        ]}, ensure_ascii=False)
        self.accept_answer(answer, state=state, batch=True, output=output)

    def accept_answer(self, answer, *, state, batch, output=None):
        """Return whether all necessary translations are now available."""
        if state not in ('waiting', 'repair') and not (batch and state == 'supplement'):
            raise AnswerUnavailable('Tác vụ chưa sẵn sàng nhận bản dịch.')
        if output is not None and output.exists():
            raise AnswerUnavailable('File đầu ra đã tồn tại.')
        if not isinstance(answer, str):
            raise ValueError('Bản dịch không hợp lệ.')
        checkpoint = self._read('checkpoint.json')
        if state == 'repair':
            repair = self._read('repair.json')
            segment = repair['id']
            value = parse_web_translation(answer, repair['request_id'], {segment})[segment]
            if value == repair['translation']:
                raise ValueError(f'Đoạn {segment} cần một câu đã rút gọn.')
            lines = self._read('translations.json')
            lines[segment - 1] = value
        else:
            ids = set(range(1, len(checkpoint['segments']) + 1))
            accepted = {}
            request_id = self.id
            if state == 'supplement':
                supplement = self._read('supplement.json')
                accepted = {int(key): text for key, text in supplement['accepted'].items()}
                request_id = supplement['request_id']
            accepted.update(parse_web_translation(answer, request_id, ids - accepted.keys(),
                                                  allow_incomplete=batch))
            missing = sorted(ids - accepted.keys())
            if missing:
                request_id = uuid.uuid4().hex
                prompt = web_translation_prompt(request_id, [
                    {'id': index, 'text': checkpoint['segments'][index - 1]['text']} for index in missing
                ])
                self._write('supplement.json', {
                    'request_id': request_id, 'accepted': accepted, 'prompt': prompt,
                    'message': f'Thiếu đoạn {", ".join(map(str, missing))}. Đã lưu các đoạn hợp lệ.',
                })
                return False
            lines = [accepted[index] for index in sorted(ids)]
        if batch:
            if self.render_directory.exists():
                shutil.rmtree(self.render_directory)
        self._write('translations.json', lines)
        if batch:
            self._clear('repair.json', 'supplement.json', 'finish_error.json')
        return True

    @property
    def render_directory(self):
        return self.directory / 'render'

    def load_render(self):
        if not self._has('render/clips.json'):
            return None
        root = self.render_directory
        return [(root / voice, [(root / png, a, b) for png, a, b in cues], start, end)
                for voice, cues, start, end in self._read('render/clips.json')]

    def save_render(self, clips):
        self._write('render/clips.json', [
            (voice.name, [(png.name, a, b) for png, a, b in cues], start, end)
            for voice, cues, start, end in clips
        ])

    def discard_render(self):
        shutil.rmtree(self.render_directory, ignore_errors=True)

    def start_export(self):
        self._clear('progress.json', 'finish_error.json')

    def set_export_progress(self, message):
        self._write('progress.json', message)

    def set_export_error(self, message):
        self._write('finish_error.json', message)

    def has_export_result(self):
        return self._has('completed.json') or self._has('repair.json')

    def has_export_error(self):
        return self._has('finish_error.json')

    def publish(self, candidate, output):
        # Record the candidate identity before the atomic, no-clobber hard link.
        self._write('publication.json', video_signature(candidate))
        os.link(candidate, output)

    def output_published(self, output):
        try:
            return self._has('publication.json') and self._read('publication.json') == video_signature(output)
        except FileNotFoundError:
            return False

    def complete(self, *, batch):
        self._write('completed.json', True)
        if batch:
            self.discard_render()
