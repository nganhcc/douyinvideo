# Dịch một clip tiếng Trung

Bản thử dành cho clip rõ lời, một hoặc nhiều câu và có đủ khoảng trống cho lời Việt; định vị phụ đề gốc vẫn đang thử nghiệm. Các đoạn được dịch cùng ngữ cảnh và đọc tuần tự ở nhịp 1,6×; nếu độ trễ một đoạn vượt 1,5 giây hoặc câu cuối không vừa, lệnh dừng và báo khoảng thời gian nguồn. Chưa kiểm chứng chất lượng toàn luồng bằng model thật; không coi video được tạo là bằng chứng bản dịch chính xác. Bản này dừng nếu lời đọc không vừa video hoặc phụ đề không vừa hai dòng, các lượt phụ đề dài được chia trước khi tổng hợp giọng và dùng thời lượng giọng thực cho từng lượt; ngữ điệu qua ranh giới lượt cần được nghe kiểm chứng; độ tin cậy nhận dạng chưa được hiệu chuẩn; chỉ dùng token kém chắc chắn để chọn tối đa ba mẫu OCR hỗ trợ và giữ ASR khi chưa đủ bằng chứng.

## Chuẩn bị

- FFmpeg/ffprobe có `libx264`, `aac`, filter `overlay`, `atempo`, `amix`, `alimiter`; `whisper-cli` của whisper.cpp và model `ggml-large-v3-turbo.bin` tại `.models/whisper/`, hoặc đặt `TTVIDEO_WHISPER_MODEL` tới model đó.
- Ollama chạy trên máy tại `127.0.0.1:11434`, tải sẵn `qwen3:8b`. Lệnh chỉ gửi yêu cầu tới loopback, không tự gọi cloud. Có thể đổi cổng loopback qua `TTVIDEO_OLLAMA_PORT`.
- Python với `vieneu==3.7.1`, NumPy và Pillow. Chuẩn bị sẵn VieNeu-TTS v3 Turbo ONNX CPU FP32 và codec vào cache materialize `.models/hf-voice`, hoặc trỏ `HF_HUB_CACHE` tới cache tương đương. Chi tiết revision và tránh symlink: [mẫu giọng Mai Anh](outputs/voice-tests/mai-anh/README.md). Cần font Arial Bold của macOS hoặc đặt `TTVIDEO_FONT` tới font TrueType hỗ trợ tiếng Việt.

Sau khi chuẩn bị model, ví dụ ở workspace hiện tại:

```sh
HF_HUB_CACHE="$PWD/.models/hf-voice" .venv-voice/bin/python translate_video.py inputs/clip.mp4 --output outputs/clip-vi.mp4
```

Không ghi đè file đã tồn tại. Chạy với model đã chuẩn bị không yêu cầu kết nối mạng; luồng offline toàn bộ vẫn cần kiểm chứng bằng cách chặn mạng. Bản ghi từng đoạn nguồn, bản dịch, thời gian phát và nhịp đọc được in ra để đối chiếu. Khi thất bại, file tạm bị xóa và không công bố MP4 thành công. Phụ đề là chữ vàng đậm viết hoa, dùng vị trí ước lượng gần nhất trước đoạn nguồn hoặc gần đáy; giọng Mai Anh dùng `atempo=1.6` so với waveform TTS gốc, nền gốc được hạ xuống 18%. Chưa có xác nhận nghe về cân bằng âm lượng, chất lượng dịch hay phụ đề trên nhiều tỷ lệ khung hình.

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

OCR lấy hai mẫu khoảng 0,5 và 2 giây sau đầu lời thoại, rồi một mẫu mỗi 30 giây; loại trùng theo frame thực. Nội dung chưa chắc chắn tái dùng mẫu hiện có trước khi thêm tối đa ba mẫu cho toàn video. Manifest có phiên bản ghi timestamp/mục đích; worker nạp model một lần và chỉ suy luận các frame đã chọn. Không có vòng mở rộng quét hoặc thử OCR dày khi thiếu bằng chứng. Các timestamp chưa quan sát không chứng minh phụ đề có hay không có.

Vị trí cần chữ Trung, bố cục hợp lý và tương quan với ASR. Câu Việt dùng mốc vị trí gần nhất không muộn hơn đầu đoạn nguồn và giữ cố định qua mọi lượt chữ của câu. Mẫu sau không có vị trí đáng tin giữ mốc cũ; trước mốc đầu hoặc khi vùng quá cao không đủ chỗ thì dùng gần đáy trong lề an toàn. Chấp nhận chồng phụ đề gốc/chữ trong cảnh giữa hai mẫu. Chữ Việt vẫn phải nằm trong khung, tối đa hai dòng và các câu không chồng thời gian. Bản dịch còn chữ Hán vẫn là lỗi thật.


Tạo bộ clip tổng hợp có nhãn (cần Pillow, font STHeiti macOS và `inputs/1.mp4`):

```sh
.venv-voice/bin/python scripts/generate_ocr_fixtures.py inputs/1.mp4 .models/ocr-fixtures
```

Thư mục đầu ra có clip không phụ đề, clip có cue một frame, clip có cue dài và `ground-truth.json`. Dùng thêm `TTVIDEO_REAL_FIXTURES_DIR=.models/ocr-fixtures` cùng các biến model như trên để chạy các test model thật trong `tests/test_real_translation.py`; các test đó tốn nhiều thời gian và mặc định được bỏ qua.

Đối chiếu lời khó nghe hiện chỉ sửa ký tự tiếng Trung thuộc token Whisper có xác suất dưới 0,3 khi phụ đề đã được xác định xuất hiện ít nhất hai thời điểm, OCR đạt từ 0,9 và phần còn lại của câu khớp; các ngưỡng này là lựa chọn bảo thủ, chưa được hiệu chuẩn trên bộ mẫu chuẩn. Chỉ sửa ký tự chưa chắc chắn khi ít nhất hai timestamp OCR thực đồng ý, OCR có confidence hữu hạn từ 0,9 đến 1, vùng khớp lời thoại và các ký tự còn lại đồng ý. Không đủ mẫu, OCR bất đồng hoặc metadata confidence ASR/OCR thiếu/không dùng được thì giữ ASR và tiếp tục; chấp nhận sai theo ASR. Mọi mẫu thực đều có thể hỗ trợ nội dung, kể cả mẫu chỉ mang mục đích định vị. Điểm model không bảo đảm nội dung đúng; cơ chế hiện chưa xử lý mọi trường hợp nghe khó, khác độ dài hoặc phụ đề diễn đạt lại.
Vị trí phụ đề Việt được chọn theo từng đoạn lời thoại từ vùng phụ đề gốc đã đối chiếu với lời nhận dạng; dùng mốc hợp lệ gần nhất ở hoặc trước đầu đoạn nguồn, nếu chưa có thì gần đáy. Font Arial Bold mặc định có cỡ `max(16, round(0.045 * chiều cao))` pixel; lề ngang 6%, lề trên ít nhất 2%, viền đen 2 pixel và khoảng hở trên phụ đề gốc ít nhất 4 pixel hoặc 1,5% chiều cao. Sau khi vẽ, giới hạn pixel thực gồm viền phải nằm trong vùng an toàn. Các thông số này là cấu hình thử, chưa được nghiệm thu trên ba tỷ lệ. Mỗi lượt dài được tổng hợp riêng và hiển thị trong thời gian của chính đoạn giọng đó; cần nghe kiểm chứng ngữ điệu khi chuyển lượt. Vị trí theo từng đoạn có thể thay đổi giữa các câu khi OCR khác nhau.

Các tiến trình FFmpeg, FFprobe và Whisper có giới hạn 600 giây mỗi lượt (có thể giảm bằng `TTVIDEO_STAGE_TIMEOUT`, tính bằng giây); khi hết thời gian, cả nhóm tiến trình con được dừng; lỗi mã 75 hoặc hết thời gian được thử tối đa ba lượt, các lỗi tiến trình khác dừng ngay. Dịch Qwen thử tối đa ba lượt mỗi nhóm, sau đó có thể tách nhóm và thử tối đa ba lượt mỗi đoạn; thiếu dịch vụ hoặc model được báo ngay. TTS chạy trong tiến trình riêng có timeout 600 giây mỗi lượt; lỗi tài nguyên tạm thời và giọng rỗng, im lặng hoặc không hữu hạn được thử tối đa ba lượt. Nếu lời đọc không căn vừa, toàn bộ câu được tạo lại tối đa ba lần với cùng nhịp 1,6×; nếu vẫn không vừa thì dừng. Model TTS được nạp lại cho mỗi lượt phụ đề, có thể làm tăng đáng kể thời gian xử lý. Các kiểm tra này không bảo đảm phát hiện lời đọc thừa/lặp hay lỗi ngữ nghĩa. Đầu ra chỉ được công bố sau kiểm tra luồng, codec, kích thước, thời lượng, giải mã và tín hiệu âm thanh; việc tạo tên đích nguyên tử từ chối ghi đè ngay cả khi file xuất hiện trong lúc xử lý.

### Giới hạn thời gian OCR và phạm vi kiểm chứng

OCR chỉ kiểm tra danh sách mẫu hữu hạn; kết quả/timestamp thực được lập chỉ mục trên đĩa. Bộ ghép vẫn mở đầu vào theo từng lượt phụ đề. Chưa có bằng chứng workload thực 300 giây chạy trong 32 GB.

Timeout OCR mặc định là `min(172800, 60 + 30 × số mẫu yêu cầu)` giây, dành biên nạp model và suy luận mỗi mẫu; `TTVIDEO_OCR_TIMEOUT` nhận giá trị hữu hạn lớn hơn 0 đến 172.800 giây. Đây là giới hạn chống treo, không phải SLA hay mục tiêu đo dưới 90 giây. OCR chạy đúng một lượt. Thiếu môi trường/model OCR, worker lỗi/timeout, JSON sai, mẫu rỗng hoặc không đọc được dùng ASR/vị trí mặc định hay mốc cũ và báo nguyên nhân trên stderr; không tải model hoặc quét lại. Ctrl+C vẫn hủy lệnh và dừng nhóm tiến trình. Thiếu ASR/Qwen/TTS, đầu vào hỏng, căn lời không được hoặc lỗi ghép/kiểm tra MP4 vẫn báo lỗi thật. Các công đoạn bắt buộc giữ chính sách timeout/thử lại riêng.

Trên máy Apple M2 Pro 32 GB đang thử, model Whisper local có SHA-256 `1fc70f774d38eb169993ac391eea357ef47c88757ef72ee5943879b7e8e2bc69`, Ollama 0.18.2 liệt kê `qwen3:8b` với ID `500a1f067a9f`, FFmpeg 9.0.2; môi trường giọng dùng VieNeu 3.7.1 và ONNX Runtime 1.31.1. ID rút gọn của Ollama không thay thế việc ghi digest đầy đủ khi nghiệm thu. Chưa xác minh đầy đủ giấy phép model thực tế hoặc chặn mạng ngoài trong phép thử toàn luồng. Cần chuẩn bị và kiểm tra các revision nêu ở trên, sau đó chạy clip ≤60 giây và khoảng 300 giây nhiều lời khi thực sự chặn outbound nhưng cho phép localhost; đo tổng bộ nhớ các tiến trình, thời gian, codec, xem các frame ranh giới và nghe/đối chiếu toàn video trước khi tuyên bố hỗ trợ.

Thử so sánh OCR thật trên một trích đoạn H.264 922×576, 30 fps, bốn frame (0,133 giây): kết quả từng frame trước và sau thay đổi lưu trữ giống nhau; thời gian lần lượt 38,03 và 38,15 giây, RSS tối đa tiến trình OCR lần lượt 6,88 và 6,88 GB (không tính tổng cây tiến trình). Đây là thử mẫu rất ngắn, không chứng minh độ chính xác OCR, giới hạn bộ nhớ toàn pipeline hay khả năng xử lý video dài.

Với ba frame FFV1 giống hệt nhau (cùng ảnh 922×576), kết quả OCR cho từng timestamp giống lần chạy không cache; thời gian quan sát được là 32,35 giây không cache và 12,37 giây có cache, RSS tối đa tiến trình OCR khoảng 6,08 GB. Có tiến trình khác chạy đồng thời; đây chỉ là đối chiếu nhỏ cho ảnh tĩnh, không dự đoán mức tăng tốc của video chuyển động hoặc bảo đảm OCR luôn xác định trong mọi môi trường.

Lệnh thật với `inputs/1.mp4` (49,805 giây, MP4 H.264/AAC, 922×576, 30 fps) và `TTVIDEO_OCR_TIMEOUT=120` đã dừng ở OCR sau 124,11 giây tổng, không công bố MP4. Khoảng 95 giây sau khi OCR bắt đầu, file tạm có 10 dòng và RSS tiến trình OCR quan sát khoảng 7,1 GB; `/usr/bin/time -l` báo maximum RSS 7,82 GB cho lượt chạy, không phải tổng RAM hay memory pressure của hệ thống. Có các phép thử khác chạy đồng thời, và mạng ngoài không bị chặn. Thử này không phải nghiệm thu offline hay video năm phút.

Để giảm chi phí nhận dạng trên chữ tĩnh, bộ nhớ đệm OCR giữ tối đa 32 MiB và 256 nhóm crop nhận dạng. Chỉ tái dùng khi toàn bộ nhóm crop có cùng thứ tự, kích thước, kiểu và byte, giữ nguyên nhóm suy luận và vẫn chạy detector trên frame mới. Trên ba frame FFV1 khác nhau ở một góc ngoài vùng chữ, dữ liệu OCR từng frame giống bản không cache, có 8 nhóm trúng/28 nhóm mới, thời gian 31,12 giây giảm còn 23,91 giây; trên bốn frame H.264 thật, không có nhóm trúng, 37,61 giây so với 38,03 giây trước đó. Đây là mẫu nhỏ, không chứng minh tốc độ với mọi video hoặc kết quả model luôn xác định.

Các đoạn ASR chỉ được loại trước đối chiếu khi từng mẫu PCM trong toàn khoảng tương ứng đều bằng đúng 0 (với timestamp bằng nhau, kiểm tra thêm 0,5 giây mỗi phía); chỉ cần một mẫu khác 0 thì đoạn được giữ lại, dù rất nhỏ. Quy tắc này xử lý một số ảo giác trong im lặng kỹ thuật số và không khẳng định phát hiện được mọi đoạn im lặng hoặc mọi lời nói.

Phép thử 300 giây ngày 2026-11-12 dùng nền đen tổng hợp 320×240 1 fps và ba lần cùng một câu tiếng Trung rõ ở gần 1, 151 và 271 giây, không có phụ đề gốc. CLI và một daemon Ollama riêng cùng chạy trong macOS `sandbox-exec` chặn kết nối ra ngoài và cho phép localhost; phép thử socket xác nhận kết nối đến `1.1.1.1:80` bị từ chối và localhost kết nối được. Sau khi sửa timestamp ASR bắt đầu trong một đoạn im lặng số dài, lệnh xuất MP4 H.264/AAC dài 300 giây sau 32,42 giây (model/cache đã ấm); `time -l` báo maximum RSS 2,07 GB, không bao gồm tổng bộ nhớ Ollama hay memory pressure hệ thống. FFmpeg giải mã toàn file; các frame quanh ba lượt cho thấy chữ vàng xuất hiện theo thứ tự, ba đoạn âm thanh có tín hiệu và peak 0,45–0,52. Chưa nghe/đọc toàn bộ kết quả, chưa chứng minh chất lượng bản dịch hoặc đồng bộ chính xác với video chuyển động. Mẫu quá thưa và ít frame để đại diện video thực 300 giây 30 fps; chưa có số đo tổng bộ nhớ khi chạy workload đó.

Lượt trước với cùng mẫu, Whisper báo câu cuối bắt đầu ở 258 giây trong khi lời thực bắt đầu khoảng 271 giây. Nếu tiền tố của đoạn ASR dài ít nhất một giây và toàn bộ mẫu PCM ở tiền tố bằng đúng 0, CLI chuyển mốc bắt đầu đến mẫu khác 0 đầu tiên; với bất kỳ tín hiệu khác 0, quy tắc này không xóa tiền tố đó. Đây là kiểm tra bảo thủ cho im lặng kỹ thuật số, không giải quyết mọi timestamp sai.

Chạy lại cùng fixture trên phiên bản có preflight đầy đủ hơn cho kết quả 32,45 giây, `time -l` báo max RSS 2,08 GB; một ảnh chụp `ps` riêng trong giai đoạn dịch ghi RSS runner Ollama khoảng 10,06 GB. Đây không phải phép đo peak đồng thời hay tổng memory pressure, và không thể cộng RSS để suy ra RAM vật lý vì có thể dùng trang nhớ chung. Ollama thử nghiệm đã được dừng sau đó; daemon chính không bị thay đổi.

Nguồn, revision, digest và giấy phép model/codec/giọng đã đối chiếu được ghi tại [docs/model-licenses.md](docs/model-licenses.md). Các digest này ghi nhận môi trường đã thử; CLI chưa bắt buộc pin chúng khi model hoặc cache được cập nhật.


CLI ghi `PIPELINE_PHASE` và `PIPELINE_TIMING` dạng JSON trên stderr: thời gian thực của preflight, ASR, OCR, dịch, TTS/căn thời gian, ghép/kiểm tra và tổng; nếu lỗi có công đoạn dừng cùng thời gian đã chạy. Dòng `OCR manifest` ghi lịch yêu cầu để đối chiếu với timestamp mẫu thực và profile worker. Thời gian OCR riêng không phải tổng thời gian pipeline.

OCR hiển thị số mẫu hoàn tất/tổng mẫu, số mẫu bổ sung, timestamp video và profile trên stderr; trong một lượt suy luận dài có thể phải chờ tới ranh giới frame. Dòng đầu báo đang nạp model. Kết thúc có profile thời gian chờ đọc frame từ FFmpeg (giải mã chạy đồng thời), detector, recognizer, ghi JSONL và số lượt suy luận/cache. Stdout của worker vẫn là JSON; CLI đọc hai pipe đồng thời, chỉ giữ đuôi stderr 64 KiB để báo lỗi và dừng cả nhóm subprocess khi timeout hoặc Ctrl-C.

Recognizer còn có cache từng mẫu sau chuẩn hóa và padding: khóa SHA-256 kèm shape/dtype của toàn tensor mẫu; giữ đúng chiều padding khi chạy các mẫu còn thiếu, rồi ghép lại text/score theo thứ tự cũ. Cache giữ kết quả CTC gọn, không giữ logits; tối đa 4.096 mục và 64 MiB payload, ngoài cache nguyên batch 32 MiB hiện có. Mặc định bật riêng cho PaddleOCR 3.3.3 / PaddleX 3.3.13 / Paddle 3.2.2, recognizer PP-OCRv5_server_rec với CTC không word box; runtime khác tự tắt và báo log. Dùng `TTVIDEO_OCR_TENSOR_CACHE=0 .venv-voice/bin/python translate_video.py inputs/1.mp4` để đối chiếu với đường cũ (hoặc đặt biến đó trước chính lệnh Python đang dùng). Không đổi model, detector chỉ chạy trên các mẫu được chọn; không cache gần đúng hoặc ROI mặc định.

Đối chiếu tuần tự ba frame liên tiếp ở đầu/25s/48s của `inputs/1.mp4`: OCR cache tắt/bật lần lượt 29,49/27,94s, 24,09/16,73s và 26,68/22,74s; JSONL của mỗi cặp giống hệt (text, confidence, vùng, timestamp). Mức tăng quan sát 1,06–1,44×, **chưa đạt mục tiêu 5×**. RSS tối đa tiến trình OCR cache bật khoảng 6,19 GB ở mẫu đầu; đây không phải tổng RAM pipeline. Các mẫu FFV1 giữ pixel RGB nhưng timebase MKV làm tròn timestamp so với MP4 gốc. CPU 1 luồng, 10 luồng và 1 luồng kèm OpenBLAS/OMP 1 không chứng minh được tăng tốc; giữ cấu hình runtime mặc định. Chi tiết đo tại [bằng chứng OCR](.scratch/local-chinese-vietnamese-video/ocr-optimization-evidence.json). Tại thời điểm phép thử cache này, chưa chạy lại toàn video 49,805s, workload thực 300s hoặc nghiệm thu nội dung; không suy ra chất lượng OCR từ việc giống baseline. Cache gần đúng và ROI chưa bật. Lấy mẫu thưa nay theo thiết kế đã chốt; số đo cũ trên mọi frame bên trên chỉ là lịch sử, chưa phải số đo luồng thưa mới. Số đo luồng thưa mới nằm trong báo cáo bên dưới; nội dung toàn bộ và workload video thực 300s vẫn chưa được nghiệm thu.

Thử nghiệm mask foreground gần đúng chỉ trong `/tmp` đã bị loại: ba frame đầu nhanh hơn (19,89s) nhưng sai 49 kết quả text và thay đổi 63 confidence so với baseline, dù vùng không đổi. Không tích hợp heuristic này vào chương trình. Việc tiết kiệm thời gian không thay thế kiểm chứng nội dung.


## Số đo OCR thưa trên video thật

Lượt chạy local `inputs/1.mp4` (49,805 giây, 1.494 frame) đã tạo MP4 thành công trong **145,763 giây**, riêng OCR **49,306 giây** với 6 mẫu (3 định vị, 3 bổ sung). ASR 4,179 giây; dịch Qwen3:8b 32,753 giây; Mai Anh 1,6× và căn thời gian 46,444 giây; phần còn lại là preflight và ghép/kiểm tra. Dùng cùng lệnh hiện tại, không cần thêm tùy chọn để bật lấy mẫu thưa.

[Báo cáo và giới hạn kiểm chứng](.scratch/sparse-subtitle-ocr/validation/2026-11-12-report.md) ghi revision đo, lệnh và đường dẫn kết quả. File được giải mã, kiểm tra tín hiệu âm thanh và ảnh phụ đề; chưa nghe/đối chiếu toàn bộ nội dung. Clip tổng hợp 300 giây/1fps chạy với 11 mẫu chỉ kiểm chứng lịch lấy mẫu, không chứng minh workload thực 5 phút. Không có lượt baseline toàn video hoàn tất để tính tỷ lệ tăng tốc toàn pipeline. [Review](.scratch/sparse-subtitle-ocr/review.md) và bằng chứng sau sửa giải thích vì sao bản sửa giữ ASR khi OCR mâu thuẫn không đổi nội dung video đã đo.
