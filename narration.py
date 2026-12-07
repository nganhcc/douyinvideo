"""Fit measured Vietnamese narration to the video timeline."""

from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass, field
import math
from pathlib import Path
import sys


@dataclass(frozen=True)
class NarrationInput:
    text: str
    source_start: float
    source_end: float


@dataclass(frozen=True)
class NarrationClip:
    index: int
    text: str
    voice: Path
    start: float
    duration: float
    speed: float
    source_range: str


@dataclass(frozen=True)
class NarrationAudio:
    directory: Path
    synthesize: Callable[[str, Path, str], None]
    measure: Callable[[Path, Path, float], float]


class ShorterTranslationRequired(RuntimeError):
    def __init__(self, segment_id, target_words, translation):
        super().__init__(f'Cần bản dịch ngắn hơn cho đoạn {segment_id}.')
        self.segment_id = segment_id
        self.target_words = target_words
        self.translation = translation


@dataclass
class _Line:
    index: int
    text: str
    source_start: float
    source_end: float
    speed: float
    baseline: Path = field(init=False)
    voice: Path = field(init=False)
    duration: float = 0
    tempo_attempts: int = 0
    shortened: bool = False

    @property
    def duration_ms(self):
        # Round up for scheduling. Captions use the measured duration.
        return math.ceil(self.duration * 1000 - 1e-6)

    @property
    def source_range(self):
        return f'{self.source_start / 1000:.2f}–{self.source_end / 1000:.2f}s'

    def clip_at(self, start):
        return NarrationClip(self.index, self.text, self.voice, start, self.duration,
                             self.speed, self.source_range)


def _synthesize(audio, line, text, speed, suffix=''):
    baseline = audio.directory / f'baseline-{line.index}{suffix}.wav'
    voice = audio.directory / f'voice-{line.index}{suffix}.wav'
    audio.synthesize(text, baseline, line.source_range)
    return baseline, voice, audio.measure(baseline, voice, speed)


def _earliest_alignment(lines, video_end):
    """Return the shortage and the utterances that can free the missing time."""
    previous_end = 0
    cluster_start = 0
    for index, line in enumerate(lines):
        if previous_end <= line.source_start:
            cluster_start = index
        start = max(line.source_start, previous_end)
        if start > line.source_start + 1500:
            return index, start - line.source_start - 1500, lines[cluster_start:index]
        previous_end = start + line.duration_ms
        if previous_end > video_end:
            return index, previous_end - video_end, lines[cluster_start:index + 1]
    return None


def _preferred_starts(lines, video_end):
    # Reserve time for later speech before adding the usual 200 ms delay.
    latest = [0] * len(lines)
    next_start = video_end
    for index in range(len(lines) - 1, -1, -1):
        line = lines[index]
        next_start = min(next_start - line.duration_ms, line.source_start + 1500)
        latest[index] = next_start
    previous_end = 0
    for line, limit in zip(lines, latest):
        start = max(previous_end, min(line.source_start + 200, limit))
        yield start / 1000
        previous_end = start + line.duration_ms


def align_narration(
    inputs: Iterable[NarrationInput],
    audio: NarrationAudio,
    *,
    duration: float,
    speed: float,
    lock_speed: bool,
    shorten: Callable[[Sequence[str], int, int, int], str | None] | None = None,
) -> Iterator[NarrationClip]:
    """Fit all speech before yielding clips.

    A shortener receives the current translations, the zero-based segment
    index, and the current and target durations in milliseconds. If no
    shortener is supplied, a segment that needs revision raises an error
    with its one-based ID and target word count.
    """
    lines = []
    for index, utterance in enumerate(inputs):
        line = _Line(index, utterance.text, math.ceil(utterance.source_start),
                     math.ceil(utterance.source_end), speed)
        line.baseline, line.voice, line.duration = _synthesize(audio, line, line.text, speed)
        lines.append(line)

    translations = [line.text for line in lines]
    video_end = math.floor(duration * 1000)
    limit = speed if lock_speed else min(2.0, speed * 1.10)
    actions = set()
    while (failure := _earliest_alignment(lines, video_end)) is not None:
        index, shortage, contributors = failure
        candidates = [line for line in contributors if line.speed < limit and line.tempo_attempts < 2]
        if candidates:
            line = max(candidates, key=lambda item: item.duration * (1 - item.speed / limit))
            target = max(1, line.duration_ms - shortage - 2)
            adjusted_speed = min(limit, line.speed * max(1.001, line.duration_ms / target))
            line.tempo_attempts += 1
            voice = audio.directory / f'voice-{line.index}-tempo-{int(line.shortened)}-{line.tempo_attempts}.wav'
            measured = audio.measure(line.baseline, voice, adjusted_speed)
            if measured < line.duration:
                line.voice, line.duration, line.speed = voice, measured, adjusted_speed
            actions.add('điều chỉnh nhịp')
            continue
        candidates = [line for line in contributors if not line.shortened]
        if candidates:
            line = max(candidates, key=lambda item: item.duration)
            word_count = len(line.text.split())
            if shorten is None:
                target_words = max(1, min(word_count - 1,
                                          word_count * (line.duration_ms - shortage) // line.duration_ms))
                raise ShorterTranslationRequired(line.index + 1, target_words, line.text)
            line.shortened = True
            actions.add('rút gọn câu')
            text = shorten(translations, line.index, line.duration_ms, max(0, line.duration_ms - shortage))
            if text is None or len(text.split()) >= word_count:
                continue
            baseline, voice, measured = _synthesize(audio, line, text, speed, '-short')
            if measured < line.duration:
                line.text, line.baseline, line.voice, line.duration = text, baseline, voice, measured
                line.speed, line.tempo_attempts = speed, 0
                translations[line.index] = text
                print(f'Cảnh báo: Đã rút gọn câu {line.source_range} để căn giọng.',
                      file=sys.stderr, flush=True)
            continue
        tried = ', '.join(sorted(actions)) or 'tận dụng khoảng trống'
        raise RuntimeError(f'Không căn được lời thoại {lines[index].source_range}: '
                           f'còn thiếu {shortage / 1000:.3f}s sau khi thử {tried}')
    for line, start in zip(lines, _preferred_starts(lines, video_end)):
        yield line.clip_at(start)


def align_sequentially(
    inputs: Iterable[NarrationInput],
    audio: NarrationAudio,
    *,
    duration: float,
    speed: float,
) -> Iterator[NarrationClip]:
    """Fit each utterance in order with up to three takes at the requested pace."""
    previous_end = 0.0
    for index, utterance in enumerate(inputs):
        line = _Line(index, utterance.text, utterance.source_start, utterance.source_end, speed)
        source_start = line.source_start / 1000
        for _ in range(3):
            line.baseline, line.voice, line.duration = _synthesize(audio, line, line.text, speed)
            latest_start = math.floor((duration - line.duration) * 1000) / 1000
            start = math.ceil(max(source_start, previous_end, min(source_start + .2, latest_start)) * 1000) / 1000
            end = start + line.duration
            if start - source_start <= 1.5 and end <= duration:
                break
        else:
            raise RuntimeError(f'Không căn được lời thoại {line.source_range}: '
                               f'giọng Việt {start:.2f}–{end:.2f}s không vừa sau 3 lượt; không cắt lời')
        yield line.clip_at(start)
        previous_end = end
