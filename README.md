# Dịch video Trung–Việt

CLI nhận một clip tiếng Trung rõ lời (hoặc một thư mục chứa nhiều clip), nhận dạng giọng nói local, dịch sang tiếng Việt, tổng hợp giọng đọc Mai Anh ở nhịp 1,6× và burn phụ đề Việt vào video. Toàn bộ chạy local sau khi đã chuẩn bị model; không gửi video ra ngoài.

Các đoạn được dịch cùng ngữ cảnh và đọc tuần tự; nếu độ trễ một đoạn vượt 1,5 giây hoặc câu cuối không vừa, lệnh dừng và báo khoảng thời gian nguồn thay vì cắt lời hay chồng câu. Giọng Việt được tạo liền từng câu dịch; phần chữ chia riêng thành các lượt tối đa bốn tiếng theo khoảng trắng, ưu tiên ba đến bốn tiếng. Câu có nhiều lượt chữ được chia thời lượng giọng đọc theo tỉ lệ số tiếng mỗi lượt (không nhận dạng lại giọng Việt), nên các lượt hiện nối tiếp mà không cần bước Whisper thứ hai. Bản này cũng dừng nếu lời đọc không vừa video hoặc phụ đề không vừa hai dòng.

Vị trí hiển thị phụ đề Việt là **cố định, do người dùng chọn trước** qua `--subtitle-position` (xem bên dưới) — không còn dò vị trí phụ đề Trung bằng OCR.

## Chuẩn bị

- FFmpeg/ffprobe có `libx264`, `aac`, filter `overlay`, `atempo`, `amix`, `alimiter`; `whisper-cli` của whisper.cpp và model `ggml-large-v3-turbo.bin` tại `.models/whisper/`, hoặc đặt `TTVIDEO_WHISPER_MODEL` tới model đó.
- Ollama chạy trên máy tại `127.0.0.1:11434`, tải sẵn `qwen3:8b`. Lệnh chỉ gửi yêu cầu tới loopback, không tự gọi cloud. Có thể đổi cổng loopback qua `TTVIDEO_OLLAMA_PORT`.
- Python với `vieneu==3.7.1`, NumPy và Pillow. Chuẩn bị sẵn VieNeu-TTS v3 Turbo ONNX CPU FP32 và codec vào cache materialize `.models/hf-voice`, hoặc trỏ `HF_HUB_CACHE` tới cache tương đương. Chi tiết revision và tránh symlink: [mẫu giọng Mai Anh](outputs/voice-tests/mai-anh/README.md). Cần font Arial Bold của macOS hoặc đặt `TTVIDEO_FONT` tới font TrueType hỗ trợ tiếng Việt.

## Chạy một video

```sh
HF_HUB_CACHE="$PWD/.models/hf-voice" .venv-voice/bin/python translate_video.py inputs/clip.mp4 --output outputs/clip-vi.mp4 --subtitle-position 0.85
```

`--subtitle-position` là tỉ lệ 0–1 tính từ đỉnh khung hình xuống mép dưới khối phụ đề Việt (mặc định `0.91`, tức gần đáy khung hình). Vì phụ đề Trung trong video nguồn thường nằm ở vị trí cố định, hãy xem thử một frame có phụ đề Trung, ước lượng tỉ lệ chiều cao của mép trên phụ đề đó, rồi chọn một giá trị hơi thấp hơn (để phụ đề Việt nằm ngay trên, không che chữ Trung). Cùng một giá trị có thể dùng lại cho các video có layout giống nhau.

Không ghi đè file đã tồn tại. Bản ghi từng đoạn nguồn, bản dịch, thời gian phát và nhịp đọc được in ra stdout để đối chiếu. Khi thất bại, file tạm bị xóa và không công bố MP4 thành công. Phụ đề là chữ vàng đậm viết hoa; giọng Mai Anh dùng `atempo=1.6` so với waveform TTS gốc, nền gốc được hạ xuống 18%.

## Chạy hàng loạt theo thư mục

Truyền một thư mục thay vì một file để xử lý toàn bộ video hợp lệ (`.mp4 .mov .mkv .webm .avi .m4v`) bên trong:

```sh
HF_HUB_CACHE="$PWD/.models/hf-voice" .venv-voice/bin/python translate_video.py inputs --output outputs --subtitle-position 0.85
```

Mỗi video trong `inputs/` được xuất thành `outputs/<tên-file>-vi.mp4`. Không bỏ `--output`, mặc định là thư mục `<tên-thư-mục-input>-outputs` cạnh thư mục nguồn. Một video lỗi (hoặc có output trùng đã tồn tại, sẽ bị bỏ qua) không dừng các video còn lại; lệnh in tóm tắt số thành công/lỗi khi xong và trả về mã lỗi khác 0 nếu có video thất bại.

## Kiểm thử tự động

Bộ test thay thế cục bộ cho ba model (ASR/dịch/giọng) ở phần lớn test case; một số test gọi thật VieNeu để kiểm tra end-to-end nếu môi trường giọng đã sẵn sàng, không chứng minh chất lượng inference trên dữ liệu thật:

```sh
.venv-voice/bin/python -m unittest discover -s tests -v
```

Để nghiệm thu, dùng clip tiếng Trung rõ lời một câu 10–20 giây; chạy lệnh trên với model thật, đối chiếu nội dung với bản chuẩn độc lập, nghe giọng so với mẫu Mai Anh 1,6×, xem phụ đề ở vị trí đã chọn, kiểm tra thời lượng/framing và giải mã MP4. Lặp lại khi chặn mạng; ghi lại phiên bản whisper.cpp, digest model Whisper và Qwen, thời gian xử lý và các giới hạn quan sát được.

## Giới hạn thời gian và thử lại

Các tiến trình FFmpeg, FFprobe và Whisper có giới hạn 600 giây mỗi lượt (có thể giảm bằng `TTVIDEO_STAGE_TIMEOUT`, tính bằng giây); khi hết thời gian, cả nhóm tiến trình con được dừng; lỗi mã 75 hoặc hết thời gian được thử tối đa ba lượt, các lỗi tiến trình khác dừng ngay. Dịch Qwen thử tối đa ba lượt mỗi nhóm, sau đó có thể tách nhóm và thử tối đa ba lượt mỗi đoạn; thiếu dịch vụ hoặc model được báo ngay. TTS chạy trong tiến trình riêng có timeout 600 giây mỗi lượt; lỗi tài nguyên tạm thời và giọng rỗng, im lặng hoặc không hữu hạn được thử tối đa ba lượt. Nếu lời đọc không căn vừa, toàn bộ câu được tạo lại tối đa ba lần với cùng nhịp 1,6×; nếu vẫn không vừa thì dừng. Model TTS được nạp lại cho mỗi lượt phụ đề, có thể làm tăng đáng kể thời gian xử lý. Các kiểm tra này không bảo đảm phát hiện lời đọc thừa/lặp hay lỗi ngữ nghĩa. Đầu ra chỉ được công bố sau kiểm tra luồng, codec, kích thước, thời lượng, giải mã và tín hiệu âm thanh; việc tạo tên đích nguyên tử từ chối ghi đè ngay cả khi file xuất hiện trong lúc xử lý.

CLI ghi `PIPELINE_PHASE` và `PIPELINE_TIMING` dạng JSON trên stderr: thời gian thực của preflight, ASR, dịch, TTS/căn thời gian, ghép/kiểm tra và tổng; nếu lỗi có công đoạn dừng cùng thời gian đã chạy.

Nguồn, revision, digest và giấy phép model/codec/giọng đã đối chiếu được ghi tại [docs/model-licenses.md](docs/model-licenses.md). Các digest này ghi nhận môi trường đã thử; CLI chưa bắt buộc pin chúng khi model hoặc cache được cập nhật.

## Lịch sử: định vị phụ đề bằng OCR (đã bỏ)

Bản trước từng dò vị trí phụ đề Trung bằng PaddleOCR để tự đặt phụ đề Việt ngay phía trên, kèm cơ chế đối chiếu OCR để sửa các ký tự ASR nghe không rõ. Người dùng đã quyết định bỏ hẳn hướng này (ngày 2026-11-16) vì phụ đề Trung trong video nguồn thường ở vị trí cố định, không cần cơ chế dò tự động tốn thêm 30-50 giây/video và có thể sai; xem [REQUIREMENTS.md](REQUIREMENTS.md) mục cập nhật 2026-11-16. Các số đo OCR trong lịch sử phát triển (thời gian, RSS, tỉ lệ cache hit...) vẫn còn trong `.scratch/` làm hồ sơ, nhưng không còn mô tả hành vi hiện tại của CLI.
