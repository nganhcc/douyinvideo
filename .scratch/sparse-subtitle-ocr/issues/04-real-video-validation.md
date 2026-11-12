# 04: Đo video thật và nghiệm thu thay đổi

Status: ready-for-agent

Resolution: completed
Completed: 2026-11-12

**Blocked by:**03.

**What to build:** Thực hiện cổng đo và kiểm chứng ở [kế hoạch](../spec.md), ghi cả thời gian OCR và tổng thời gian.

- [x] Chạy input thật49,805giây bằng cùng CLI; ghi lịch mẫu, số mẫu thực và ngân sách bổ sung.
- [x] Báo thời gian từng công đoạn, tổng thời gian và RAM quan sát; phân biệt số đo với dự toán25–65giây OCR/mục tiêu90giây.
- [x] Kiểm tra MP4 giải mã, thời lượng, tín hiệu âm thanh và ảnh quanh cập nhật vị trí; ghi rõ giới hạn kiểm chứng nội dung/video300giây.
- [x] Chạy kiểm thử liên quan và review diff; sửa lỗi phát hiện trong phạm vi thay đổi. Không tuyên bố tăng tốc toàn pipeline bằng tỷ lệ giảm số mẫu.

## Comments

-2026-11-12: Chỉ lập kế hoạch, chưa triển khai.

-2026-11-12: Đã chạy model local thật trên input49,805s và fixture tổng hợp300s; OCR49,306s/tổng145,763s trên input thật,6/6mẫu và3/3bổ sung. [Báo cáo](../validation/2026-11-12-report.md), [evidence JSON](../validation/2026-11-12-evidence.json). 23kiểm thử tập trung đạt. Chưa nghiệm thu toàn bộ nội dung hoặc workload300s30fps thực; không đóng ticket07 cũ. Các checkbox ghi phần thực hiện; Status giữ ready-for-agent tới review integration cuối.

## Hoàn tất integration

- 2026-11-12: Bốn ticket triển khai đã tích hợp; review hai trục hoàn tất, finding P2 sửa tại `01fc98e` và reviewer xác minh lại. Xem [review](../review.md).
- Kiểm chứng video thật: 6 mẫu OCR, 49,306 giây OCR và 145,763 giây toàn luồng; file giải mã được, ảnh/âm thanh được kiểm tra theo báo cáo. Không thay Qwen3:8b hoặc Mai Anh 1,6×. Giới hạn kiểm chứng nội dung và video thực 300 giây vẫn được giữ; không đóng các ticket gốc.
