# 04: Phụ đề vừa khung trên các kiểu video

**What to build:** Người dùng nhận video dọc, ngang hoặc vuông với phụ đề Việt vừa khung, ổn định và dễ đọc, kể cả câu dịch dài hoặc phụ đề gốc đổi vùng theo đoạn. Các lượt chữ nối tiếp theo giọng đọc Việt; vị trí ước lượng ổn định suốt câu, chấp nhận che chữ giữa các mẫu.

**Blocked by:** 02 — Video nhiều câu đến một phút, không chồng lời; 03 — Đặt phụ đề Việt trên phụ đề gốc.

**Status:** ready-for-agent

- [ ] Cùng lệnh xử lý tạo MP4 trên bộ mẫu dọc, ngang và vuông; giữ tỷ lệ khung hình và độ phân giải gốc khi phù hợp, không crop hoặc thay nhịp hình chỉ để đặt phụ đề.
- [ ] Chọn cỡ chữ vừa phải theo kích thước khung hình, ghi thông số dùng và giữ cỡ chữ ổn định trong từng video. Không liên tục thu nhỏ font theo câu.
- [ ] Chữ Việt vàng, đậm, viết hoa, hiển thị đúng dấu; mỗi lượt tối đa hai dòng. Đo kích thước sau xuống dòng, gồm cả viền/đổ bóng nếu có, để toàn bộ chữ nằm trong lề an toàn.
- [ ] Câu dài được chia thành các lượt hiện nối tiếp theo các phần tương ứng của giọng đọc Việt; không mất, lặp hoặc đảo nội dung chỉ vì chia lượt.
- [ ] Không có hai lượt phụ đề Việt cùng hiện. Kiểm tra frame trước, tại và sau thời điểm chuyển lượt để phát hiện cả lỗi ở ranh giới thời gian.
- [ ] Theo được phụ đề gốc một/hai dòng hoặc đổi vùng giữa các đoạn; phụ đề Việt giữ mốc ước lượng gần nhất trước đoạn nguồn suốt câu, chỉ cập nhật từ câu sau; chấp nhận che chữ gốc giữa các mẫu.
- [ ] Khi phụ đề gốc tạm biến mất, giữ mốc hợp lệ cũ hoặc gần đáy nếu chưa có mốc; không chuyển vị trí liên tục chỉ vì bộ phát hiện mất dấu trong một frame.
- [ ] Nếu vị trí ước lượng quá cao thì dùng gần đáy; nếu chữ Việt vẫn tràn khung hoặc thời gian không đáp ứng ràng buộc, báo đoạn lỗi thay vì clip chữ, tràn khung hoặc âm thầm giảm quá nhỏ. Chính sách thử lại hoàn chỉnh thuộc ticket 06.
- [ ] Nghiệm thu qua MP4 tạo từ lệnh với mẫu câu dài, đổi vị trí, có/không có phụ đề gốc và ba tỷ lệ khung hình; dùng cả kiểm tra timeline, kích thước chữ và xem frame đầu ra.


## Comments

- Đã thử thay đổi vị trí theo đoạn và kiểm tra vùng pixel thực gồm viền. Test CLI với OCR/ASR/TTS/dịch thay thế kiểm tra MP4 240×320, 320×240, 240×240, hai dòng phụ đề gốc đổi vị trí và frame quanh ranh giới lượt. Giọng và chữ được chia thành cùng các phần trước tổng hợp, thời gian căn theo thời lượng giọng thực. Chưa nghiệm thu ticket: cần mẫu thật đa dạng và nghe ngữ điệu sau khi chia; cần đánh giá sự ổn định vị trí khi OCR dao động giữa các câu. Không đánh dấu tiêu chí hoàn tất khi chưa có bằng chứng.

- Thử model thật trên fixture 6 giây, 640×480 (`inputs/1.mp4` đoạn 3–5,8 giây, ghép chữ Trung và chữ trong cảnh), Whisper large-v3-turbo, Qwen3:8b, Mai Anh 1,6×, PaddleOCR: CLI tạo MP4; frame 1,0 giây cho thấy phụ đề Việt trên phụ đề gốc, chữ trong cảnh còn nguyên. Bản dịch “gợi ý” chưa phản ánh tốt 提示词; chưa coi đây là bằng chứng chất lượng dịch hay xác nhận ngữ điệu.


### 2026-11-12 — cập nhật chính sách, chưa đóng nghiệm thu

[Thiết kế đã chốt](../approximate-subtitle-placement.md) và [kế hoạch OCR thưa](../../sparse-subtitle-ocr/spec.md) thay điều kiện cũ: không bảo đảm tránh mọi chữ mỗi frame; vị trí giữ suốt câu từ mốc nguồn hợp lệ trước đó, fallback gần đáy/mốc cũ. Nội dung OCR thiếu/bất đồng/confidence không dùng được giữ ASR. Thiếu OCR runtime/model, worker lỗi/timeout hoặc kết quả sai/rỗng/không đọc được ghi log và fallback; không retry OCR/dense scan. Chỉ sửa ký tự chưa rõ khi ít nhất hai timestamp thực đồng ý và đủ confidence, không coi vùng thời gian chưa quan sát là vắng phụ đề. ASR/Qwen/TTS/input/encode vẫn là lỗi thật, Ctrl+C vẫn hủy. Timeout OCR hữu hạn theo số mẫu, giữ override hợp lệ. Các ghi chép dừng do OCR bên trên là bằng chứng lịch sử trước quyết định này. Giữ Qwen3:8b, Mai Anh 1,6×; chưa nghiệm thu chất lượng/model thật/workload 300 giây và không đánh dấu tiêu chí gốc hoàn tất.

### 2026-11-13 — phụ đề ngắn, giọng liền câu

Người dùng đã chốt [đặc tả phụ đề gọn](../../compact-vietnamese-subtitles/spec.md): font bằng 50% cỡ cũ, tối đa bốn tiếng theo khoảng trắng mỗi lượt, ưu tiên ba đến bốn tiếng. Giọng đọc giữ liền câu; dùng Whisper nhận dạng lại giọng Việt sau nhịp 1,6× để lấy mốc đổi chữ, chấp nhận tăng thời gian xử lý. Quyết định này thay cách tổng hợp giọng riêng cho từng lượt trong các ghi chép cũ bên trên. Chưa đóng nghiệm thu tổng thể của ticket.
