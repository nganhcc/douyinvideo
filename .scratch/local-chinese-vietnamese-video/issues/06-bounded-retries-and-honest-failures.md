# 06: Tự thử lại và báo lỗi đáng tin cậy

**What to build:** Người dùng có thể tin vào trạng thái thành công hoặc thất bại của lệnh xử lý video. Lỗi phục hồi được được tự thử lại có giới hạn; nếu vẫn không thể xử lý đạt yêu cầu, công cụ báo rõ nguyên nhân và đoạn liên quan thay vì công bố video dở dang như một kết quả hoàn chỉnh.

**Blocked by:** 04 — Phụ đề vừa khung trên các kiểu video; 05 — Dịch đúng nguồn khi nội dung khó.

**Status:** ready-for-agent

- [ ] Lệnh xác định đầu vào thiếu/hỏng, container hoặc codec không giải mã được, thiếu âm thanh có lời thoại có thể dùng và model bắt buộc ASR/Qwen/TTS không sẵn sàng; thông báo nguyên nhân phù hợp và trạng thái lỗi thay vì sinh nội dung giả.
- [ ] Các lỗi có thể phục hồi trong nhận dạng, dịch, tạo giọng, căn câu hoặc ghép video được tự thử lại theo giới hạn được ghi rõ. Không lặp vô hạn hoặc thử lại lỗi đầu vào chắc chắn không thể phục hồi.
- [ ] Một lỗi tạm thời được phục hồi sẽ cho đúng một kết quả cuối được báo thành công; trạng thái thất bại sau khi hết lượt thử giữ được thông tin công đoạn, nguyên nhân và khoảng thời gian liên quan nếu xác định được.
- [ ] OCR chưa đủ căn cứ giữ ASR; TTS trống/lặp/thừa lời được phát hiện, câu không căn vừa nhịp hoặc phụ đề không bố trí an toàn đều không được hợp thức hóa bằng bỏ ý, tăng tốc đột biến, chồng lời hoặc kéo dài hình.
- [ ] Chỉ báo thành công sau khi MP4 cuối đã ghép xong và qua kiểm tra media đầu ra; file tạm hoặc video dở dang không được dùng như đầu ra thành công. Không âm thầm ghi đè file nguồn hoặc đầu ra có sẵn.
- [ ] Một lần chạy lỗi không làm kết quả thành công trước đó bị trình bày như kết quả của lần chạy mới. Báo lỗi không yêu cầu người dùng mở giao diện duyệt/sửa.
- [ ] Nghiệm thu tại ranh giới lệnh với file hỏng, thiếu model, lỗi tạm thời phục hồi được, lỗi kéo dài, đoạn lời không rõ và đoạn không thể căn vừa. Có thể kiểm soát điều kiện lỗi trong môi trường thử; không bổ sung seam công khai riêng cho từng model.
- [ ] Kiểm tra thêm một lần chạy thành công sau các tình huống lỗi để xác nhận tài nguyên/file tạm không làm hỏng lần chạy tiếp theo. Không yêu cầu tự phát hiện được mọi lỗi ngữ nghĩa chỉ bằng kiểm tra tự động.


## Comments

- Triển khai một phần: subprocess có timeout 600 giây/lượt và thử tối đa ba lượt với mã 75 hoặc timeout; bản dịch lỗi cấu trúc có giới hạn và lỗi dịch vụ/model không phục hồi dừng sớm; TTS rỗng/im lặng/không hữu hạn được thử lại. Xuất tên đích nguyên tử không ghi đè; kiểm tra codec, kích thước, thời lượng và giải mã trước khi công bố.
- Chưa nghiệm thu hoàn chỉnh: Chưa phân loại và thử lại lỗi tạm thời của mọi công đoạn hoặc xác định đáng tin cậy lời TTS thừa/lặp. TTS được cô lập với timeout và nạp lại mỗi lượt phụ đề, cần đo chi phí trên máy mục tiêu; âm thanh thành phẩm được kiểm tra clipping/tín hiệu hữu hạn. Cần tiếp tục và kiểm chứng bằng model thật; không đánh dấu các tiêu chí hoàn thành.
- Kiểm chứng model thật: fixture `clear-different-caption.mp4` chạy toàn luồng thành công trong 15,46 giây wall (có tác vụ khác đồng thời). Clip 1 giây, 922×576, 30 fps từ `inputs/1.mp4` không hoàn thành OCR trong ba lượt giới hạn 60 giây, dừng sau 181,83 giây và không công bố output; chưa có bằng chứng hiệu năng cho 60 hoặc 300 giây. Đã sửa timeout dừng cả nhóm tiến trình và báo rõ hết thời gian; test CLI tái hiện tiến trình con giữ pipe.


### 2026-11-12 — cập nhật chính sách, chưa đóng nghiệm thu

[Thiết kế đã chốt](../approximate-subtitle-placement.md) và [kế hoạch OCR thưa](../../sparse-subtitle-ocr/spec.md) thay điều kiện cũ: không bảo đảm tránh mọi chữ mỗi frame; vị trí giữ suốt câu từ mốc nguồn hợp lệ trước đó, fallback gần đáy/mốc cũ. Nội dung OCR thiếu/bất đồng/confidence không dùng được giữ ASR. Thiếu OCR runtime/model, worker lỗi/timeout hoặc kết quả sai/rỗng/không đọc được ghi log và fallback; không retry OCR/dense scan. Chỉ sửa ký tự chưa rõ khi ít nhất hai timestamp thực đồng ý và đủ confidence, không coi vùng thời gian chưa quan sát là vắng phụ đề. ASR/Qwen/TTS/input/encode vẫn là lỗi thật, Ctrl+C vẫn hủy. Timeout OCR hữu hạn theo số mẫu, giữ override hợp lệ. Các ghi chép dừng do OCR bên trên là bằng chứng lịch sử trước quyết định này. Giữ Qwen3:8b, Mai Anh 1,6×; chưa nghiệm thu chất lượng/model thật/workload 300 giây và không đánh dấu tiêu chí gốc hoàn tất.
