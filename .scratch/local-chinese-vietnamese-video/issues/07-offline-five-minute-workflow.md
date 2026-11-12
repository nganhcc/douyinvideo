# 07: Chạy offline và hỗ trợ video năm phút

**What to build:** Sau khi chuẩn bị đủ môi trường và model, người dùng chạy cùng một lệnh trên máy M2 Pro 32 GB để nhận video Việt hoàn chỉnh mà không cần mạng ngoài. Luồng ưu tiên clip ≤ một phút và hoạt động với video khoảng năm phút, giữ đồng bộ, chất giọng và bố cục đã thống nhất.

**Blocked by:** 06 — Tự thử lại và báo lỗi đáng tin cậy.

**Status:** ready-for-agent

- [ ] Có hướng dẫn chuẩn bị môi trường, tải model và chạy bằng một lệnh từ file video local; ghi phiên bản, revision model và các thông số thực tế dùng để tái tạo kết quả, bao gồm cấu hình Mai Anh đã được chọn.
- [ ] Kiểm tra đủ model/tokenizer/codec/giọng và các công cụ media trước khi chạy offline; nếu thiếu thành phần, hướng dẫn chuẩn bị rõ ràng, không âm thầm fallback sang API ngoài hoặc đổi model/giọng.
- [ ] Toàn bộ luồng thành công khi chặn kết nối ra mạng ngoài, vẫn cho phép dịch vụ trên localhost. Xác minh bằng điều kiện mạng thực, không chỉ đặt một biến offline của SDK.
- [ ] Kiểm chứng ít nhất clip ≤ 60 giây và video khoảng 300 giây có nhiều đoạn lời; đầu/giữa/cuối đều có nội dung đủ, phụ đề theo giọng Việt, không lệch đồng bộ tích lũy, không chồng câu hoặc kéo dài nhịp hình.
- [ ] Duy trì Mai Anh gần nhịp mặc định 1,6×, phụ đề vàng đậm viết hoa trong khung và ngay trên phụ đề gốc khi có; giữ lời thoại gốc nhỏ bên dưới cùng nhạc/hiệu ứng khi phù hợp như các lát cắt trước.
- [ ] Chạy được trên M2 Pro 32 GB với quản lý tài nguyên phù hợp; ghi thời gian xử lý và bộ nhớ quan sát được. Không suy ra SLA, khả năng thời gian thực hoặc chất lượng từ thông số benchmark trên GPU khác.
- [ ] Tái kiểm chứng các kiểu framing và đầu vào đã hỗ trợ; ghi rõ container/codec thực sự đã thử. Không quảng cáo hỗ trợ mọi định dạng hoặc thời lượng không giới hạn.
- [ ] Model và giọng phát hành được kiểm tra đúng giấy phép của revision đã chọn; không thêm yêu cầu API trả phí, giao diện, tải URL, xử lý hàng loạt hoặc huấn luyện model riêng.
- [ ] Nghiệm thu qua chính lệnh xử lý khi offline: giải mã MP4, xem các frame ranh giới phụ đề và nghe/đọc toàn video đại diện để xác nhận đúng nội dung, đủ ý, không tiếng đọc thừa và giọng đọc nhanh vẫn hiểu được.

## Comments

- 2026-11-12: Đã bỏ giới hạn chung 600 giây đối với riêng OCR và dùng giới hạn theo thời lượng có trần, một lượt; test tại CLI xác nhận OCR có thể dùng thời gian dài hơn giới hạn công đoạn thông thường. Bộ test tự động qua môi trường giọng: 38 test, 5 bỏ qua do cần fixture/model thật.
- Chưa nghiệm thu ticket: OCR thực tế trước đó mất hơn 60 giây cho video 1 giây ở 30 fps, 922×576; vẫn giữ toàn bộ timestamp/kết quả trong bộ nhớ và ghép theo từng cue. Chưa chạy clip 60/300 giây đầy đủ, chưa đo tổng bộ nhớ, chưa chặn mạng ngoài thực tế, chưa nghe/đọc toàn bộ và chưa xác minh giấy phép mọi revision. Thay timeout không giải quyết hiệu năng hay chứng minh khả năng chạy 300 giây. Không đánh dấu các tiêu chí hoàn thành.
- Tiếp tục 2026-11-12: OCR ghi từng frame ra đĩa, lập chỉ mục timestamp và vùng bằng SQLite; phép thử model thật bốn frame chuyển động cho dữ liệu giống luồng cũ. Cache chỉ áp dụng frame liền trước giống từng byte: mẫu ba frame tĩnh có cùng kết quả, 32,35s xuống 12,37s; còn cần kiểm chứng rộng hơn. Thiếu file model OCR nay được báo trước suy luận. Lệnh thật với clip 49,805s dừng ở OCR sau giới hạn thử 120s (tổng 124,11s), không có MP4; chưa chặn mạng ngoài. Bộ test tự động 40 test, 5 bỏ qua. Đồ thị ghép vẫn tăng theo số cue và chưa có preflight đầy đủ/benchmark 300s/nghe nghiệm thu; ticket chưa hoàn tất.
- Phép thử offline 300s sau đó dùng nền tĩnh đen 320×240/1 fps với một câu rõ lặp ba lần ở đầu/giữa/cuối; CLI và daemon Ollama riêng bị chặn outbound bằng sandbox, localhost vẫn hoạt động. Lệnh tạo MP4 H.264/AAC 300s và giải mã được trong 32,42s, `time -l` báo max RSS 2,07GB nhưng không gồm tổng bộ nhớ daemon Ollama; ba khoảng có tín hiệu, các frame ranh giới đã kiểm bằng pixel. Lần chạy đầu lộ giọng cuối sớm khoảng 13s do timestamp Whisper; chỉ cắt tiền tố PCM bằng 0 tuyệt đối dài ít nhất một giây và chạy lại. Chưa nghe/đọc toàn bộ; fixture 1 fps ít lời không đại diện workload 30 fps hoặc chứng minh khả năng chạy video thực năm phút. Chưa có tổng memory pressure, kiểm tra mọi codec/framing/giấy phép, hay nghiệm thu nội dung; không đánh dấu ticket hoàn thành.
- Chạy lại fixture trên code sau preflight: 32,45s, `time` max RSS 2,08GB; mẫu `ps` tại giai đoạn dịch cho runner Ollama riêng khoảng 10,06GB RSS. Các con số này không phải peak tổng hệ thống. MP4 300s giải mã được; daemon thử nghiệm đã dừng. Bộ test sau thay đổi: 49 test, 5 skip. Chưa nghiệm thu nghe toàn clip hoặc workload thực 30fps; ticket vẫn mở.
- Đối chiếu giấy phép 2026-11-12: chi tiết revision, digest, model card và preset Mai Anh nằm ở `docs/model-licenses.md`. Model GGML Whisper khớp file Hub và model card khai báo MIT; Ollama Qwen manifest chứa Apache-2.0; OCR, VieNeu và codec có model card pinned Apache-2.0; preset SDK 3.7.1 khớp wheel đã công bố. Chưa xác định chính xác revision checkpoint Qwen upstream tương ứng layer Ollama và CLI chưa bắt buộc các digest; không đánh dấu tiêu chí phát hành hoàn tất.
