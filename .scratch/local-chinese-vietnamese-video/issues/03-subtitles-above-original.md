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
