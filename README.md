# Dịch một clip tiếng Trung

Bản thử dành cho clip rõ lời, một hoặc nhiều câu và có đủ khoảng trống cho lời Việt; định vị phụ đề gốc vẫn đang thử nghiệm. Các đoạn được dịch cùng ngữ cảnh và đọc tuần tự ở nhịp 1,6×; nếu độ trễ một đoạn vượt 1,5 giây hoặc câu cuối không vừa, lệnh dừng và báo khoảng thời gian nguồn. Chưa kiểm chứng chất lượng toàn luồng bằng model thật; không coi video được tạo là bằng chứng bản dịch chính xác. Bản này dừng nếu lời đọc không vừa video hoặc phụ đề không vừa hai dòng, các lượt phụ đề dài được chia trước khi tổng hợp giọng và dùng thời lượng giọng thực cho từng lượt; ngữ điệu qua ranh giới lượt cần được nghe kiểm chứng; chưa hỗ trợ kiểm tra độ tin cậy nhận dạng.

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

Chuẩn bị một lần trên macOS Apple Silicon với Python 3.11 và mạng để tải gói/model (trong phép thử dùng khoảng 1,4 GB cho môi trường, model và cache):

```sh
./scripts/setup_ocr.sh
```

Đặt `PYTHON_FOR_OCR` tới Python 3.11 nếu `python3.11` không nằm trong `PATH`. Lệnh tạo `.venv-ocr`, cài các phiên bản trong `requirements-ocr.txt`, tải model vào `.models/paddleocr` và kiểm tra SHA-256. Các cache pip, Hugging Face và PaddleOCR của bước này cũng nằm dưới `.models`, không dùng hoặc sửa cache model giọng. Không cần thêm biến OCR khi chạy CLI từ bất kỳ thư mục nào; mặc định CLI dùng `.venv-ocr/bin/python` và `.models/paddleocr` của repo. Có thể chọn môi trường khác bằng `TTVIDEO_OCR_PYTHON` và `TTVIDEO_OCR_MODELS`.

Model chính chủ là [PP-OCRv5_server_det](https://huggingface.co/PaddlePaddle/PP-OCRv5_server_det/tree/ca867c897ecbca8873081573a802ad70d499cb94) revision `ca867c897ecbca8873081573a802ad70d499cb94` và [PP-OCRv5_server_rec](https://huggingface.co/PaddlePaddle/PP-OCRv5_server_rec/tree/b26c3587fda8da3c8ec0ce357214b4d661ff1558) revision `b26c3587fda8da3c8ec0ce357214b4d661ff1558`, giấy phép Apache-2.0. Cấu hình thử dùng PaddleOCR 3.3.3, PaddlePaddle 3.2.2; toàn bộ phiên bản Python được ghi trong `requirements-ocr.txt`. Chạy lại `./scripts/setup_ocr.sh` để xác minh/cập nhật môi trường theo các phiên bản này; không cần xóa cache có sẵn. Sau setup, ví dụ:

```sh
HF_HUB_CACHE="$PWD/.models/hf-voice" .venv-voice/bin/python translate_video.py inputs/clip.mp4 --output outputs/clip-vi.mp4
```

Pipeline chạy detector và nhận dạng trên từng frame video, so chữ OCR với lời Whisper theo thời gian, giữ khoảng cách phía trên vùng được nhận diện và dừng nếu vùng chữ phát hiện được giao với phụ đề Việt hoặc không nhận dạng được. Nếu detector không phát hiện vùng chữ, có thể dùng vị trí gần đáy kể cả trên nền không phẳng. Nó cũng dừng khi bản dịch còn chữ Hán. Đây là thử nghiệm: detector có thể bỏ sót chữ, nên kết quả chưa bảo đảm giữ mọi chữ trong cảnh và phụ đề gốc. Quét mọi frame tốn thời gian; chưa kiểm chứng chi phí trên video dài. Cần bộ mẫu đa dạng hơn, nghe giọng và thử offline trước khi nghiệm thu.


Tạo bộ clip tổng hợp có nhãn (cần Pillow, font STHeiti macOS và `inputs/1.mp4`):

```sh
.venv-voice/bin/python scripts/generate_ocr_fixtures.py inputs/1.mp4 .models/ocr-fixtures
```

Thư mục đầu ra có clip không phụ đề, clip có cue một frame, clip có cue dài và `ground-truth.json`. Dùng thêm `TTVIDEO_REAL_FIXTURES_DIR=.models/ocr-fixtures` cùng các biến model như trên để chạy các test model thật trong `tests/test_real_translation.py`; các test đó tốn nhiều thời gian và mặc định được bỏ qua.

Đối chiếu lời khó nghe hiện chỉ sửa ký tự tiếng Trung thuộc token Whisper có xác suất dưới 0,3 khi phụ đề đã được xác định xuất hiện ít nhất hai thời điểm, OCR đạt từ 0,9 và phần còn lại của câu khớp; các ngưỡng này là lựa chọn bảo thủ, chưa được hiệu chuẩn trên bộ mẫu chuẩn. Nếu token thấp không có phụ đề phù hợp để xác nhận hoặc sửa, lệnh dừng và báo khoảng thời gian thay vì đoán. Điểm model không bảo đảm nội dung đúng; cơ chế hiện chưa xử lý mọi trường hợp nghe khó, khác độ dài hoặc phụ đề diễn đạt lại.
Vị trí phụ đề Việt được chọn theo từng đoạn lời thoại từ vùng phụ đề gốc đã đối chiếu với lời nhận dạng; khi không thấy vùng trong đoạn, dùng quan sát lân cận trong một giây hoặc vị trí gần đáy. Font Arial Bold mặc định có cỡ `max(16, round(0.045 * chiều cao))` pixel; lề ngang 6%, lề trên ít nhất 2%, viền đen 2 pixel và khoảng hở trên phụ đề gốc ít nhất 4 pixel hoặc 1,5% chiều cao. Sau khi vẽ, giới hạn pixel thực gồm viền phải nằm trong vùng an toàn. Các thông số này là cấu hình thử, chưa được nghiệm thu trên ba tỷ lệ. Mỗi lượt dài được tổng hợp riêng và hiển thị trong thời gian của chính đoạn giọng đó; cần nghe kiểm chứng ngữ điệu khi chuyển lượt. Vị trí theo từng đoạn có thể thay đổi giữa các câu khi OCR khác nhau.

Các tiến trình FFmpeg, FFprobe, Whisper và OCR có giới hạn 600 giây mỗi lượt (có thể giảm bằng `TTVIDEO_STAGE_TIMEOUT`, tính bằng giây); khi hết thời gian, cả nhóm tiến trình con được dừng; lỗi mã 75 hoặc hết thời gian được thử tối đa ba lượt, các lỗi tiến trình khác dừng ngay. Dịch Qwen thử tối đa ba lượt mỗi nhóm, sau đó có thể tách nhóm và thử tối đa ba lượt mỗi đoạn; thiếu dịch vụ hoặc model được báo ngay. TTS chạy trong tiến trình riêng có timeout 600 giây mỗi lượt; lỗi tài nguyên tạm thời và giọng rỗng, im lặng hoặc không hữu hạn được thử tối đa ba lượt. Nếu lời đọc không căn vừa, toàn bộ câu được tạo lại tối đa ba lần với cùng nhịp 1,6×; nếu vẫn không vừa thì dừng. Model TTS được nạp lại cho mỗi lượt phụ đề, có thể làm tăng đáng kể thời gian xử lý. Các kiểm tra này không bảo đảm phát hiện lời đọc thừa/lặp hay lỗi ngữ nghĩa. Đầu ra chỉ được công bố sau kiểm tra luồng, codec, kích thước, thời lượng, giải mã và tín hiệu âm thanh; việc tạo tên đích nguyên tử từ chối ghi đè ngay cả khi file xuất hiện trong lúc xử lý.

### Giới hạn thời gian OCR và phạm vi kiểm chứng

OCR quét tất cả frame, nên thời gian tăng theo số frame và nội dung; kết quả OCR và timestamp hiện vẫn được giữ trong bộ nhớ, và bộ ghép mở đầu vào theo từng lượt phụ đề. Chưa có bằng chứng rằng luồng này chạy được video 300 giây trong 32 GB. Không dùng kết quả thử bằng model giả để suy ra khả năng đó.

Giới hạn OCR mặc định là `max(600, thời lượng video × 120)` giây, tối đa 43.200 giây; đặt `TTVIDEO_OCR_TIMEOUT` để chọn giới hạn khác từ lớn hơn 0 đến 43.200 giây. OCR chạy một lượt: khi hết thời gian, lệnh báo lỗi thay vì tự lặp lại một công việc có thể kéo dài nhiều giờ. Đây là giới hạn ngăn treo, không phải dự báo thời gian hoàn tất hay SLA. Các công đoạn khác vẫn dùng `TTVIDEO_STAGE_TIMEOUT` và chính sách thử lại riêng.

Trên máy Apple M2 Pro 32 GB đang thử, model Whisper local có SHA-256 `1fc70f774d38eb169993ac391eea357ef47c88757ef72ee5943879b7e8e2bc69`, Ollama 0.18.2 liệt kê `qwen3:8b` với ID `500a1f067a9f`, FFmpeg 9.0.2; môi trường giọng dùng VieNeu 3.7.1 và ONNX Runtime 1.31.1. ID rút gọn của Ollama không thay thế việc ghi digest đầy đủ khi nghiệm thu. Chưa xác minh đầy đủ giấy phép model thực tế hoặc chặn mạng ngoài trong phép thử toàn luồng. Cần chuẩn bị và kiểm tra các revision nêu ở trên, sau đó chạy clip ≤60 giây và khoảng 300 giây nhiều lời khi thực sự chặn outbound nhưng cho phép localhost; đo tổng bộ nhớ các tiến trình, thời gian, codec, xem các frame ranh giới và nghe/đối chiếu toàn video trước khi tuyên bố hỗ trợ.
