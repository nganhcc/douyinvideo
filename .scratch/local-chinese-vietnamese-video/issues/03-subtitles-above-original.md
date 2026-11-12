# 03: Đặt phụ đề Việt trên phụ đề gốc

**What to build:** Người dùng chạy lệnh với clip có phụ đề gốc ở vùng cố định và nhận MP4 có phụ đề Việt ngay phía trên, đồng thời giữ nguyên phụ đề gốc và chữ trong cảnh. Chỉ nội dung lời thoại gốc được dịch và đọc.

**Blocked by:** 01 — Luồng dịch hoàn chỉnh đầu tiên.

**Status:** ready-for-agent

- [ ] Demo bằng clip ngắn một câu có phụ đề Trung cố định và chữ Trung khác trên biển hiệu, trang web hoặc sơ đồ; không yêu cầu ticket 02 hoàn tất mới có thể chạy demo này.
- [ ] Định vị vùng phụ đề gốc và đặt phụ đề Việt ngay phía trên với khoảng hở đủ để không che chữ. PaddleOCR là ứng viên thử đầu tiên cho nhận dạng/định vị; ghi cấu hình và bằng chứng đã kiểm chứng thay vì mặc định model đã đạt.
- [ ] Dùng sự xuất hiện theo thời gian và tương quan với lời thoại để phân biệt phụ đề gốc với chữ trong cảnh; không coi mọi chữ ở đáy khung là phụ đề gốc.
- [ ] Lời thoại gốc vẫn quyết định nội dung dịch. Chữ Trung chỉ xuất hiện trong cảnh không được đưa thêm vào giọng đọc Việt hoặc phụ đề Việt.
- [ ] Không xóa, che hoặc thay phụ đề gốc và chữ trong cảnh; giữ nguyên nhịp hình và framing khi ghép bản Việt.
- [ ] Phụ đề Việt giữ phong cách vàng, đậm, viết hoa và hiển thị theo giọng đọc Việt. Có thể lệch nhẹ nội dung so với phụ đề gốc do giọng đọc Việt vào trễ.
- [ ] Trường hợp không có phụ đề gốc tiếp tục dùng vị trí gần đáy như ticket 01; không phụ thuộc việc đọc được một vùng chữ bất kỳ mới xử lý được lời thoại.
- [ ] Kiểm chứng bằng chính lệnh trên mẫu có vùng phụ đề gốc và vùng chữ trong cảnh được đánh dấu chuẩn: xem frame có chữ Việt, đối chiếu bản dịch và nghe để xác nhận không đọc nội dung phụ thêm.
- [ ] Nếu không thể xác định vùng đặt chữ an toàn trên mẫu cần hỗ trợ, báo rõ thất bại thay vì xuất video che phụ đề gốc như một kết quả đạt yêu cầu. Tự thử lại được hoàn thiện ở ticket 06.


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
