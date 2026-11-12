# 05: Dịch đúng nguồn khi nội dung khó

**What to build:** Người dùng xử lý video có tên riêng, số liệu, thành ngữ, nhiều người nói hoặc lời thoại gốc khác phụ đề gốc mà vẫn nhận được bản Việt nhất quán, tự nhiên và giữ nghĩa. Khi lời nói không rõ, công cụ dùng phụ đề gốc làm bằng chứng hỗ trợ; không thay nội dung bằng chữ trong cảnh hoặc tự bịa lời.

**Blocked by:** 02 — Video nhiều câu đến một phút, không chồng lời; 03 — Đặt phụ đề Việt trên phụ đề gốc.

**Status:** ready-for-agent

- [ ] Cùng lệnh xử lý được bộ clip ngắn có tên riêng, thuật ngữ, số liệu, thành ngữ và nhiều người nói; bản dịch được đối chiếu với nội dung chuẩn thay vì chỉ so khớp một chuỗi dịch duy nhất.
- [ ] Tên riêng, số liệu và thông tin quan trọng được giữ đúng; thuật ngữ và cách xưng hô nhất quán theo ngữ cảnh trong video. Dịch tự nhiên, không tự thêm giải thích hoặc lời bình.
- [ ] Dùng một giọng Mai Anh xuyên suốt dù người nói thay đổi; không thêm clone giọng hoặc đổi giọng theo nhân vật. Giữ nhịp mặc định 1,6× và các ràng buộc căn câu của ticket 02.
- [ ] Khi phụ đề gốc tóm tắt hoặc khác lời nói có thể nghe rõ, bản Việt ưu tiên lời thoại gốc; không ghép thêm các ý chỉ có trong chữ trên hình.
- [ ] Khi lời thoại gốc khó nhận dạng và phụ đề gốc cung cấp bằng chứng phù hợp theo thời gian, dùng đối chiếu để cải thiện bản chép lời/bản dịch; chữ trong cảnh không được dùng thay thế chỉ vì OCR đọc được.
- [ ] Nếu đoạn quan trọng vẫn không đủ căn cứ, trả lỗi chỉ ra đoạn khi xác định được; không coi confidence của model là bảo đảm tuyệt đối hoặc xuất câu phỏng đoán như thông tin chắc chắn. Cơ chế tự thử lại dùng chính sách của ticket 06 sau khi được triển khai.
- [ ] Nội dung nhận dạng từ lời nói/phụ đề là dữ liệu cần dịch; không được biến thành lệnh thực thi, yêu cầu gọi dịch vụ ngoài hoặc chỉ dẫn làm thay đổi mục tiêu dịch.
- [ ] Kiểm chứng qua lệnh với cặp mẫu lời nói rõ/phụ đề khác và lời nói khó/phụ đề hỗ trợ, cùng mẫu chữ trong cảnh không liên quan. Nghe/đọc toàn bộ kết quả để xác nhận đúng nguồn, đủ ý, đúng dấu và không có lời thừa.


## Comments

- Thử một đoạn 20–23 giây từ `inputs/1.mp4`, lấy mẫu hình 2 frame/giây: Whisper large-v3-turbo đọc `有一帮人在那藏着椰子`, trong khi PaddleOCR đọc `有一帮人在那藏着掖着` ở ba frame liên tiếp (điểm khoảng 0,98–0,99). Hai token `椰子` có điểm Whisper khoảng 0,959 và 1,0: điểm cao không chứng minh đúng. Sau khi phân biệt chữ giao diện ở vùng khác, chạy CLI với âm thanh gốc, Whisper thật và kết quả OCR thật được lưu lại trả lỗi bất đồng tại 0–2 giây, không tạo MP4. Chưa tự sửa được sai biệt này, và kiểm tra bảo thủ có thể dừng nhầm khi phụ đề thực sự tóm tắt lời rõ.
- Kiểm thử CLI có adapter giả xác nhận giữ câu nhận dạng rõ khi một ký tự phụ đề khác, sửa một ký tự ASR điểm thấp bằng phụ đề lặp có điểm OCR cao, dừng khi không đủ bằng chứng hoặc bất đồng đáng kể, và giữ chữ cảnh thay đổi ngoài vùng phụ đề. Đây không thay thế bộ clip chuẩn, chạy toàn bộ model, nghe/đọc và nghiệm thu ngữ nghĩa. Chưa đánh dấu các tiêu chí trên là đạt.
- Bổ sung hai fixture tổng hợp trong `tests/fixtures/difficult-speech/` với lời chuẩn `今天给大家推荐一个网站` và ground truth kèm theo. Trên máy này, chạy CLI dùng Whisper large-v3-turbo, PaddleOCR, Qwen3:8b và Mai Anh 1,6×: ở clip có nhiễu, Whisper riêng đọc sai `你的网站` (token `你的` 0,257); sau đối chiếu OCR, CLI ghi nguồn đúng `一个网站` và xuất MP4. Ở clip lời rõ có phụ đề thay `网站` bằng `网店`, CLI giữ `网站` theo Whisper và xuất MP4. Cả hai xuất câu Việt “Hôm nay mình xin giới thiệu một website”. Đây là bằng chứng hẹp trên TTS tổng hợp và chữ dựng, chưa thay thế nghe/đọc toàn bộ kết quả hay kiểm chứng tên riêng, số liệu, thành ngữ và nhiều người nói thật. Test model thật tùy chọn dùng `TTVIDEO_REAL_DIFFICULT_SPEECH=1`.
