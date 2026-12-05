# Kiểm chứng khung xem trước phụ đề

Ngày: 2026-11-21.

## Kết quả

- 6 kiểm thử HTTP mới đạt: thông tin video, chọn cảnh đúng trên video dọc/ngang và tại cuối video, ảnh phụ đề khớp từng pixel với bộ dựng khi xuất, yêu cầu lỗi, chặn truy cập ngoài thư mục nguồn (kể cả symlink), lỗi lấy ảnh và tham số gửi chạy.
- 7 kiểm thử dựng phụ đề hiện có đạt, bao gồm tiếng Việt có dấu, hai dòng và vùng an toàn.
- Kiểm tra trực tiếp bằng trình duyệt trên video thật trong repo: ảnh thật hiển thị, kéo thời gian cập nhật cảnh, kéo khối chữ cập nhật vị trí và thanh trượt, phím lên xuống chỉnh vị trí, câu mẫu quá dài báo lỗi, đổi video khôi phục vị trí/cỡ chữ/câu mẫu/thời điểm riêng, tải lại trang trở về mặc định.
- Cả ảnh nền và lớp phụ đề tải thành công tại độ phân giải nguồn 922 × 576 trong lần kiểm tra trực quan. Ảnh giao diện: preview.jpg.
- Đã rà soát cơ chế bỏ phản hồi cũ theo phiên bản yêu cầu và cơ chế chỉ lấy một ảnh mỗi loại tại một thời điểm. Chưa có kiểm thử trình duyệt tự động điều khiển độ trễ phản hồi; đây là giới hạn của bằng chứng hiện tại.
- Kiểm thử yêu cầu chạy quan sát ranh giới HTTP và thay worker bằng bộ ghi nhận; không chạy lại model dịch hoặc giọng đọc thật.

## Lỗi hồi quy đã đối chiếu với bản gốc

Bộ CLI chạy 19 kiểm thử: 14 đạt, 5 lỗi. Chạy lại toàn bộ bộ CLI bằng mã từ HEAD trong thư mục tạm độc lập cũng cho đúng 5 lỗi đó:

- test_fragmented_speech_is_translated_as_a_complete_phrase
- test_local_pipeline_produces_decodable_video
- test_long_caption_is_split_into_successive_cues
- test_multiple_segments_play_in_order_without_overlap
- test_phrase_spanning_five_seconds_is_kept_together

Các lỗi liên quan thời lượng/căn giọng đọc: thời lượng quan sát khoảng 1,536 giây thay vì kỳ vọng 1,25 giây và lời đọc không vừa khoảng cuối. Không sửa pipeline hoặc kỳ vọng kiểm thử CLI trong thay đổi giao diện này.
