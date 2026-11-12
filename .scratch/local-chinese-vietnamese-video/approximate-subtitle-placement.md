# Định vị phụ đề ước lượng để ưu tiên tốc độ

Ngày: 2026-11-12. Trạng thái: đã triển khai trong [tính năng OCR thưa](../sparse-subtitle-ocr/spec.md); xem [review và xác minh](../sparse-subtitle-ocr/review.md). Tài liệu này thay các phương án quét mỗi hai giây và bỏ hoàn toàn OCR định vị đã được thảo luận trước đó.

## Hướng đã chọn

Người dùng cho rằng phụ đề gốc thường ở một vùng ổn định: lấy vị trí từ vài mẫu OCR ở đoạn đầu, giữ vị trí đó cho các câu tiếp theo và chỉ quét lại sau một khoảng thời gian dài. Không chạy OCR cho mỗi câu hoặc mỗi frame. Vẫn giữ Qwen3 8B hiện có và Mai Anh1,6×.

Thời điểm xuất hiện phụ đề Việt đi theo giọng đọc Việt; OCR chỉ cung cấp vị trí ước lượng và bằng chứng nội dung khi cần. Không dùng thời điểm quét làm thời điểm hiện câu Việt.

## Các đánh đổi đã xác nhận

1. Chấp nhận phụ đề Việt có lúc chồng phụ đề gốc hoặc chữ trong cảnh giữa hai lần quét. Giữ chữ Việt trong khung, tối đa hai dòng và không chồng các câu Việt về thời gian.
2. Dùng vị trí ước lượng gần nhất trước câu Việt và giữ ổn định suốt câu. Mẫu OCR về sau không làm câu đang hiện nhảy vị trí.
3. Không xác định được vị trí thì dùng vùng gần đáy trong lề an toàn. Ở lần quét định kỳ, nếu chưa xác định được vùng mới thì giữ vị trí hợp lệ cũ; nếu chưa từng có thì tiếp tục dùng mặc định.
4. OCR hỗ trợ nội dung chỉ gọi thêm khi nhận dạng lời nói không chắc chắn. Khi không đủ bằng chứng, hết ngân sách hoặc có bất đồng chưa giải quyết được, tiếp tục bằng kết quả nhận dạng lời nói; chấp nhận bản dịch có thể sai theo ASR. Không tự sửa lời thoại bằng chữ OCR không đủ căn cứ.
5. Không quay lại quét mọi frame hoặc dừng chỉ vì thiếu bằng chứng OCR/vị trí. Các lỗi đầu vào, không có lời thoại dùng được, thiếu thành phần dịch/giọng hoặc ghép file hỏng vẫn phải báo đúng lỗi.

## Thông số khởi đầu do triển khai lựa chọn

- Hai mẫu ở đoạn đầu lời thoại, ví dụ khoảng0,5giây và2giây sau thời điểm bắt đầu lời thoại đầu tiên, giới hạn trong video và loại timestamp trùng. Không chỉ đọc frame0 vì intro có thể chưa hiện phụ đề.
- Quét lại một mẫu mỗi30giây của video, bỏ mốc trùng các mẫu đầu. Đây là mặc định khởi đầu, có thể điều chỉnh sau số đo; không cần thêm lựa chọn tương tác trong CLI.
- Không tìm được vị trí trong hai mẫu đầu thì dùng mặc định, không âm thầm mở rộng tìm kiếm trên cả đoạn đầu.
- Tối đa ba frame OCR bổ sung cho nội dung trên toàn video; dùng lại mẫu định vị phù hợp trước khi chi ngân sách bổ sung. Không vượt ngân sách khi có nhiều đoạn chưa rõ.
- Chỉ xác nhận vùng phụ đề khi có bằng chứng hợp lý về chữ Trung, bố cục và tương quan lời thoại; không coi mọi chữ ở đáy là phụ đề. Khi thiếu bằng chứng, dùng fallback đã chấp nhận thay vì nhận bừa chữ trong cảnh làm mốc.
- Định vị và hỗ trợ nội dung dùng chung lượt OCR/timestamp nếu trùng. Nạp model một lần; không khởi tạo lại cho từng mẫu. Không giả định ba mẫu thưa là bằng chứng quan sát toàn video.

## Dự toán cho video hiện tại

`ffprobe` cho `inputs/1.mp4`:49,805011giây,30fps,1494frame. Hướng này cần khoảng ba mẫu định vị (hai mẫu đầu và một mẫu ở30giây), tối đa sáu mẫu tính cả ba mẫu hỗ trợ lời thoại. So với1494frame, số lượt OCR giảm khoảng250–500lần. Đây không phải mức tăng tốc toàn pipeline đã đo.

Số đo mẫu thật hiện có cho thấy khoảng7,5–9,3giây mỗi frame khi không tái dùng recognizer. Dự toán riêng OCR khoảng25–35giây cho ba mẫu định vị, hoặc khoảng45–65giây nếu dùng hết ba mẫu bổ sung. Mật độ chữ, cache, việc tìm frame và tải máy có thể làm số đo thực tế khác. Không tiếp tục dùng dự toán3–8phút của phương án quét mỗi hai giây.

Chưa đo toàn luồng mới. Nhận dạng lời nói, Qwen, tạo giọng và ghép video vẫn tốn thời gian riêng; chưa cam kết toàn video hoàn tất dưới một phút.

## Cổng triển khai và kiểm chứng

- Cập nhật spec và ticket để thay các yêu cầu chống chồng chữ trên mọi frame và dừng khi thiếu bằng chứng OCR bằng hành vi đã thống nhất ở đây.
- Kiểm thử qua CLI: phụ đề ổn định; không có phụ đề; intro chưa có phụ đề; chuyển vùng giữa hai lần quét; OCR không đáng tin; lời thoại chưa rõ ở nhiều đoạn vượt ngân sách. Kiểm tra số lượt OCR hữu hạn, fallback ASR và câu Việt không tràn khung/nhảy vị trí giữa câu.
- Chạy thật cùng `inputs/1.mp4`, ghi số frame OCR thực tế, thời gian OCR và tổng thời gian. Kiểm tra ảnh ở các ranh giới cập nhật vị trí. Không suy ra độ đúng bản dịch từ việc tạo được MP4.
- Không tạo ADR ở giai đoạn này vì lựa chọn vẫn dễ đảo ngược bằng cấu hình; thuật ngữ nằm trong GLOSSARY.md.
