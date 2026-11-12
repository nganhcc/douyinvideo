#!/usr/bin/env python3
"""Regenerate the small synthetic Chinese speech fixtures on macOS.

Requires the installed Tingting voice, ffmpeg and Pillow. Voice/encoder versions
can change ASR scores, so the checked-in videos are the actual acceptance inputs.
"""
from array import array
from pathlib import Path
import random
import subprocess
import tempfile
import wave

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
SPEECH = '今天给大家推荐一个网站'


def run(*args):
    subprocess.run(args, check=True)


def main():
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        run('say', '-v', 'Tingting', '-r', '170', '-o', str(tmp / 'source.aiff'), SPEECH + '。')
        run('ffmpeg', '-v', 'error', '-y', '-i', str(tmp / 'source.aiff'), '-ar', '16000', '-ac', '1', str(tmp / 'clear.wav'))
        with wave.open(str(tmp / 'clear.wav')) as wav:
            params = wav.getparams()
            samples = array('h', wav.readframes(wav.getnframes()))
        random.seed(20)
        noisy = array('h', (max(-32768, min(32767, int(v + random.gauss(0, 5500)))) for v in samples))
        with wave.open(str(tmp / 'noisy.wav'), 'wb') as wav:
            wav.setparams(params)
            wav.writeframes(noisy.tobytes())
        font = ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc', 21)
        for name, caption, audio in (
            ('noisy-matching-caption', SPEECH, 'noisy.wav'),
            ('clear-different-caption', '今天给大家推荐一个网店', 'clear.wav'),
        ):
            image = Image.new('RGBA', (320, 240))
            ImageDraw.Draw(image).text((160, 190), caption, font=font, anchor='mt', fill='white', stroke_width=1, stroke_fill='black')
            image.save(tmp / 'caption.png')
            run('ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=black:s=320x240:r=2:d=5',
                '-loop', '1', '-framerate', '2', '-i', str(tmp / 'caption.png'), '-i', str(tmp / audio),
                '-filter_complex', "[0:v][1:v]overlay=0:0:enable='between(t,0.5,2.5)'[v];[2:a]apad=whole_dur=5[a]",
                '-map', '[v]', '-map', '[a]', '-t', '5', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                '-c:a', 'aac', str(HERE / f'{name}.mp4'))


if __name__ == '__main__':
    main()
