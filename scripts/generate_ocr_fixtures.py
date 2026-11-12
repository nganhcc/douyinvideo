#!/usr/bin/env python3
"""Generate labelled short OCR fixtures using a local Chinese-speech source."""
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageDraw, ImageFont


def run(*args):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *map(str, args)], check=True)


def main():
    if len(sys.argv) != 3:
        raise SystemExit('Usage: generate_ocr_fixtures.py INPUT_VIDEO OUTPUT_DIRECTORY')
    source, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc', 24)
    image = Image.new('RGBA', (640, 480))
    ImageDraw.Draw(image).text((195, 390), '95分钟电影级别的提示词', font=font, fill='white', stroke_width=1, stroke_fill='black')
    overlay = out / 'subtitle.png'
    image.save(overlay)
    scene = Image.new('RGBA', (640, 480))
    ImageDraw.Draw(scene).text((35, 60), '场景文字', font=font, fill='white', stroke_width=1, stroke_fill='black')
    scene_overlay = out / 'scene.png'
    scene.save(scene_overlay)
    clean = out / 'no-original-subtitle.mp4'
    run('-f', 'lavfi', '-i', 'mandelbrot=size=640x480:rate=10', '-ss', '3', '-t', '2.8', '-i', source,
        '-filter_complex', '[1:a]apad[a]', '-map', '0:v', '-map', '[a]', '-t', '6', '-c:v', 'libx264',
        '-pix_fmt', 'yuv420p', '-c:a', 'aac', clean)
    for name, expression in [('short-original-subtitle.mp4', 'between(t,1.15,1.25)'),
                             ('long-original-subtitle.mp4', 'between(t,0,2.8)')]:
        run('-i', clean, '-loop', '1', '-i', overlay, '-loop', '1', '-i', scene_overlay, '-filter_complex',
            f"[0:v][2:v]overlay[base];[base][1:v]overlay=enable='{expression}'[v]",
            '-map', '[v]', '-map', '0:a', '-t', '6', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'copy', out / name)
    manifest = {'video_size': [640, 480], 'fps': 10, 'seconds': 6,
        'no-original-subtitle.mp4': {'original_subtitles': [], 'scene_text': []},
        'short-original-subtitle.mp4': {'scene_text': [{'text': '场景文字', 'region': [35,60,150,100]}], 'original_subtitles': [{'frame_time': 1.2, 'text': '95分钟电影级别的提示词', 'region': [195, 390, 530, 425]}]},
        'long-original-subtitle.mp4': {'scene_text': [{'text': '场景文字', 'region': [35,60,150,100]}], 'original_subtitles': [{'start': 0, 'end': 2.8, 'text': '95分钟电影级别的提示词', 'region': [195, 390, 530, 425]}]},
        'audio_source': str(source), 'audio_source_range_seconds': [3, 5.8]}
    (out / 'ground-truth.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    main()
