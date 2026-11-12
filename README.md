# Dịch một clip tiếng Trung

Bản thử dành cho clip rõ lời, một hoặc nhiều câu, không có phụ đề gốc và có đủ khoảng trống cho lời Việt. Các đoạn được dịch cùng ngữ cảnh và đọc tuần tự ở nhịp 1,6×; nếu độ trễ một đoạn vượt 1,5 giây hoặc câu cuối không vừa, lệnh dừng và báo khoảng thời gian nguồn. Chưa kiểm chứng chất lượng toàn luồng bằng model thật; không coi video được tạo là bằng chứng bản dịch chính xác. Bản này dừng nếu lời đọc không vừa video hoặc phụ đề không vừa hai dòng, chưa hỗ trợ chia phụ đề thành nhiều lượt, tự thử lại, hoặc kiểm tra độ tin cậy nhận dạng.

## Chuẩn bị

- FFmpeg/ffprobe có `libx264`, `aac`, filter `overlay`, `atempo`, `amix`, `alimiter`; `whisper-cli` của whisper.cpp và model `ggml-large-v3-turbo.bin` tại `.models/whisper/`, hoặc đặt `TTVIDEO_WHISPER_MODEL` tới model đó.
- Ollama chạy trên máy tại `127.0.0.1:11434`, tải sẵn `qwen3:8b`. Lệnh chỉ gửi yêu cầu tới loopback, không tự gọi cloud. Có thể đổi cổng loopback qua `TTVIDEO_OLLAMA_PORT`.
- Python với `vieneu==3.7.1`, NumPy và Pillow. Chuẩn bị sẵn VieNeu-TTS v3 Turbo ONNX CPU FP32 và codec vào cache materialize `.models/hf-voice`, hoặc trỏ `HF_HUB_CACHE` tới cache tương đương. Chi tiết revision và tránh symlink: [mẫu giọng Mai Anh](outputs/voice-tests/mai-anh/README.md). Cần font Arial Bold của macOS hoặc đặt `TTVIDEO_FONT` tới font TrueType hỗ trợ tiếng Việt.

Sau khi chuẩn bị model, ví dụ ở workspace hiện tại:

```sh
HF_HUB_CACHE="$PWD/.models/hf-voice" .venv-voice/bin/python translate_video.py inputs/clip.mp4 --output outputs/clip-vi.mp4
```

Không ghi đè file đã tồn tại. Chạy với model đã chuẩn bị không yêu cầu kết nối mạng; luồng offline toàn bộ vẫn cần kiểm chứng bằng cách chặn mạng. Bản ghi từng đoạn nguồn, bản dịch, thời gian phát và nhịp đọc được in ra để đối chiếu. Khi thất bại, file tạm bị xóa và không công bố MP4 thành công. Phụ đề là chữ vàng đậm viết hoa, cố định gần đáy; giọng Mai Anh dùng `atempo=1.6` so với waveform TTS gốc, nền gốc được hạ xuống 18%. Chưa có xác nhận nghe về cân bằng âm lượng, chất lượng dịch hay phụ đề trên nhiều tỷ lệ khung hình.

Kiểm thử tự động (thử thành công dùng các bộ thay thế cục bộ cho ba model, không chứng minh chất lượng inference):

```sh
.venv-voice/bin/python -m unittest discover -s tests -v
```

Để nghiệm thu, dùng clip tiếng Trung rõ lời một câu 10–20 giây, không có phụ đề gốc; chạy lệnh trên với model thật, đối chiếu nội dung với bản chuẩn độc lập, nghe giọng so với mẫu Mai Anh 1,6×, xem phụ đề, kiểm tra thời lượng/framing và giải mã MP4. Lặp lại khi chặn mạng; ghi lại phiên bản whisper.cpp, digest model Whisper và Qwen, thời gian xử lý và các giới hạn quan sát được.

## Thử nghiệm định vị phụ đề gốc

Nhánh thử nghiệm dùng PaddleOCR 3.3.3, PaddlePaddle 3.2.2, `PP-OCRv5_server_det` và `PP-OCRv5_server_rec`. Model OCR phải được chuẩn bị trước; đặt hai thư mục model có `inference.json` và `inference.pdiparams` dưới `TTVIDEO_OCR_MODELS`. Có thể dùng Python riêng chứa PaddleOCR bằng `TTVIDEO_OCR_PYTHON`; model TTS vẫn nằm trong Python chạy lệnh chính. Ví dụ với môi trường thử cục bộ:

```sh
TTVIDEO_OCR_PYTHON=/tmp/ttvideo-paddle-env/bin/python \
TTVIDEO_OCR_MODELS=/tmp/ttvideo-paddle-models/official_models \
HF_HUB_CACHE="$PWD/.models/hf-voice" \
.venv-voice/bin/python translate_video.py inputs/clip.mp4 --output outputs/clip-vi.mp4
```

Pipeline lấy bốn khung hình mỗi giây, so chữ OCR với lời Whisper theo thời gian, giữ khoảng cách phía trên vùng được nhận diện và dừng nếu vùng chữ phát hiện được giao với phụ đề Việt. Nó cũng dừng khi phát hiện bản dịch còn chữ Hán. Đây là thử nghiệm, chưa chứng minh nhận diện được mọi phụ đề hoặc chữ trong cảnh: chữ nhỏ, cue ngắn hơn khoảng lấy mẫu và sai số OCR có thể bị bỏ sót. Nếu OCR không phát hiện chữ, CLI chỉ chấp nhận khung hình gần như phẳng màu; video không có phụ đề nhưng hình phức tạp có thể bị từ chối. Không dùng kết quả này làm bảo đảm an toàn cho video bất kỳ; cần bộ mẫu đánh dấu chuẩn, kiểm tra nghe và thử offline trước khi nghiệm thu.
