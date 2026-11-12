# 01: Lịch mẫu hữu hạn và worker OCR theo mẫu

Status: ready-for-agent

**Blocked by:** Không.

**What to build:** Phần1–2 của [kế hoạch](../spec.md): lập manifest sau ASR, hai mẫu đầu, mốc30giây, gộp mẫu trùng và tối đa ba mẫu nội dung; worker chỉ suy luận các frame đã chọn, nạp model một lần.

- [ ] Có hợp đồng manifest/kết quả phân biệt dữ liệu lấy mẫu với quan sát toàn frame.
- [ ] Giữ timestamp thực, hỗ trợ clip ngắn và mốc trùng; số lượt suy luận hữu hạn.
- [ ] Log số mẫu, profile và giữ timeout/Ctrl+C; không fallback quét dày.
- [ ] Có lát cắt kiểm thử qua CLI; không thêm seam kiểm thử nội bộ chưa thống nhất.

## Comments

-2026-11-12: Chỉ lập kế hoạch, chưa triển khai.
