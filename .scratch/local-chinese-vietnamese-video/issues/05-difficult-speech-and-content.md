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

