"""Export settings shared by the CLI, Web UI, and saved video tasks."""

from dataclasses import dataclass, replace
from pathlib import Path
import re


PRESET_VOICES = (
    'Minh Đức', 'Phạm Tuyên', 'Thái Sơn', 'Xuân Vĩnh', 'Thanh Bình', 'Trúc Ly',
    'Ngọc Linh', 'Đoan Trang', 'Mai Anh', 'Thục Đoan', 'Minh Triết', 'Thùy Dung',
    'Quang Sơn', 'Ngọc Trân', 'Mỹ Duyên', 'Quỳnh Anh', 'Đức Trí', 'Kim Thanh',
    'Ngọc Huyền', 'Adam', 'Mạnh Dũng', 'Minh Quân', 'Anh Khôi',
)

MANIFEST_OVERRIDES = (
    'subtitle_position', 'voice_speed', 'voice_volume', 'original_volume', 'voice_name',
    'font_scale', 'font_path', 'subtitle_color', 'subtitle_background_color', 'subtitle_background',
)


class InvalidExportSetting(ValueError):
    def __init__(self, field, message):
        super().__init__(message)
        self.field = field


class OutOfRange(InvalidExportSetting):
    pass


def validate_subtitle_style(color, background_color, background):
    for field, value in [('subtitle_color', color), ('subtitle_background_color', background_color)]:
        if not isinstance(value, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', value):
            raise InvalidExportSetting(field, 'Màu phụ đề phải là mã HEX dạng #RRGGBB')
    if not isinstance(background, bool):
        raise InvalidExportSetting('subtitle_background', 'Bật/tắt nền phụ đề phải là boolean')


def _validate_range(field, value, minimum, maximum, message):
    if type(value) not in (int, float) or not minimum <= value <= maximum:
        raise OutOfRange(field, message)


@dataclass(frozen=True)
class ExportSettings:
    subtitle_position: float = .91
    voice_speed: float = 1.5
    voice_volume: float = .75
    original_volume: float = .18
    voice_name: str = 'Mai Anh'
    font_scale: float = 1.0
    font_path: Path | None = None
    subtitle_color: str = '#FFFF00'
    subtitle_background_color: str = '#000000'
    subtitle_background: bool = True
    subtitle_length: str = 'auto'
    lock_voice_speed: bool = False

    def __post_init__(self):
        validate_subtitle_style(self.subtitle_color, self.subtitle_background_color, self.subtitle_background)

    def validate(self, *, minimum_position=0, check_font=True):
        _validate_range('subtitle_position', self.subtitle_position, minimum_position, 1,
                        '--subtitle-position phải lớn hơn 0 và không quá 1')
        if self.subtitle_position == 0:
            raise OutOfRange('subtitle_position', '--subtitle-position phải lớn hơn 0 và không quá 1')
        _validate_range('font_scale', self.font_scale, .5, 2,
                        '--subtitle-font-scale phải trong khoảng 0.5-2.0')
        if check_font and self.font_path is not None and not self.font_path.is_file():
            raise InvalidExportSetting('font_path', 'không tìm thấy --subtitle-font')
        _validate_range('voice_speed', self.voice_speed, .5, 2, '--voice-speed phải trong khoảng 0.5-2.0')
        _validate_range('voice_volume', self.voice_volume, 0, 1, '--voice-volume phải trong khoảng 0-1')
        _validate_range('original_volume', self.original_volume, 0, 1, '--original-volume phải trong khoảng 0-1')
        if self.voice_name not in PRESET_VOICES:
            raise InvalidExportSetting('voice_name', 'Giọng đọc không hợp lệ')

    @property
    def subtitle_max_syllables(self):
        return 4 if self.subtitle_length == '4' else None

    def with_manifest_overrides(self, entry):
        overrides = {field: entry[field] for field in MANIFEST_OVERRIDES if field in entry}
        if overrides.get('font_path') is not None:
            value = overrides['font_path']
            if not isinstance(value, str) or not value:
                raise InvalidExportSetting('font_path', 'Đường dẫn font phải là chuỗi không rỗng')
            overrides['font_path'] = Path(value)
        settings = replace(self, **overrides)
        settings.validate()
        return settings

    def as_saved(self):
        return {**vars(self), 'font_path': str(self.font_path) if self.font_path is not None else None}

    @classmethod
    def from_saved(cls, params):
        saved = dict(params)
        font_path = saved.get('font_path')
        saved['font_path'] = Path(font_path) if font_path else None
        saved.pop('subtitle_max_syllables', None)
        # Old tasks had no length field and used the CLI default.
        saved['subtitle_length'] = '4' if saved.get('subtitle_length') == '4' else 'auto'
        return cls(**saved)

    def cli_args(self):
        args = [
            '--subtitle-position', str(self.subtitle_position),
            '--voice-speed', str(self.voice_speed),
            '--voice-volume', str(self.voice_volume),
            '--original-volume', str(self.original_volume),
            '--voice-name', self.voice_name,
            '--subtitle-font-scale', str(self.font_scale),
            '--subtitle-color', self.subtitle_color,
            '--subtitle-background-color', self.subtitle_background_color,
            '--subtitle-background' if self.subtitle_background else '--no-subtitle-background',
            '--subtitle-length', self.subtitle_length,
        ]
        if self.font_path is not None:
            args.extend(['--subtitle-font', str(self.font_path)])
        if self.lock_voice_speed:
            args.append('--lock-voice-speed')
        return args
