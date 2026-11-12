# 04: Phụ đề vừa khung trên các kiểu video

**What to build:** Người dùng nhận video dọc, ngang hoặc vuông với phụ đề Việt vừa khung, ổn định và dễ đọc, kể cả câu dịch dài hoặc phụ đề gốc đổi vùng theo đoạn. Các lượt chữ nối tiếp theo giọng đọc Việt và không che phụ đề gốc.

**Blocked by:** 02 — Video nhiều câu đến một phút, không chồng lời; 03 — Đặt phụ đề Việt trên phụ đề gốc.

**Status:** ready-for-agent

- [ ] Cùng lệnh xử lý tạo MP4 trên bộ mẫu dọc, ngang và vuông; giữ tỷ lệ khung hình và độ phân giải gốc khi phù hợp, không crop hoặc thay nhịp hình chỉ để đặt phụ đề.
- [ ] Chọn cỡ chữ vừa phải theo kích thước khung hình, ghi thông số dùng và giữ cỡ chữ ổn định trong từng video. Không liên tục thu nhỏ font theo câu.
- [ ] Chữ Việt vàng, đậm, viết hoa, hiển thị đúng dấu; mỗi lượt tối đa hai dòng. Đo kích thước sau xuống dòng, gồm cả viền/đổ bóng nếu có, để toàn bộ chữ nằm trong lề an toàn.
- [ ] Câu dài được chia thành các lượt hiện nối tiếp theo các phần tương ứng của giọng đọc Việt; không mất, lặp hoặc đảo nội dung chỉ vì chia lượt.
- [ ] Không có hai lượt phụ đề Việt cùng hiện. Kiểm tra frame trước, tại và sau thời điểm chuyển lượt để phát hiện cả lỗi ở ranh giới thời gian.
- [ ] Theo được phụ đề gốc một/hai dòng hoặc đổi vùng giữa các đoạn; phụ đề Việt nằm ngay phía trên, không che chữ Trung và không rung/nhảy vị trí theo từng frame hay từng câu.
- [ ] Khi phụ đề gốc tạm biến mất, dùng vị trí gần đáy hoặc vị trí ổn định phù hợp của đoạn; không chuyển vị trí liên tục chỉ vì bộ phát hiện mất dấu trong một frame.
- [ ] Nếu không có vị trí hoặc thời gian hiển thị đáp ứng các ràng buộc, báo đoạn lỗi thay vì clip chữ, tràn khung hoặc âm thầm giảm quá nhỏ. Chính sách thử lại hoàn chỉnh thuộc ticket 06.
- [ ] Nghiệm thu qua MP4 tạo từ lệnh với mẫu câu dài, đổi vị trí, có/không có phụ đề gốc và ba tỷ lệ khung hình; dùng cả kiểm tra timeline, kích thước chữ và xem frame đầu ra.

