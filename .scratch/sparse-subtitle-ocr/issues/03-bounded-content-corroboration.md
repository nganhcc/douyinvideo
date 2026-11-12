# 03: Đối chiếu nội dung có ngân sách và fallback ASR

Status: ready-for-agent

Resolution: completed
Completed: 2026-11-12

**Blocked by:**02.

**What to build:** OCR hỗ trợ đoạn chưa rõ trong trần ba frame bổ sung trên toàn video; khi không đủ bằng chứng giữ ASR và tiếp tục. Xem [kế hoạch](../spec.md).

- [x] Tái dùng mẫu định vị; nhiều đoạn chưa rõ không vượt trần hoặc gây vòng quét lại.
- [x] Sửa ASR chỉ khi đủ căn cứ; thiếu bằng chứng/bất đồng không còn tự làm dừng video.
- [x] Lỗi OCR dùng fallback đã chọn; lỗi bắt buộc khác vẫn báo thật và không công bố file hỏng.
- [x] Cập nhật spec gốc, ticket04/05/06/07 liên quan, README và test CLI để không giữ điều kiện nghiêm ngặt đã bị người dùng thay thế. Không đóng ticket gốc chưa nghiệm thu.

## Comments

-2026-11-12: Chỉ lập kế hoạch, chưa triển khai.


### 2026-11-12 — hoàn tất triển khai, chưa nghiệm thu video thật

- Giữ lịch/ngân sách của01: tái dùng mẫu định vị, tối đa ba mẫu nội dung bổ sung toàn video, một lượt worker/nạp OCR model; mọi mẫu thực dùng được để hỗ trợ nội dung. Hai timestamp OCR thực đồng ý mới có thể sửa ký tự token ASR thấp; không đòi frame khác chứng minh vắng phụ đề. Một mẫu, confidence thiếu/không hữu hạn/không khớp hoặc bất đồng giữ ASR. Token metadata `None`, sai kiểu hoặc chứa phần tử không phải object không làm dừng lời thoại hợp lệ.
- OCR tùy chọn có ranh giới fallback riêng: thiếu runtime/model, worker lỗi/timeout, JSON sai/rỗng/không nhận dạng được ghi nguyên nhân trên stderr và dùng ASR/vị trí mặc định. Lỗi parser sau khi SQLite đã ghi một phần dùng store rỗng riêng, tránh va chạm bảng hoặc tái dùng bằng chứng dở. Không retry/dense scan. Giữ mốc nguồn cũ và vị trí suốt câu của02.
- Timeout mặc định `min(172800,60+30×số mẫu yêu cầu)` giây; giữ override hữu hạn hợp lệ. Ctrl+C vẫn hủy và diệt nhóm tiến trình con; thiếu ASR/Qwen/TTS, bản dịch còn Hán, đầu vào/encode/timing lỗi vẫn báo thật và không công bố file hỏng.
- Đã thay yêu cầu xung đột trong README, spec gốc và ticket03–07; ticket gốc vẫn mở, không đánh dấu tiêu chí nghiệm thu cũ hoàn tất. Giữ chính xác Qwen3:8b và Mai Anh 1,6×; không đổi model, tải model hoặc chạy benchmark thật trong ticket này.
- TDD tại seam duy nhất đã chốt `translate_video.py`: red tái hiện OCR rỗng làm hỏng lệnh; green xuất MP4 và giữ ASR. Red thêm metadata token `[None]`/object gây AttributeError; green giữ ASR. Các fixture CLI bao gồm nhiều đoạn vượt ngân sách, mâu thuẫn, một timestamp/trùng timestamp, hai mẫu thực không có frame vắng chữ, thiếu OCR runtime/model, worker lỗi, JSON lỗi sau parse một phần, timeout/diệt con, và các lỗi bắt buộc cũ.
- Kiểm chứng model thật/hiệu năng/nội dung 49,805 giây và workload300 giây thuộc sparse04; không suy ra chất lượng ASR/dịch từ bộ thay thế.

- Kết quả cuối: `/Users/nganh.cc/ttvideo/.venv-voice/bin/python -m unittest discover -s tests -v` —67 test trong97,662giây,62 đạt/5 opt-in model thật bỏ qua. `git diff --check` đạt. Log `/tmp/ttvideo-sparse03-suite.log`. Bộ kiểm thử mô phỏng không chứng minh nội dung/model thật.
