# Phụ đề Việt nhỏ, tối đa bốn tiếng mỗi lượt

Status: ready-for-agent

## Các yêu cầu đã chốt

- Cỡ chữ bằng 50% cỡ hiện tại ở cùng độ phân giải, làm tròn về pixel nguyên. Mốc hiện tại là `max(16, round(height * .045))`; cần giảm cả mức tối thiểu để video nhỏ cũng nhận thay đổi.
- Giữ kiểu chữ, màu và chính sách vị trí phụ đề hiện tại.
- Mỗi lượt hiện tối đa bốn tiếng, ưu tiên ba đến bốn tiếng; lượt cuối câu có thể ngắn hơn. Tiếng được đếm bằng khoảng trắng: “Việt Nam” là hai tiếng.
- Giữ đầy đủ thứ tự và nội dung bản dịch, không mất hoặc lặp tiếng khi chia lượt.
- Giọng đọc Việt giữ liền câu; không tạo giọng riêng cho mỗi lượt hiện phụ đề chỉ vì giới hạn bốn tiếng.
- Các lượt chữ hiện nối tiếp theo lời đọc, không chồng lên nhau; giữ vị trí ổn định suốt câu như chính sách hiện tại.

## Hiện trạng trước thay đổi

Trước thay đổi, `translate_video.py` chia chữ theo khả năng vừa hai dòng và tạo giọng riêng cho từng phần. Timestamp của lượt chữ lấy từ thời lượng phần giọng đó. Tách lượt chữ khỏi lượt tạo giọng vì vậy cần một cách căn thời gian mới, không chỉ thêm giới hạn số tiếng.

## Căn thời gian đã chốt

- Nhận dạng lại giọng Việt đã tạo để lấy mốc đổi chữ, chấp nhận tăng thời gian xử lý. Dùng model Whisper local hiện có, nhận dạng tiếng Việt trên waveform sau khi tăng nhịp 1,6×.
- Một câu chỉ có một lượt chữ không cần nhận dạng lại vì không có ranh giới nội câu.
- Giữ bản dịch làm nội dung phụ đề, không thay bằng bản nhận dạng lại. Bỏ qua khác biệt hoa/thường và dấu câu khi đối chiếu; cần khớp ít nhất 80% số tiếng của cả hai bản và khớp hai tiếng liền kề tại từng ranh giới. Không đủ bằng chứng thì báo đoạn nguồn lỗi; không chia đều thời lượng để giả mốc lời đọc.

## Bằng chứng nghiệm thu cần có sau triển khai

- So sánh kích thước font trước/sau ở video dọc, ngang và video nhỏ có áp dụng mức tối thiểu.
- Câu dài, câu năm tiếng và câu có dấu câu: mỗi lượt không quá bốn tiếng, không mất/lặp nội dung.
- Một câu nhiều lượt chữ vẫn dùng một đoạn giọng liền; kiểm tra frame quanh ranh giới đổi chữ và nghe đối chiếu với lời đọc.
- Chạy kiểm tra CLI liên quan; chưa coi model thật hoặc chất lượng đồng bộ đã đạt khi chưa có bằng chứng.

## Xác nhận

- 2026-11-13: Người dùng đồng ý giảm font còn 50% và đếm tối đa bốn tiếng theo khoảng trắng.
- 2026-11-13: Người dùng đồng ý giữ giọng đọc liền câu, chỉ chia chữ hiển thị.
- 2026-11-13: Người dùng đồng ý nhận dạng lại giọng Việt để lấy mốc đổi chữ, chấp nhận thêm thời gian xử lý.

## Triển khai và kiểm chứng ngày 2026-11-13

- Đã sửa `translate_video.py`: font giảm một nửa, chia chữ tối đa bốn tiếng, tổng hợp giọng liền câu và căn ranh giới chữ bằng nhận dạng tiếng Việt trên giọng đã tăng nhịp.
- [Bộ kiểm tra](validation/tests.log): `.venv-voice/bin/python -m unittest discover -s tests -v` chạy 79 test trong 96,597 giây; 74 qua, 5 test model thật chưa bật. Bao gồm kiểm tra font ở các độ phân giải, bảo toàn chữ, giới hạn bốn tiếng, mốc lời đọc không đều, lỗi căn thời gian, frame chuyển lượt và vị trí ổn định.
- [Mẫu căn giọng thật](validation/real-alignment.json): giọng Mai Anh 1,6× có sẵn, dài 13,399 giây, nhận dạng bằng Whisper large-v3-turbo local; 22 lượt, 21 ranh giới nội câu, mỗi lượt không quá bốn tiếng. Đã xem ảnh chữ render 1280×720 để kiểm tra màu, dấu và cỡ chữ.
- Chưa nghe nghiệm thu đồng bộ cảm nhận hoặc chạy lại toàn luồng với mọi model thật trên video người dùng; không đóng nghiệm thu tổng thể của ticket 04.

### Bổ sung sau lượt chạy video thật

Đã triển khai [bản sửa phép đo vùng chữ](layout-safe-bounds-fix-plan.md). 77 test qua, 5 test model thật chưa bật. Lượt chạy thật trên `inputs/1.mp4` qua hai đoạn đầu và hết lỗi tràn vùng an toàn đã báo; dừng ở lỗi mốc từng tiếng giọng Việt không hợp lệ tại đoạn nguồn 11,10–16,88 giây. Chưa có MP4 hoàn chỉnh hay nghiệm thu nghe; xem log và giới hạn trong kế hoạch sửa.
