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

### 2026-11-12 — dịch theo cụm có ID, thử lại mẫu tự nhiên

- Chia tối đa sáu đoạn mỗi yêu cầu, thêm ba đoạn lân cận để tham khảo, yêu cầu ID và kiểm tra đầy đủ, duy nhất, khớp ID, không rỗng và không còn chữ Hán. Khi cấu trúc hoặc nội dung kiểm tra được không hợp lệ, tự thử lại một lần với câu trả lời và lỗi cụ thể; hai lần đều lỗi thì dừng, báo thời gian nguồn. Kiểm tra này không chứng minh đủ ý hay đúng nghĩa.
- Mẫu âm thanh tự nhiên trong phép thử trước được ghép nền 1 fps; ffprobe báo output đầu vào thực tế 50,000 giây. Sau điều chỉnh retry chỉ ra cụm Hán còn sót, Qwen trả đủ ID cho 41 đoạn, PaddleOCR hoàn tất; TTS lần lượt tạo 23 đoạn. Lệnh dừng và không công bố MP4 tại đoạn nguồn 28,76–29,84 giây vì giọng sẽ bắt đầu 30,30 giây, vượt ngưỡng trễ 1,5 giây hiện tại. Đây là lỗi căn lời với mẫu nói liên tục thực, không có dữ liệu đầu ra để kiểm chứng đầu/giữa/cuối.
- Nội dung cũng chưa đạt: ví dụ đoạn nguồn `95分钟电影级别的提示词` thành “Các prompt cấp độ phim 95 phút”, thiếu rõ nghĩa “chất lượng điện ảnh”; đoạn `也就是说它每一段视频的` bị thêm “đã phân tích”. Đã phục hồi hướng dẫn bảo toàn từ bổ nghĩa trong prompt, nhưng chưa có bằng chứng sửa được ngữ nghĩa. Việc ASR ghi `藏着椰子` cần đối chiếu âm thanh thật; không thể kết luận đó là lời gốc chính xác.
- Kiểm thử qua CLI với model thay thế bao gồm trả thiếu ID rồi thử lại, trả ID ngược thứ tự và tám đoạn qua nhiều cụm. 21 test thành công, 4 test model thật bỏ qua. Ticket vẫn chưa hoàn thành.

### 2026-11-12 — ghép mảnh và chia lượt phụ đề, mẫu tự nhiên

- Ghép mảnh Whisper sát nhau thành cụm tối đa 5 giây, ngắt tại dấu kết câu hoặc khoảng nghỉ trên 0,4 giây và ghi ID từng mảnh nguồn. Dịch tối đa ba cụm/lần với ngữ cảnh lân cận, ba lần thử có giới hạn, sau đó nếu cần tách từng cụm để thử; chấp nhận cả JSON object theo ID nếu đủ ID chính xác. Prompt yêu cầu bản dịch gọn nhưng đủ ý.
- Phụ đề dài được chia tại ranh giới từ thành các lượt tối đa hai dòng, không đổi cỡ chữ. Thời điểm chuyển lượt hiện ước lượng theo tỷ lệ số ký tự trong thời lượng giọng, chưa phải căn thời điểm đọc từng từ; cần kiểm chứng nghe và cải thiện nếu sai lệch.
- Chạy lại `/tmp/ttvideo-natural-50.mp4` với model thật, tạo `/tmp/ttvideo-natural-50-vi.mp4`: ffprobe báo 640×360, 50,000 giây như mẫu đầu vào và FFmpeg giải mã thành công. Log có đủ 41 mảnh ASR gom thành 13 cụm: đầu 0,20–3,19 giây, giữa 22,70–26,70 và 26,98–31,98 giây, cuối 48,95–49,31 giây; các khoảng giọng nối tiếp, tốc độ 1,6×. Frame 23 giây có phụ đề vàng trong khung tối đa hai dòng. Mẫu dùng nền đen và 1 fps, nên không chứng minh framing hay mức đồng bộ thị giác của video thông thường.
- Chất lượng vẫn chưa đạt nghiệm thu: bản dịch đầu câu “một bộ toàn bộ” gượng; phần `不给大家讲` thành “không cần phải nói rõ” đổi nghĩa; ASR `藏着椰子` cũng chưa được xác nhận là lời gốc đúng. Chưa nghe trực tiếp giọng hoặc kiểm chứng thời điểm chuyển cue theo âm tiết. Checklist vẫn để trống, không coi MP4 tạo được là bằng chứng mọi tiêu chí đạt.
- Kiểm thử tự động 23 test thành công, 4 test model thật mặc định bỏ qua. Test CLI bao phủ ghép mảnh, phản hồi thiếu ID và tách từng cụm, ID trả đảo thứ tự và chia phụ đề dài thành lượt khác nhau.

### 2026-11-12 — đối chiếu nghĩa và thử prompt Qwen

- Đối chiếu các chuỗi nguồn ASR như văn bản, chưa coi chúng là bản chép lời chuẩn đã nghe: `它开源了一整套` là “đã công khai/mở nguồn trọn bộ”; `95分钟电影级别的提示词` nói tới câu lệnh chất lượng điện ảnh và 95 phút; `不给大家讲` là không nói/giải thích cho mọi người, không phải “không cần phải nói rõ”. Các mảnh trước/sau có thể tạo thành câu, nên không chấm bằng một chuỗi trùng tuyệt đối.
- Gọi trực tiếp Qwen3:8b local với cùng nguồn và JSON ID: prompt hiện tại trả “một bộ toàn bộ”, còn giữ `给大家`; thêm hướng dẫn diễn đạt trôi chảy không ngăn được lỗi. Thử gộp hai mảnh đầu và thêm ví dụ song ngữ: đoạn đầu cải thiện thành “công khai trọn bộ câu lệnh đạt chất lượng điện ảnh với thời lượng 95 phút”, nhưng còn `给大家` và đoạn kế tiếp tự thêm ý “được xử lý một cách chuyên nghiệp”. Thử yêu cầu sửa cụm lặp cùng chữ Hán trong JSON hai đoạn: Qwen lặp lại y nguyên. Thử dịch một câu riêng có ví dụ cũng còn chữ Hán. Không áp dụng các prompt thử vì chúng chưa bảo toàn nghĩa ổn định; chúng không phải kiểm chứng đầu-cuối CLI.
- Đã kiểm thử qua CLI lỗi JSON trùng khóa ID: parser mặc định từng âm thầm giữ giá trị cuối, nay phát hiện và thử lại có giới hạn, giữ liên kết đã kiểm tra. Test đưa object có hai khóa `1` rồi đáp án hợp lệ đảo thứ tự; lệnh chỉ hoàn tất sau lần thử lại. Việc này không phát hiện được dịch sai ý khi ID hợp lệ.
- Cần nguồn chép lời đáng tin cậy và cách dịch/kiểm định ngữ nghĩa tốt hơn trước khi xác nhận tiêu chí; không suy ra rằng mọi câu đều sai hoặc tất cả lỗi đã được phát hiện.

### 2026-11-12 — đối chiếu phụ đề gốc và thử gộp cụm dài hơn

- Các frame tại khoảng 2–5 giây trong `inputs/1.mp4` cho thấy phụ đề `它开源了一整套95分钟` rồi `电影级别的提示词`: ngưỡng gộp 5 giây tách ngay sau `一整套`, khiến câu Việt bị rời. Cho phép gộp tối đa 6 giây khi các mảnh sát nhau và chưa kết câu; test CLI xác nhận cụm 5,5 giây được dịch chung và vẫn có thời gian nguồn.
- Với Qwen3:8b và 6 giây, mẫu 50 giây tạo `/tmp/ttvideo-natural-50-six-vi.mp4`, giải mã thành công và giữ 50,000 giây. Đầu: 0,00–5,68 giây được dịch chung, có 95 phút và điện ảnh nhưng vẫn gượng “một bộ sưu tập toàn bộ”. Giữa: 16,88–22,38 giây dịch “có một nhóm người đang giấu mình không nói gì cho mọi người”, giữ được ý không nói cho mọi người tốt hơn bản 5 giây “không cần phải nói rõ”. Cuối: 43,94–49,76 giây giữ nội dung chiến đấu và có thể sử dụng; ASR cuối nhận `看` nhưng bản dịch không thể hiện riêng, chưa xác nhận được đó có phải lời nói thật hay không. Các khoảng Việt trong log nối tiếp, dùng 1,6×; không chứng minh tất cả mẫu khác tốt hơn.
- Frame 21 giây ghi `有一帮人在那藏着掖着`, trong khi Whisper nhận `有一帮人在那儿藏着椰子`; nhận lại riêng âm thanh 18–25 giây vẫn nhận `椰子`. Phụ đề giúp phát hiện bất đồng nhưng chưa đủ để kết luận lời nói hoặc tự thay ASR: phụ đề có thể sai/tóm tắt; đầu clip phụ đề tên website khác với Whisper. Không khẳng định ghép cụm đã giải quyết lỗi ASR này.
- Thử riêng Qwen3:8b hai lượt trên năm cụm: lượt rà bằng tiếng Việt, tiếng Anh, suy luận và ví dụ về phủ định đều không sửa được `不给大家讲` trong bản dịch sai; có biến thể còn bỏ phần lặp 15 giây hoặc đưa lại chữ Hán. Không đưa bước rà này vào pipeline.
- Bộ kiểm thử: 24 test thành công, 4 test model thật mặc định bỏ qua. Vẫn thiếu xác nhận nghe, kiểm tra thời điểm chuyển phụ đề theo giọng và bằng chứng nội dung đúng ổn định; ticket chưa hoàn thành.
