"""Create local Mai Anh voice samples from one identical synthesis.

Run: HF_HUB_OFFLINE=1 .venv-voice/bin/python scripts/try_mai_anh.py
Requires vieneu==3.7.1 and the ONNX model/codec already in the HF cache.
"""

import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import time

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
# ONNX Runtime 1.31 validates external-data paths after resolving cache symlinks.
# Use a project cache with materialized files, preserving the shared HF cache.
os.environ.setdefault("HF_HUB_CACHE", str(Path(__file__).resolve().parents[1] / ".models" / "hf-voice"))

import numpy as np
from vieneu import Vieneu


TEXT = (
    "Trí tuệ nhân tạo không chỉ cần những mô hình thông minh. "
    "Đằng sau mỗi câu trả lời còn có máy chủ, chip xử lý và nguồn điện vận hành liên tục. "
    "Khi nhu cầu tăng lên, các công ty phải đầu tư thêm vào trung tâm dữ liệu. "
    "Nhưng đầu tư nhiều chưa chắc đã mang lại lợi nhuận. "
    "Điều quan trọng là công nghệ ấy có giải quyết được vấn đề thực tế "
    "và tạo ra giá trị cho người dùng hay không."
)
SPEEDS = (1.5, 1.6, 1.7)
OUT = Path(__file__).resolve().parents[1] / "outputs" / "voice-tests" / "mai-anh"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "sample.txt").write_text(TEXT + "\n", encoding="utf-8")
    np.random.seed(42)
    started = time.perf_counter()
    print("Loading Mai Anh, ONNX CPU, offline…", flush=True)
    tts = Vieneu(mode="v3turbo", backend="onnx", device="cpu", precision="fp32", threads=5)
    voice = tts.get_preset_voice("Mai Anh")  # raises rather than silently using a default voice
    print(f"Voice: Mai Anh — {voice.get('description', '')}", flush=True)
    loaded = time.perf_counter()
    audio = tts.infer(TEXT, voice="Mai Anh", temperature=0.8)
    generated = time.perf_counter()
    if audio.size == 0 or not np.isfinite(audio).all() or np.max(np.abs(audio)) < 1e-5:
        raise RuntimeError("TTS returned empty, non-finite or silent audio")
    baseline = OUT / "mai-anh-original.wav"
    tts.save(audio, baseline)
    samples = []
    for speed in SPEEDS:
        destination = OUT / f"mai-anh-{speed:.1f}x.mp3"
        subprocess.run([
            "ffmpeg", "-v", "error", "-y", "-i", str(baseline),
            "-af", f"atempo={speed}", "-codec:a", "libmp3lame", "-q:a", "2", str(destination),
        ], check=True)
        duration = float(subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(destination),
        ], text=True).strip())
        samples.append({"file": destination.name, "tempo_multiplier": speed, "duration_seconds": duration})
        print(f"Saved {destination.name}: {duration:.2f}s", flush=True)
    metadata = {
        "voice": "Mai Anh", "description": voice.get("description", ""),
        "vieneu_version": importlib.metadata.version("vieneu"),
        "backend": tts.backend, "offline": os.environ["HF_HUB_OFFLINE"],
        "sample_rate": tts.sample_rate, "text": TEXT,
        "original_duration_seconds": len(audio) / tts.sample_rate,
        "load_seconds": loaded - started, "synthesis_seconds": generated - loaded,
        "peak_amplitude": float(np.max(np.abs(audio))),
        "original_sha256": hashlib.sha256(baseline.read_bytes()).hexdigest(),
        "samples": samples,
        "note": "Demo text, not a translation of the input video. All variants share the same synthesized waveform. Tempo is relative to this TTS output, not the reference video's narration. Listener intelligibility is not yet confirmed.",
    }
    (OUT / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(metadata, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
