# 03: Đặt phụ đề Việt trên phụ đề gốc

**What to build:** Người dùng chạy lệnh với clip có phụ đề gốc ở vùng cố định và nhận MP4 có phụ đề Việt ngay phía trên, đồng thời giữ nguyên phụ đề gốc và chữ trong cảnh. Chỉ nội dung lời thoại gốc được dịch và đọc.

**Blocked by:** 01 — Luồng dịch hoàn chỉnh đầu tiên.

**Status:** ready-for-agent

- [ ] Demo bằng clip ngắn một câu có phụ đề Trung cố định và chữ Trung khác trên biển hiệu, trang web hoặc sơ đồ; không yêu cầu ticket 02 hoàn tất mới có thể chạy demo này.
- [ ] Ước lượng vùng phụ đề gốc bằng lịch mẫu thưa và đặt chữ phía trên khi đủ chỗ; chấp nhận che chữ giữa các mẫu. PaddleOCR là ứng viên thử đầu tiên cho nhận dạng/định vị; ghi cấu hình và bằng chứng đã kiểm chứng thay vì mặc định model đã đạt.
- [ ] Dùng sự xuất hiện theo thời gian và tương quan với lời thoại để phân biệt phụ đề gốc với chữ trong cảnh; không coi mọi chữ ở đáy khung là phụ đề gốc.
- [ ] Lời thoại gốc vẫn quyết định nội dung dịch. Chữ Trung chỉ xuất hiện trong cảnh không được đưa thêm vào giọng đọc Việt hoặc phụ đề Việt.
- [ ] Không xóa hoặc thay chữ gốc; chấp nhận phụ đề Việt che chữ gốc/chữ trong cảnh giữa các mẫu. Giữ nguyên nhịp hình và framing khi ghép bản Việt.
- [ ] Phụ đề Việt giữ phong cách vàng, đậm, viết hoa và hiển thị theo giọng đọc Việt. Có thể lệch nhẹ nội dung so với phụ đề gốc do giọng đọc Việt vào trễ.
- [ ] Trường hợp không có phụ đề gốc tiếp tục dùng vị trí gần đáy như ticket 01; không phụ thuộc việc đọc được một vùng chữ bất kỳ mới xử lý được lời thoại.
- [ ] Kiểm chứng bằng chính lệnh trên mẫu có vùng phụ đề gốc và vùng chữ trong cảnh được đánh dấu chuẩn: xem frame có chữ Việt, đối chiếu bản dịch và nghe để xác nhận không đọc nội dung phụ thêm.
- [ ] Không đủ căn cứ định vị thì dùng vị trí gần đáy hoặc mốc hợp lệ cũ; vẫn kiểm tra chữ Việt nằm trong lề khung. Tự thử lại được hoàn thiện ở ticket 06.


## Comments

### 2026-11-12 — thăm dò OCR, chưa đạt nghiệm thu

Thử Tesseract 5.5.3 với model `tessdata_fast/chi_sim.traineddata` (SHA-256 `a5fcb6f0db1e1d6d8522f39db4e848f05984669172e584e8d76b6b3141e1f730`) trên frame tại 5 giây của `inputs/1.mp4` (922×576). Frame có phụ đề gốc gần đáy và nhiều chữ giao diện trong cảnh. Nhận dạng toàn khung không nhận được dòng phụ đề đầy đủ; crop 140 pixel cuối chỉ nhận được mảnh sai `电影级另|的提` cùng nhiều chữ giao diện. Không có tập mẫu đánh dấu chuẩn hay phép đo recall, và frame này không chứng minh kết quả trên các vị trí/phong cách khác.

Có thể tái tạo phép thăm dò với model trên đặt trong `<tessdata>`:

```sh
ffmpeg -ss 5 -i inputs/1.mp4 -frames:v 1 frame.png
ffmpeg -i frame.png -vf crop=922:140:0:436 crop.png
tesseract crop.png stdout -l chi_sim --tessdata-dir <tessdata> --psm 11
```

Không tích hợp kết quả OCR này vào pipeline: chưa có bằng chứng đủ để phân biệt phụ đề gốc với chữ trong cảnh hay xác định an toàn vùng đặt phụ đề Việt. CLI hiện vẫn chỉ dành cho clip không có phụ đề gốc như README mô tả; không dùng CLI hiện tại làm demo ticket này. Cần mẫu ngắn có vùng đánh dấu chuẩn, phương pháp định vị đáng tin cậy, và kiểm thử CLI đầu-cuối với cả hai loại chữ trước khi đánh dấu hoàn tất hoặc mở khóa 04/05.

### 2026-11-12 — thử PaddleOCR và nguyên mẫu CLI

Đã cài riêng PaddleOCR 3.3.3, PaddlePaddle 3.2.2 trên Python 3.11 ARM64; dùng `PP-OCRv5_server_det` và `PP-OCRv5_server_rec`, tắt các bộ chỉnh hướng và làm phẳng tài liệu. SHA-256 `inference.pdiparams`: detector `183146fe9d9910352f68482f623bcbbb9fa7b9e8fa1463b9ad288cef00524d2d`; recognizer `63853f062a5f4089befc16f565a68277618e0da5cb45468b49d11079de0ada77`. Các thư mục cài/model thử nằm ngoài repo tại `/tmp/ttvideo-paddle-env` và `/tmp/ttvideo-paddle-models/official_models`, không sửa môi trường dùng chung.

Trên `inputs/1.mp4`, frame 5 giây được nhận đúng `电影级别的提示词`, hộp `[355,528,565,556]`; Whisper nhận `95分钟电影级别的提示词`. Sáu frame 1, 3, 5, 7, 9, 12 giây cho các dòng thay đổi trong vùng này trong khi nhiều chữ giao diện tĩnh vẫn tồn tại. Đây chưa phải đánh giá recall có ground truth. Lần chạy thật 6 giây đầu đã cho bản dịch lẫn chữ Hán và che một phần chữ giao diện; sau đó đã thêm kiểm tra từ chối cả chữ Hán trong bản dịch và vùng OCR bị che. Trường hợp giao diện bị che được chạy lại và dừng mà không công bố MP4.

Fixture tổng hợp 640×480, dài 6 giây: lời thật cắt giây 3–5,8 từ `inputs/1.mp4`, hình nền có `场景文字` ở trên và `95分钟电影级别的提示词` ở đáy trong 2,8 giây đầu. Chạy model thật cho MP4 dài 6 giây; xem frame tại giây 1 thấy chữ Việt vàng nằm trên dòng gốc, chữ trong cảnh và dòng gốc còn thấy. Whisper in `95分钟电影级别的提示词`, bản dịch là `Từ khóa gợi ý cấp độ phim 95 phút`, không chứa chữ trong cảnh. Fixture, MP4 và frame thử tại `/tmp/ttvideo-ocr/marked.mp4`, `/tmp/ttvideo-ocr/marked-vi.mp4`, `/tmp/ttvideo-ocr/marked-output.png`. Chưa nghe kiểm chứng giọng hoặc so dịch với bản chuẩn độc lập.

Nguyên mẫu lấy mẫu OCR 1 frame/giây nên cue ngắn hoặc OCR bỏ sót có thể không được phát hiện; chữ tĩnh trùng lời thoại được coi là mơ hồ và dừng, nhưng các trường hợp mơ hồ khác chưa được chứng minh an toàn. Chưa kiểm chứng OCR, chất lượng dịch, nghe, offline toàn luồng hoặc tính tổng quát trên bộ mẫu chuẩn. Các test CLI dùng OCR/model thay thế không chứng minh chất lượng model thật. **Ticket chưa hoàn tất; không mở khóa 04/05.**

### 2026-11-12 — chất lượng dịch và giảm các trường hợp OCR mơ hồ

Sau khi tích hợp nhánh nhiều câu, bản dịch trên fixture là `prompt cho phim 95 phút`, mất ý `电影级别`. Test CLI model thật mới trước hết tái hiện lỗi, sau khi bổ sung chỉ dẫn giữ tính chất/mức độ trả bản dịch có `điện ảnh` và `95`. Thử với 4 frame OCR/giây hoàn tất sau 42,6 giây trên fixture; test này chưa thay thế kiểm chứng ngữ nghĩa đa dạng và nghe giọng. Bộ test tự động sau thay đổi: 14 test qua, một test model thật được opt-in và đã chạy riêng thành công.

Đã tăng mẫu OCR lên 4 frame/giây, đệm khoảng cách va chạm tối thiểu 4 pixel hoặc 1,5% chiều cao, và không bỏ qua hộp chữ Hán một ký tự hay vùng ngoài giả định trước khi xét mơ hồ. Nếu OCR không có box nào, chỉ chấp nhận fallback khi mọi frame mẫu gần như phẳng màu; vì vậy clip không phụ đề với hình phức tạp có thể bị từ chối. Với OCR không rỗng, chữ vẫn có thể bị bỏ sót; cue giữa các frame và lỗi OCR không được loại trừ, biên pixel chưa được hiệu chuẩn, và chưa có bằng chứng phủ mọi trường hợp. Không coi thay đổi này là bảo đảm an toàn; ticket vẫn chưa hoàn tất.

### 2026-11-12 — detector mỗi frame và fixture có nhãn

Đã thử detector và nhận dạng trên **mọi frame giải mã** thay vì 4 fps; đối chiếu số frame với timestamp từ ffprobe và dừng nếu không khớp. Giữ cả vùng detector không được nhận dạng; nếu có vùng như vậy thì dừng. Nếu detector không tìm thấy vùng chữ, clip hình không phẳng vẫn có thể tiếp tục. Detector có thể bỏ sót chữ hoặc nhầm cảnh thành chữ; do đó đây không phải chứng minh an toàn tuyệt đối. Chi phí đáng kể: clip 6 giây, 60 frame trên M2 Pro mất khoảng 80–100 giây; chưa đo clip một hoặc năm phút. Tạo ba clip tổng hợp có manifest vùng chữ/timing bằng `scripts/generate_ocr_fixtures.py inputs/1.mp4 /tmp/ttvideo-labelled`.

Bằng chứng theo các tiêu chí ticket:

1. **Demo một câu, hai vùng chữ:** clip tổng hợp 6 giây, lời Trung thật, phụ đề `95分钟电影级别的提示词` ở dưới và chữ cảnh `场景文字` ở trên đã xuất MP4 bằng model thật. Frame giây 1 cho thấy phụ đề Việt ngay trên phụ đề gốc, cả chữ gốc và chữ cảnh vẫn hiện; bản dịch không chứa chữ cảnh. Chưa kiểm chứng bằng nghe.
2. **Định vị:** detector `PP-OCRv5_server_det` và recognizer `PP-OCRv5_server_rec`, cấu hình/digest ghi ở trên; nguyên mẫu dùng vùng phát hiện, thời gian và chuỗi lời Whisper. Có khoảng hở và đệm va chạm. Chưa có bộ đo recall đầy đủ và không thể bảo đảm với mọi phong cách chữ.
3. **Phân biệt theo thời gian và lời thoại:** fixture trên và các test CLI giả lập kiểm tra chữ cảnh tĩnh, chữ khớp lời và chữ thay đổi không khớp. Đây chỉ là các mẫu hạn chế; OCR có thể bỏ sót hoặc làm sai lệch quan hệ.
4. **Nguồn dịch:** transcript fixture là `95分钟电影级别的提示词`, bản dịch có `điện ảnh`, không có `场景文字`; chưa có đối chiếu nghe hay bản chuẩn độc lập trên nội dung đa dạng.
5. **Giữ hình và chữ:** frame đã xem không che hai vùng được đánh dấu; MP4 fixture dài 6 giây, bằng đầu vào. Chưa kiểm chứng mọi frame, codec hoặc cách bố trí khác.
6. **Phong cách/timing:** frame đã xem có chữ vàng, đậm, viết hoa; pipeline dùng timestamp giọng được tạo. Chưa nghe độ đồng bộ trên fixture này.
7. **Không có phụ đề gốc:** clip tổng hợp hình Mandelbrot và video thiên nhiên CC0 [V8.webm](https://commons.wikimedia.org/wiki/File:V8.webm) của BMKME, ghép lời Trung từ video dự án, đều được CLI với model thật xuất MP4. Đây là hai mẫu, không bảo đảm mọi hình phức tạp.
8. **Kiểm chứng bằng lệnh:** có manifest cho fixture tổng hợp và test CLI/model thật opt-in; đã xem frame một giây của clip cue dài. Chưa nghe hoặc đối chiếu độc lập đầy đủ.
9. **Khi không xác định được:** cue 100 ms trên nền phức tạp bị từ chối và không có MP4; test CLI giả lập kiểm tra vùng không nhận dạng và xung đột. Detector có thể không phát hiện chữ, nên vẫn có nguy cơ xuất sai; ticket chưa thể đóng.

Test model thật có manifest với cue 100 ms **và** chữ cảnh cũng đã chạy riêng: từ chối, không công bố MP4 (88,6 giây). Bộ test mặc định: 16 test qua, 4 test model thật bỏ qua nếu chưa cấu hình. Các MP4/frame thử nằm trong `/tmp/ttvideo-labelled-v2` và `/tmp/ttvideo-labelled`; chúng là artifact tạm, không được đưa vào repo.


### 2026-11-12 — chuẩn bị OCR trong workspace

Đã thêm `scripts/setup_ocr.sh`: Python 3.11, các phiên bản khóa tại `requirements-ocr.txt`, model detector revision `ca867c897ecbca8873081573a802ad70d499cb94` và recognizer revision `b26c3587fda8da3c8ec0ce357214b4d661ff1558`. Script tải vào `.models/paddleocr` và xác minh SHA-256 của model, inference graph, cấu hình và YAML; dùng `.venv-ocr`, cache pip/HF/Paddle/XDG riêng trong `.models`. Model chính chủ công bố Apache-2.0. CLI mặc định tìm đúng môi trường và model trong workspace ngay cả khi chạy từ thư mục khác.

Setup đã chạy thành công và chạy lại từ worktree, `pip check` không báo lỗi, cả tám SHA-256 khớp; kiểm tra khi biến `HF_HUB_CACHE` trỏ đến đường dẫn sentinel không tạo hoặc sửa đường dẫn đó. Model thật qua CLI từ thư mục ngoài worktree, không đặt `TTVIDEO_OCR_*`, qua test fixture (133,7 giây); 16 test CLI thông thường qua, các test thật khác mặc định skip. Các phép thử là macOS Apple Silicon/Python 3.11 và có mạng ở bước setup; chưa xác minh môi trường hệ điều hành khác hoặc offline toàn luồng. Thiết lập này không thay đổi các giới hạn chất lượng OCR, chi phí hoặc trạng thái chưa hoàn tất của ticket.

### 2026-11-12 — chạy lại fixture hai vùng bằng model thật

Chạy CLI trên `/tmp/ttvideo-labelled-v2/long-original-subtitle.mp4` với môi trường OCR/model và cache giọng của workspace chính. Đầu ra `/tmp/ttvideo-03-final.mp4` có 60 frame, 640×480 và dài 6,000 giây như đầu vào. Frame giây 1 (`/tmp/ttvideo-03-final.png`) cho thấy chữ Việt vàng, đậm, viết hoa phía trên và có khoảng hở với dòng gốc; `场景文字` vẫn thấy ở phía trên. Transcript nguồn là `95分钟电影级别的提示词`, đầu ra CLI là `95 phút gợi ý cấp độ điện ảnh`, không thêm nội dung chữ cảnh. Đây là cách diễn đạt còn gượng, chỉ phản ánh một câu mẫu, không chứng minh chất lượng dịch tổng quát.

Giải mã âm thanh đầu ra và chạy Whisper với ngôn ngữ Việt cho kết quả `95 phút gợi ý cấp độ điện ảnh`, khớp phụ đề và không có nội dung chữ cảnh. Đây là kiểm tra máy, **không thay thế nghe** để đánh giá phát âm, độ rõ hoặc đồng bộ cảm nhận. Vì chưa nghe kiểm chứng như tiêu chí yêu cầu, chưa đánh dấu ticket hoàn tất. Các giới hạn detector và thời gian xử lý đã ghi ở trên vẫn áp dụng. Bộ test mặc định chạy lại: 16 test qua, 4 test model thật skip; lần chạy model thật này chạy CLI trực tiếp.


### 2026-11-12 — cập nhật chính sách, chưa đóng nghiệm thu

[Thiết kế đã chốt](../approximate-subtitle-placement.md) và [kế hoạch OCR thưa](../../sparse-subtitle-ocr/spec.md) thay điều kiện cũ: không bảo đảm tránh mọi chữ mỗi frame; vị trí giữ suốt câu từ mốc nguồn hợp lệ trước đó, fallback gần đáy/mốc cũ. Nội dung OCR thiếu/bất đồng/confidence không dùng được giữ ASR. Thiếu OCR runtime/model, worker lỗi/timeout hoặc kết quả sai/rỗng/không đọc được ghi log và fallback; không retry OCR/dense scan. Chỉ sửa ký tự chưa rõ khi ít nhất hai timestamp thực đồng ý và đủ confidence, không coi vùng thời gian chưa quan sát là vắng phụ đề. ASR/Qwen/TTS/input/encode vẫn là lỗi thật, Ctrl+C vẫn hủy. Timeout OCR hữu hạn theo số mẫu, giữ override hợp lệ. Các ghi chép dừng do OCR bên trên là bằng chứng lịch sử trước quyết định này. Giữ Qwen3:8b, Mai Anh 1,6×; chưa nghiệm thu chất lượng/model thật/workload 300 giây và không đánh dấu tiêu chí gốc hoàn tất.
