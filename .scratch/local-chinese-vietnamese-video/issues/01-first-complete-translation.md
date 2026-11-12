# 01: Luồng dịch hoàn chỉnh đầu tiên

**What to build:** Người dùng chạy một lệnh với clip tiếng Trung rõ lời, một câu, khoảng 10–20 giây và không có phụ đề gốc; nhận MP4 có bản dịch, giọng đọc Việt Mai Anh ở nhịp mặc định 1,6× và phụ đề Việt gần đáy. Đây là luồng dùng model thật chạy local từ video đầu vào đến video đầu ra, làm nền cho các trường hợp phức tạp hơn.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] Một lệnh nhận đường dẫn video local và thông báo đường dẫn MP4 khi xử lý thành công, không yêu cầu giao diện hoặc bước sửa thủ công.
- [ ] Demo bằng clip tiếng Trung rõ lời có một câu và khoảng nghỉ đủ để chứa bản dịch; dùng lời thoại gốc làm nguồn. Không dùng transcript hoặc bản dịch viết sẵn thay cho suy luận trong demo.
- [ ] Nhận dạng tiếng Trung và dịch Trung–Việt là hai bước riêng. Cấu hình thử đầu tiên dùng Whisper large-v3-turbo qua whisper.cpp và Qwen3-8B qua Ollama; ghi rõ phiên bản/model thực tế dùng và các giới hạn quan sát được.
- [ ] Tái dùng cấu hình VieNeu-TTS v3 Turbo đã thử thành công: SDK 3.7.1, ONNX CPU FP32, preset Mai Anh. Tốc độ mặc định 1,6× tính từ âm thanh TTS gốc, không tính từ giọng Trung. Không âm thầm thay giọng khi preset không có.
- [ ] Giọng đọc Việt trễ nhẹ khi phù hợp, nổi rõ trên lời thoại gốc được hạ nhỏ; giữ bản âm thanh gốc bên dưới khi chưa tách riêng nhạc và lời. Không clipping hoặc cắt cụt lời Việt.
- [ ] Phụ đề Việt vàng, đậm, viết hoa, có đầy đủ dấu, gần đáy trong lề an toàn, tối đa hai dòng; xuất hiện theo giọng đọc Việt. Bản đầu của ticket này chỉ cần trường hợp một câu không có phụ đề gốc.
- [ ] MP4 giải mã và phát được, giữ framing, nhịp hình và thời lượng gốc trong sai số mã hóa; không tăng tốc hoặc kéo dài hình để ép lời vừa thời gian.
- [ ] Các bước inference dùng tài nguyên trên máy, không gọi dịch vụ ngoài; model có thể được chuẩn bị trước. Dùng file model đã materialize nếu cần tránh lỗi ONNX external-data qua symlink; không sửa cache dùng chung.
- [ ] Kiểm chứng qua đầu vào/đầu ra của chính lệnh: đối chiếu nghĩa với bản chuẩn, nghe giọng so với mẫu Mai Anh 1,6×, xem phụ đề và giải mã MP4. Không coi chỉ việc tạo được file là bằng chứng dịch đúng.

