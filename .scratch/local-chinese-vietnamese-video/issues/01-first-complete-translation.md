# 01: Luồng dịch hoàn chỉnh đầu tiên

**What to build:** Người dùng chạy một lệnh với clip tiếng Trung rõ lời, một câu, khoảng 10–20 giây và không có phụ đề gốc; nhận MP4 có bản dịch, giọng đọc Việt Mai Anh ở nhịp mặc định 1,6× và phụ đề Việt gần đáy. Đây là luồng dùng model thật chạy local từ video đầu vào đến video đầu ra, làm nền cho các trường hợp phức tạp hơn.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [x] Một lệnh nhận đường dẫn video local và thông báo đường dẫn MP4 khi xử lý thành công, không yêu cầu giao diện hoặc bước sửa thủ công.
- [x] Demo bằng clip tiếng Trung rõ lời có một câu và khoảng nghỉ đủ để chứa bản dịch; dùng lời thoại gốc làm nguồn. Không dùng transcript hoặc bản dịch viết sẵn thay cho suy luận trong demo.
- [x] Nhận dạng tiếng Trung và dịch Trung–Việt là hai bước riêng. Cấu hình thử đầu tiên dùng Whisper large-v3-turbo qua whisper.cpp và Qwen3-8B qua Ollama; ghi rõ phiên bản/model thực tế dùng và các giới hạn quan sát được.
- [x] Tái dùng cấu hình VieNeu-TTS v3 Turbo đã thử thành công: SDK 3.7.1, ONNX CPU FP32, preset Mai Anh. Tốc độ mặc định 1,6× tính từ âm thanh TTS gốc, không tính từ giọng Trung. Không âm thầm thay giọng khi preset không có.
- [x] Giọng đọc Việt trễ nhẹ khi phù hợp, nổi rõ trên lời thoại gốc được hạ nhỏ; giữ bản âm thanh gốc bên dưới khi chưa tách riêng nhạc và lời. Không clipping hoặc cắt cụt lời Việt.
- [x] Phụ đề Việt vàng, đậm, viết hoa, có đầy đủ dấu, gần đáy trong lề an toàn, tối đa hai dòng; xuất hiện theo giọng đọc Việt. Bản đầu của ticket này chỉ cần trường hợp một câu không có phụ đề gốc.
- [x] MP4 giải mã và phát được, giữ framing, nhịp hình và thời lượng gốc trong sai số mã hóa; không tăng tốc hoặc kéo dài hình để ép lời vừa thời gian.
- [x] Các bước inference dùng tài nguyên trên máy, không gọi dịch vụ ngoài; model có thể được chuẩn bị trước. Dùng file model đã materialize nếu cần tránh lỗi ONNX external-data qua symlink; không sửa cache dùng chung.
- [ ] Kiểm chứng qua đầu vào/đầu ra của chính lệnh: đối chiếu nghĩa với bản chuẩn, nghe giọng so với mẫu Mai Anh 1,6×, xem phụ đề và giải mã MP4. Không coi chỉ việc tạo được file là bằng chứng dịch đúng.

## Comments

### 2026-11-12 — Kiểm chứng luồng một câu trên integration `d388301`

- Đầu vào `/tmp/ttvideo-reference.mp4`: 15 giây, không có phụ đề gốc; lời Trung được tổng hợp bằng giọng macOS: “今天天气很好，我们一起去公园散步吧。” Đây là mẫu giọng tổng hợp, không đại diện cho lời nói tự nhiên hoặc điều kiện âm thanh khó.
- Chạy CLI với model thật, không cấp transcript hay bản dịch viết sẵn cho pipeline. Transcript thu được đúng câu trên; bản dịch là “Hôm nay thời tiết đẹp, chúng ta cùng đi dạo ở công viên đi nào!”, giữ đúng nghĩa câu nguồn. Đầu ra được báo là `/tmp/ttvideo-reference-vi-16.mp4`.
- Nhận dạng và dịch là hai bước riêng: Whisper large-v3-turbo qua whisper.cpp, file model SHA-256 `1fc70f774d38eb169993ac391eea357ef47c88757ef72ee5943879b7e8e2bc69`; Ollama `qwen3:8b`, model ID `500a1f067a9f`. Giọng dùng VieNeu-TTS v3 Turbo, SDK 3.7.1, ONNX CPU FP32, preset Mai Anh; CLI áp dụng `atempo=1.6` lên waveform gốc. Hồ sơ mẫu giọng ghi backbone revision `61b85e3d937fbbacb387714180e8182823512523` và codec revision `ceff0d0749bfb3fa2d61149794ec6feef0d1e1ae`; chưa xác nhận độc lập revision cache thực dùng trong lần chạy video này. Chưa ghi được phiên bản whisper.cpp tại thời điểm chạy.
- `ffprobe` cho cả đầu vào và đầu ra: H.264/AAC, 640×360, 25 fps, 15,000 giây; FFmpeg giải mã đầu ra thành công. Đã xem phụ đề hai dòng; người dùng đã nghe đầu ra và xác nhận giọng phù hợp nhịp 1,6×. Đây là kết quả của một mẫu duy nhất, không phải benchmark chất lượng hoặc hiệu năng.
- Còn thiếu bằng chứng để đánh dấu các tiêu chí còn lại: kiểm tra nghe mức nền, độ trễ, không cắt cụt và đo clipping của đầu ra; kiểm tra đầy đủ màu, độ đậm, chữ hoa, dấu, lề và đồng bộ phụ đề; đối chiếu trực tiếp giọng với mẫu Mai Anh 1,6× và chạy lại toàn luồng khi chặn mạng. Không suy ra việc chạy offline từ cấu hình SDK. Các file `/tmp` là hiện vật cục bộ tạm thời, không nằm trong Git.

### 2026-11-12 — Kiểm chứng offline và trình bày

- Chạy lại CLI tại `f90477d` với `/tmp/ttvideo-reference.mp4`, model thật và OCR thật. Cả CLI cùng Ollama server riêng đều chạy dưới macOS `sandbox-exec` chặn kết nối mạng ra ngoài, chỉ cho phép loopback; kiểm tra cùng profile xác nhận `https://1.1.1.1` bị từ chối và Ollama loopback trả lời. Dùng cache model đã chuẩn bị tại repo chính. Whisper.cpp Homebrew 1.9.4, Ollama 0.18.2, model như phép thử trước. Kết quả `/tmp/ttvideo-01-offline.mp4`; file tạm không nằm trong Git.
- Whisper nhận “今天天气很好,我们一起去公园散步吧!” tại 0,78–4,92 giây; bản Việt “Hôm nay thời tiết rất đẹp, chúng ta cùng đi dạo ở công viên đi nào!” giữ ý câu chuẩn. Lời Việt được lập lịch 0,98–3,28 giây tại 1,6×, trễ 0,20 giây so với timestamp nguồn. Không cấp transcript hay bản dịch cho lệnh.
- Đã xem frame 2 giây: chữ vàng đậm, in hoa, đủ dấu, hai dòng, gần đáy; vùng chữ vàng đo được x=45–594, y=285–320 trong khung 640×360. Các frame 0,92 và 3,36 giây không có chữ vàng, còn 1,04 và 3,20 giây có chữ, phù hợp khoảng giọng được lập lịch trong giới hạn frame 25 fps.
- FFmpeg giải mã toàn bộ MP4; `ffprobe` ghi H.264/AAC, 640×360, 25 fps, 15,000 giây. Âm thanh giải mã có tín hiệu hữu hạn, peak mẫu −5,48 dBFS, không có NaN/Inf. Đây là kiểm tra peak số, không thay cho nghe để đánh giá âm lượng nền, độ rõ hoặc câu cuối có đủ âm; chưa có bằng chứng đối chiếu trực tiếp bằng nghe với mẫu giọng. Vì vậy hai tiêu chí nghe còn để mở. Lần chạy này dùng giọng nói tổng hợp rõ lời và chỉ là một mẫu.
- Sau phép chạy, đồng bộ integration `d272f06`: thay đổi căn thời gian mới vẫn chọn cùng thời điểm bắt đầu 0,98 giây cho mẫu này, nhưng chưa chạy lại model thật trên commit mới; không coi đây là bằng chứng kiểm thử toàn bộ commit mới.

### 2026-11-12 — Bổ sung bằng chứng giọng và phép đo đầu ra

- Người dùng đã nghe `/tmp/ttvideo-reference-vi-16.mp4` và trả lời “Phù hợp, tiếp tục” cho câu hỏi giọng Mai Anh 1,6× có rõ và phù hợp không. Trước đó người dùng đã nghe và chọn mẫu 1,6× tại `outputs/voice-tests/mai-anh/mai-anh-1.6x.mp3`. Xác nhận này là về độ rõ và sự phù hợp của giọng trong đầu ra; không ghi thành xác nhận đã đối chiếu trực tiếp hai file hoặc đã kiểm tra âm cuối.
- Đo chính đầu ra trên: âm thanh giải mã dài 15,000 giây, peak mẫu −6,44 dBFS, không có mẫu đạt hoặc vượt toàn thang. Sau khi căn tín hiệu gốc và đầu ra lệch 109 mẫu tại 22.050 Hz (4,94 ms), ước lượng thành phần âm gốc ở đoạn 3,5–4,8 giây có hệ số 0,189 (−14,47 dB); ở đoạn 1,0–3,2 giây tỷ số RMS giữa phần dư ước lượng giọng Việt và nền gốc là +11,29 dB. Đây là ước lượng từ phép trừ hai tín hiệu AAC, không phải phép tách nguồn hoàn hảo.
- Trong các cửa sổ RMS 50 ms với ngưỡng 0,002, phần dư ước lượng giọng có tín hiệu khoảng 1,00–3,20 giây; sau 3,20 giây mức giảm mạnh và vẫn còn khoảng 11,8 giây hình. Whisper đặt câu gốc 0,78–4,92 giây, nên độ trễ so với timestamp đầu câu khoảng 0,22 giây; timestamp không đồng nghĩa thời điểm âm học chính xác. Đo mức và phần đuôi này không chứng minh nội dung âm cuối đầy đủ: bản waveform TTS trước khi ghép của lần chạy không còn để so sánh, và xác nhận của người dùng không nói riêng về cắt cụt.
- Mẫu đối chiếu 1,6× và đầu ra dùng cùng cấu hình Mai Anh/`atempo=1.6` được ghi nhận; chúng đọc nội dung khác nhau, và chưa có bằng chứng nghe đối chiếu trực tiếp. Hai checkbox còn mở vì chưa đủ chứng cứ về âm cuối không bị cắt và đối chiếu trực tiếp với mẫu. Không coi peak số hoặc câu “phù hợp” là thay thế cho các kiểm tra đó. Hiện vật `/tmp` là tạm thời, không nằm trong Git.


### 2026-11-12 — Đối chiếu waveform trước và sau khi ghép

- Chạy lại mẫu `/tmp/ttvideo-reference.mp4` ở integration `d3acb43`, có Whisper, Qwen, VieNeu-TTS và OCR thật. Bản sao CLI tại `/tmp/ttvideo-01-audit-cli.py` chỉ đổi ROOT để dùng model đã chuẩn bị và giữ thư mục tạm `/tmp/ttvideo-01-audit`; các bước xử lý và ghép không đổi. Không cấp transcript hay bản dịch viết sẵn. Đầu ra `/tmp/ttvideo-01-audit-output.mp4`; đây là lần sinh mới, không phải MP4 người dùng đã nghe.
- Whisper nhận “今天天气很好,我们一起去公园散步吧!” tại 0,78–4,92 giây; bản Việt “Hôm nay thời tiết rất đẹp, chúng ta cùng đi dạo ở công viên đi nào!” giữ ý. Giọng được lập lịch bắt đầu 0,98 giây, trễ 0,20 giây so với timestamp nguồn; waveform sau `atempo=1.6` dài 2,451247 giây, kết thúc khoảng 3,431 giây, trước cuối video 15 giây. MP4 giải mã thành công; âm thanh dài 15 giây, peak −7,21 dBFS, không có mẫu giải mã đạt hoặc vượt toàn thang.
- Căn trễ 109 mẫu tại 22.050 Hz và ước lượng trừ thành phần nguồn khỏi âm thanh MP4: waveform giọng còn lại tương quan với bản trước ghép r=0,99942 toàn câu, r=0,99984 ở 0,3 giây đầu và r=0,99947 ở 0,3 giây cuối. Kết quả chứng minh waveform đã tạo được giữ từ đầu đến cuối khi ghép ở mẫu này, trong giới hạn sai khác trộn và AAC; không tự chứng minh mọi lần tổng hợp đều phát âm đúng.
- Cùng với phép đo mức nền và xác nhận nghe rõ/phù hợp của người dùng ở lần trước, đủ chứng cứ cho tiêu chí âm thanh trên mẫu một câu; đã đánh dấu tiêu chí đó. Chưa có bằng chứng người dùng nghe đối chiếu trực tiếp đầu ra với file mẫu Mai Anh 1,6×: hai lần nghe được xác nhận riêng biệt. Vì vậy tiêu chí kiểm chứng cuối vẫn mở; các file `/tmp` là hiện vật tạm không thuộc Git.
