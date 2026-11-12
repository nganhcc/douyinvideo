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

