# 03: Đối chiếu nội dung có ngân sách và fallback ASR

Status: ready-for-agent

**Blocked by:**02.

**What to build:** OCR hỗ trợ đoạn chưa rõ trong trần ba frame bổ sung trên toàn video; khi không đủ bằng chứng giữ ASR và tiếp tục. Xem [kế hoạch](../spec.md).

- [ ] Tái dùng mẫu định vị; nhiều đoạn chưa rõ không vượt trần hoặc gây vòng quét lại.
- [ ] Sửa ASR chỉ khi đủ căn cứ; thiếu bằng chứng/bất đồng không còn tự làm dừng video.
- [ ] Lỗi OCR dùng fallback đã chọn; lỗi bắt buộc khác vẫn báo thật và không công bố file hỏng.
- [ ] Cập nhật spec gốc, ticket04/05/06/07 liên quan, README và test CLI để không giữ điều kiện nghiêm ngặt đã bị người dùng thay thế. Không đóng ticket gốc chưa nghiệm thu.

## Comments

-2026-11-12: Chỉ lập kế hoạch, chưa triển khai.
