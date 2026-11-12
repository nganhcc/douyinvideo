# Nghe thử Mai Anh

Đã tạo local bằng VieNeu-TTS 3.7.1, giọng preset Mai Anh (nữ Bắc, phong cách tin tức), ONNX CPU FP32. Lần tổng hợp thành công chạy với `HF_HUB_OFFLINE=1`.

- `sample.txt`: lời đọc thử tự soạn, không phải bản dịch video đầu vào.
- `mai-anh-original.wav`: âm thanh TTS gốc.
- `mai-anh-1.5x.mp3`, `mai-anh-1.6x.mp3`, `mai-anh-1.7x.mp3`: cùng một bản tổng hợp gốc, chỉ khác hệ số `atempo` của FFmpeg.
- `metadata.json`: phiên bản, thời lượng và thông tin lần chạy.

Các hệ số tốc độ so với giọng TTS gốc, không phải tốc độ đã đo của video tham chiếu. Người dùng ban đầu chọn **1,7×** sau khi nghe thử, sau đó điều chỉnh nhịp mặc định thành **1,6×**. Mục tiêu khi ghép video là giữ khoảng dao động hẹp giữa các câu; chưa chốt khoảng này bằng số.

Tạo lại trên môi trường hiện tại:

```sh
HF_HUB_OFFLINE=1 .venv-voice/bin/python scripts/try_mai_anh.py
```

Môi trường Python riêng tại `.venv-voice`, model tại `.models/hf-voice` (không đưa vào Git). Đã dùng `hf download` tải các file ONNX và materialize các file cần thiết từ cache dùng chung sang cache riêng để tránh lỗi xác thực external-data qua symlink của ONNX Runtime 1.31.1; không sửa cache dùng chung.

Revision backbone: `pnnbao-ump/VieNeu-TTS-v3-Turbo@61b85e3d937fbbacb387714180e8182823512523` (`onnx_update`). Codec: `OpenMOSS-Team/MOSS-Audio-Tokenizer-Nano-ONNX@ceff0d0749bfb3fa2d61149794ec6feef0d1e1ae`.

Cả ba MP3 đã được FFmpeg giải mã thành công và kiểm tra tín hiệu hữu hạn, không im lặng. Đây chưa phải đánh giá độ đúng lời, tự nhiên hoặc dễ hiểu bằng nghe.
