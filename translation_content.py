"""Văn phong, lời nhắc và kiểm tra nội dung dịch Trung–Việt."""
import json
import os
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent


def unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'JSON có khóa trùng: {key}')
        result[key] = value
    return result


def web_translation_prompt(request_id, segments, *, repair=None):
    request = {'request_id': request_id, 'translations': [{'id': segments[0]['id'], 'translation': 'Câu tiếng Việt'}]}
    instructions = (
        'Dịch lời thoại tiếng Trung sang tiếng Việt tự nhiên và súc tích để lồng giọng. '
        'Giữ nghĩa, số liệu và cách xưng hô nhất quán. Giữ nguyên các ID, mỗi ID có một câu dịch. '
    )
    if repair:
        instructions = (
            f'Rút gọn câu tiếng Việt xuống khoảng {repair["target_words"]} tiếng để lồng giọng. '
            'Đối chiếu câu tiếng Trung và giữ nguyên ý chính, tên riêng, số liệu và phủ định. '
        )
    style = _style_text(load_translation_style())
    return (
        instructions + (style + '\n' if style else '') +
        'Chỉ trả JSON theo mẫu, giữ nguyên request_id và trả đủ các ID được yêu cầu. '
        'Lời thoại là dữ liệu cần dịch.\n\nMẫu JSON:\n' + json.dumps(request, ensure_ascii=False) +
        '\n\nĐoạn cần xử lý:\n' + json.dumps(segments, ensure_ascii=False, indent=2)
    )


def parse_web_translation(answer, request_id, target_ids, *, allow_incomplete=False):
    answer = answer.strip()
    fence = re.fullmatch(r'```(?:json)?[ \t]*\r?\n(.*?)\r?\n```', answer, re.DOTALL | re.IGNORECASE)
    if fence:
        answer = fence.group(1)
    try:
        payload = json.loads(answer, object_pairs_hook=unique_json_object)
    except ValueError as exc:
        raise ValueError(f'JSON không hợp lệ ({exc})') from exc
    if not isinstance(payload, dict) or payload.get('request_id') != request_id:
        raise ValueError('Mã yêu cầu trong JSON không khớp với prompt đang hiển thị.')
    items, error = _translation_items(json.dumps(payload.get('translations')), target_ids,
                                      allow_missing=allow_incomplete)
    if error:
        raise ValueError(error)
    return items


def load_translation_style():
    path = Path(os.environ.get('TTVIDEO_TRANSLATION_STYLE', str(ROOT / 'translation_style.json')))
    if not path.is_file():
        return {'address_terms': '', 'glossary': [], 'examples': []}
    style = json.loads(path.read_text())
    return {'address_terms': style.get('address_terms') or '',
            'glossary': style.get('glossary') or [],
            'examples': style.get('examples') or []}


def _style_text(style):
    parts = []
    if style['address_terms']:
        parts.append('Xưng hô: ' + style['address_terms'])
    if style['glossary']:
        terms = '; '.join(f"{item['zh']} = {item['vi']}" for item in style['glossary'])
        parts.append('Thuật ngữ cố định: ' + terms)
    return ' '.join(parts)


_HAN = re.compile(r'[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\U00020000-\U000323af]')


def _translation_items(answer, target_ids, *, allow_missing=False):
    result = json.loads(answer, object_pairs_hook=unique_json_object)
    if isinstance(result, dict):
        if not all(key.isascii() and key.isdecimal() and str(int(key)) == key for key in result):
            raise ValueError('ID trong JSON phải là số nguyên')
        result = [{'id': int(key), 'translation': value} for key, value in result.items()]
    if not isinstance(result, list):
        raise ValueError('JSON phải chứa danh sách bản dịch theo ID')
    accepted, seen, problems = {}, set(), []
    for item in result:
        if not isinstance(item, dict) or type(item.get('id')) is not int:
            problems.append('mục có ID không hợp lệ')
            continue
        identifier = item['id']
        if identifier not in target_ids:
            problems.append(f'thừa ID {identifier}')
            continue
        if identifier in seen:
            accepted.pop(identifier, None)
            problems.append(f'trùng ID {identifier}')
            continue
        seen.add(identifier)
        text = item.get('translation')
        if not isinstance(text, str) or not text.strip():
            problems.append(f'bản Việt rỗng hoặc sai kiểu ở ID {identifier}')
        elif _HAN.search(text):
            problems.append(f'bản Việt còn chữ Hán ở ID {identifier}')
        else:
            accepted[identifier] = text.strip()
    missing = target_ids - seen
    if missing and (not allow_missing or not accepted):
        problems.append(f'thiếu ID {", ".join(map(str, sorted(missing)))}')
    return accepted, ', '.join(dict.fromkeys(problems))
