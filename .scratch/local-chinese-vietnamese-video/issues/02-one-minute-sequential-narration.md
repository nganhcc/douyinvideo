# 02: Video nhiều câu đến một phút, không chồng lời

**What to build:** Người dùng đưa video tiếng Trung nhiều câu, dài tối đa một phút vào cùng lệnh xử lý và nhận MP4 có bản dịch liền mạch, giọng đọc Việt cùng phụ đề Việt lần lượt xuất hiện. Nhịp đọc giữ gần mẫu Mai Anh 1,6× và kết quả không làm thay đổi thời lượng hay nhịp hình gốc.

**Blocked by:** 01 — Luồng dịch hoàn chỉnh đầu tiên.

**Status:** ready-for-agent

- [ ] Cùng giao diện lệnh xử lý được clip nhiều câu ≤ 60 giây không có phụ đề gốc; kết quả bao gồm tất cả các đoạn lời thoại có thể dùng, theo đúng thứ tự.
- [ ] Dịch theo cụm có ngữ cảnh, giữ liên kết giữa lời thoại gốc, bản dịch, giọng đọc Việt và phụ đề Việt để xác định được đoạn nguồn khi kiểm tra kết quả.
- [ ] Căn câu dựa trên thời lượng âm thanh Việt đã tạo thực tế. Các đoạn giọng đọc Việt không nói chồng nhau, không dồn độ trễ tăng dần đến cuối clip và không bị cắt cụt.
- [ ] Lấy Mai Anh 1,6× làm nhịp mặc định; tận dụng bản dịch gọn nhưng đủ ý và khoảng nghỉ trước khi điều chỉnh tốc độ. Chỉ dao động nhẹ, ghi lại mức điều chỉnh và không tăng tốc đột biến để lách kiểm tra thời lượng.
- [ ] Giọng đọc Việt vào trễ nhẹ khi phù hợp nhưng độ trễ linh hoạt; giữ nhịp tự nhiên và các câu trong phạm vi thời lượng video.
- [ ] Phụ đề Việt hiển thị theo giọng đọc Việt, các lượt nối tiếp không giao nhau; cho phép lượt sau bắt đầu đúng lúc lượt trước kết thúc. Trong ticket này dùng trường hợp vị trí phụ đề gần đáy không đổi.
- [ ] Khi không thể căn một câu mà vẫn giữ ý và nhịp đọc hợp lý, trả lỗi có vị trí liên quan thay vì cắt ý, kéo dài hình, chồng lời hoặc báo thành công. Cơ chế tự thử lại đầy đủ thuộc ticket 06.
- [ ] Kiểm chứng qua lệnh với mẫu nói liên tục, có khoảng nghỉ và có câu Việt dài hơn câu Trung. Đối chiếu đầu/giữa/cuối clip để xác nhận nội dung đủ, phụ đề khớp giọng và thời lượng không bị kéo dài.


## Comments

### 2026-11-12 — kiểm chứng model local, chưa nghiệm thu hoàn chỉnh

- Chạy CLI với Whisper large-v3-turbo, Qwen3:8b qua Ollama loopback và VieNeu 3.7.1/Mai Anh ONNX CPU, `atempo=1.6`. Hai câu tiếng Trung tổng hợp là `今天天气很好，我们一起去公园散步吧。` và `明天我会带着朋友一起去喝茶。`; đây là mẫu tổng hợp, không đại diện lời nói tự nhiên hoặc nhiều người nói.
- Mẫu có khoảng nghỉ `/tmp/ttvideo-two.mp4` dài 30 giây: nguồn 0,80–4,96 và 14,62–17,96 giây; bản Việt lần lượt 1,00–3,40 và 14,82–16,47 giây. Bản dịch tương ứng “Hôm nay thời tiết rất đẹp, chúng ta cùng đi dạo ở công viên đi nào.” và “Ngày mai tôi sẽ mang theo bạn bè đi uống trà.” Có đủ hai ý, dù “mang theo bạn bè” chưa thật tự nhiên. Đầu ra `/tmp/ttvideo-two-vi.mp4` giải mã thành công, 640×360 và 30,000 giây như đầu vào; hai frame 2,00 và 15,50 giây hiển thị đúng hai câu, vàng, tối đa hai dòng. Audio giải mã có giá trị hữu hạn, đỉnh 0,515.
- Ghép liên tiếp hai file giọng nguồn rồi thêm im lặng thành `/tmp/ttvideo-continuous.mp4` dài 14 giây: nguồn 0,00–3,92 và 4,02–6,94; Việt 0,20–2,60 và 4,22–5,87. MP4 giải mã được, 640×360, dài 14,000 giây, audio hữu hạn và đỉnh 0,523.
- Tăng tốc âm thanh nguồn mẫu liên tiếp 1,8× rồi đệm thành 10 giây (`/tmp/ttvideo-fast.mp4`): nguồn 0,00–2,18 và 2,18–3,86; Việt 0,20–2,56 và 2,56–4,26. Đầu ra `/tmp/ttvideo-fast-vi.mp4` giải mã được và giữ 10,000 giây. Hai frame tại 2,52 và 2,60 giây lần lượt chỉ hiện câu đầu và câu sau. Đây là tình huống lời Việt dài hơn thời gian câu Trung và các đoạn Việt nối nhau theo log; chưa chứng minh mọi tình huống không chồng hoặc không lệch tích lũy.
- Cắt mẫu nhanh còn 4,2 giây (`/tmp/ttvideo-tight.mp4`): CLI trả mã 1, báo nguồn 2,18–3,86 giây và giọng Việt 2,75–4,41 giây không vừa; không tạo MP4 đích. TTS có tính ngẫu nhiên nên thời lượng khác lần chạy trên.
- Các đường dẫn `/tmp` là hiện vật tạm trên máy kiểm chứng, không phải fixture lưu trong repo. Chưa nghe trực tiếp để xác nhận rõ lời, chất lượng nhịp và không cắt âm cuối; chưa đối chiếu đầu/giữa/cuối của video nhiều câu tự nhiên gần 60 giây, hoặc kiểm chứng offline bằng chặn mạng. Chưa có bằng chứng cho mọi tiêu chí; giữ trạng thái và checklist hiện tại.

### 2026-11-12 — điều chỉnh độ trễ cuối video

- CLI ưu tiên trễ 0,2 giây, nhưng giảm độ trễ khi câu cuối vẫn vừa ở nhịp 1,6×; giữ thứ tự, đo thời lượng từ audio đã tạo và không cắt lời. Thời điểm phát được làm tròn lên mili giây để khớp `adelay` và không chồng đoạn trước. Giới hạn trễ 1,5 giây vẫn là heuristic hiện tại, chưa được chứng minh là phù hợp mọi trường hợp.
- Test qua CLI dùng model thay thế, ba đoạn và video 6,3 giây: đoạn cuối dài khoảng 1,25 giây bắt đầu ở 5 giây thay vì trễ tới 5,2 giây; kiểm tra âm thanh gần cuối và thời lượng đầu ra. Trước sửa lệnh báo không vừa; sau sửa test thành công. Bộ kiểm thử: 20 test, 4 test model thật bỏ qua vì chưa bật fixture.
- Bằng chứng này không thay thế việc nghe và đối chiếu clip nhiều câu tự nhiên, không chứng minh chất lượng model hay nghiệm thu đầy đủ ticket. Giữ checklist chưa hoàn thành.

### 2026-11-12 — mẫu lời nói tự nhiên 49,8 giây

- Tạo `/tmp/ttvideo-natural-50.mp4` bằng âm thanh từ `inputs/1.mp4` và nền đen 640×360, 1 fps, dài 49,805 giây. Mẫu kiểm chứng này không có phụ đề gốc hoặc chữ trong cảnh; chỉ âm thanh là nội dung tự nhiên, không kiểm chứng framing của hình gốc.
- Chạy CLI với Whisper large-v3-turbo, Qwen3:8b local, VieNeu 3.7.1 và PaddleOCR local từ môi trường của repo chính. Whisper nhận 41 đoạn; lệnh dừng tại dịch với lỗi “Dịch không trả đủ bản Việt tương ứng các đoạn lời thoại”, không xuất MP4. Các bước TTS, OCR và ghép không được thực thi trong lần này.
- Phép gọi chẩn đoán Qwen riêng với toàn bộ 41 đoạn và prompt tương tự trả 39 phần tử, gộp một số đoạn thay vì giữ liên kết một-một. Ví dụ bản dịch có “một nhóm người đang giấu mình trong một cái dừa”, cho thấy chất lượng nghĩa cũng chưa đạt; không suy ra nội dung chính xác chỉ từ ASR hay chuỗi dịch này. Không có bằng chứng đầu/giữa/cuối của đầu ra hoặc chất lượng nghe, và ticket vẫn chưa đạt.
