# 04: Đo video thật và nghiệm thu thay đổi

Status: ready-for-agent

**Blocked by:**03.

**What to build:** Thực hiện cổng đo và kiểm chứng ở [kế hoạch](../spec.md), ghi cả thời gian OCR và tổng thời gian.

- [ ] Chạy input thật49,805giây bằng cùng CLI; ghi lịch mẫu, số mẫu thực và ngân sách bổ sung.
- [ ] Báo thời gian từng công đoạn, tổng thời gian và RAM quan sát; phân biệt số đo với dự toán25–65giây OCR/mục tiêu90giây.
- [ ] Kiểm tra MP4 giải mã, thời lượng, tín hiệu âm thanh và ảnh quanh cập nhật vị trí; ghi rõ giới hạn kiểm chứng nội dung/video300giây.
- [ ] Chạy kiểm thử liên quan và review diff; sửa lỗi phát hiện trong phạm vi thay đổi. Không tuyên bố tăng tốc toàn pipeline bằng tỷ lệ giảm số mẫu.

## Comments

-2026-11-12: Chỉ lập kế hoạch, chưa triển khai.
