# 02: Đặt chữ theo vị trí ước lượng

Status: ready-for-agent

Resolution: completed
Completed: 2026-11-12

**Blocked by:**01.

**What to build:** Vị trí phụ đề dùng mẫu gần nhất theo thời gian nguồn và giữ suốt câu, theo [kế hoạch](../spec.md). Không còn yêu cầu chống va chạm mọi chữ trên mọi frame.

- [x] Ứng viên không đủ căn cứ dùng gần đáy; mẫu sau không tốt giữ vị trí cũ.
- [x] Không nhảy vị trí giữa câu hoặc giữa các lượt chữ của cùng câu.
- [x] Giữ chữ trong khung, tối đa hai dòng và câu Việt không chồng về thời gian.
- [x] CLI kiểm chứng intro không phụ đề, đổi vùng và chữ trong cảnh; trường hợp chồng chữ được chấp nhận không bị kiểm thử coi là lỗi.

## Comments

-2026-11-12: Chỉ lập kế hoạch, chưa triển khai.

- 2026-11-12: Vị trí được đánh giá theo từng mẫu thực: chữ Trung khớp lời thoại tại timestamp của mẫu, bố cục phù hợp và độ tin cậy OCR đủ nếu có. Không bắt buộc thấy lặp/đổi chữ; mẫu không đạt không tạo mốc mới. Câu Việt lấy mốc hợp lệ gần nhất không muộn hơn thời điểm bắt đầu câu nguồn, giữ cùng vị trí cho mọi lượt chữ. Trước mốc đầu dùng gần đáy. Chọn fallback cho toàn câu nếu vùng ước lượng không đủ hai dòng; bỏ lỗi va chạm với mọi box nhưng giữ kiểm tra alpha bounds/lề và căn giọng không chồng câu. Không nhân frame OCR thành bằng chứng vắng mặt ở thời điểm chưa quan sát.
- Kiểm chứng CLI red→green: một mẫu đủ căn cứ được dùng; vị trí mới chỉ áp dụng câu kế tiếp, không dùng mẫu tương lai và giữ ổn định qua các lượt chữ; vùng cao không đủ chỗ được chuyển gần đáy. `tests/test_subtitle_cli.py`: 38 ca đạt (53.774s), sau đó hai ca bổ sung về vùng cao và mẫu có cả chữ đáng tin/chữ không nhận dạng được đạt riêng. Các ca intro, đổi vùng, chữ trong cảnh/chồng chữ được chấp nhận, dọc/ngang/vuông, timeout/Ctrl+C và sửa ký tự có bằng chứng vẫn đạt. Hai kiểm thử CLI hiện có về nhiều câu không chồng thời gian và câu dài chia lượt chữ đều đạt; compile và `git diff --check` đạt. Không chạy model thật hoặc benchmark trong ticket này.
- Phạm vi tiếp theo: 03 xử lý fallback ASR khi thiếu/bất đồng bằng chứng, kết quả/worker OCR lỗi hoặc rỗng, thiếu môi trường OCR và cập nhật tài liệu cùng các kỳ vọng kiểm thử còn theo hành vi cũ. Các kỳ vọng lỗi nội dung/worker cũ được giữ nguyên ở checkpoint này; không đóng ticket gốc hoặc nghiệm thu video thật thay cho 04.
