# 02: Video nhiều câu đến một phút, không chồng lời

**What to build:** Người dùng đưa video tiếng Trung nhiều câu, dài tối đa một phút vào cùng lệnh xử lý và nhận MP4 có bản dịch liền mạch, giọng đọc Việt cùng phụ đề Việt lần lượt xuất hiện. Nhịp đọc giữ gần mẫu Mai Anh 1,7× và kết quả không làm thay đổi thời lượng hay nhịp hình gốc.

**Blocked by:** 01 — Luồng dịch hoàn chỉnh đầu tiên.

**Status:** ready-for-agent

- [ ] Cùng giao diện lệnh xử lý được clip nhiều câu ≤ 60 giây không có phụ đề gốc; kết quả bao gồm tất cả các đoạn lời thoại có thể dùng, theo đúng thứ tự.
- [ ] Dịch theo cụm có ngữ cảnh, giữ liên kết giữa lời thoại gốc, bản dịch, giọng đọc Việt và phụ đề Việt để xác định được đoạn nguồn khi kiểm tra kết quả.
- [ ] Căn câu dựa trên thời lượng âm thanh Việt đã tạo thực tế. Các đoạn giọng đọc Việt không nói chồng nhau, không dồn độ trễ tăng dần đến cuối clip và không bị cắt cụt.
- [ ] Lấy Mai Anh 1,7× làm nhịp mặc định; tận dụng bản dịch gọn nhưng đủ ý và khoảng nghỉ trước khi điều chỉnh tốc độ. Chỉ dao động nhẹ, ghi lại mức điều chỉnh và không tăng tốc đột biến để lách kiểm tra thời lượng.
- [ ] Giọng đọc Việt vào trễ nhẹ khi phù hợp nhưng độ trễ linh hoạt; giữ nhịp tự nhiên và các câu trong phạm vi thời lượng video.
- [ ] Phụ đề Việt hiển thị theo giọng đọc Việt, các lượt nối tiếp không giao nhau; cho phép lượt sau bắt đầu đúng lúc lượt trước kết thúc. Trong ticket này dùng trường hợp vị trí phụ đề gần đáy không đổi.
- [ ] Khi không thể căn một câu mà vẫn giữ ý và nhịp đọc hợp lý, trả lỗi có vị trí liên quan thay vì cắt ý, kéo dài hình, chồng lời hoặc báo thành công. Cơ chế tự thử lại đầy đủ thuộc ticket 06.
- [ ] Kiểm chứng qua lệnh với mẫu nói liên tục, có khoảng nghỉ và có câu Việt dài hơn câu Trung. Đối chiếu đầu/giữa/cuối clip để xác nhận nội dung đủ, phụ đề khớp giọng và thời lượng không bị kéo dài.

