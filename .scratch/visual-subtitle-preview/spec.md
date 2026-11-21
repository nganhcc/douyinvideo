# Khung xem trước phụ đề trên ảnh video thật

Status: ready-for-agent

## Problem Statement

Người dùng cần chọn vị trí phụ đề Việt phù hợp với toàn video trước khi chạy dịch. Giao diện hiện có vị trí, kiểu chữ, cỡ chữ và tốc độ đọc, nhưng khung minh họa dùng nền giả. Người dùng không thể kiểm tra phụ đề có che phụ đề gốc hoặc nội dung quan trọng ở các cảnh khác nhau hay không. Minh họa bằng chữ CSS cũng chưa bảo đảm giống phụ đề trong video xuất.

## Solution

Trong luồng xử lý một video, thay nền giả bằng ảnh thật tại thời điểm người dùng chọn. Khung xem trước phụ đề giữ đúng tỉ lệ video và phủ phụ đề mẫu bằng cùng quy tắc dựng chữ của video xuất.

Người dùng kéo thanh thời gian để kiểm tra nhiều cảnh; ảnh cập nhật trong lúc kéo. Người dùng kéo phụ đề mẫu theo chiều dọc hoặc dùng thanh trượt để chọn một vị trí phụ đề cố định cho toàn video. Có thể sửa câu mẫu, kiểu chữ và cỡ chữ để kiểm tra cách trình bày. Bộ chọn tốc độ đọc tiếp tục phục vụ lần xử lý thực tế.

Mỗi video giữ thiết lập riêng trong phiên trang đang mở. Đổi video rồi quay lại sẽ khôi phục thiết lập; tải lại trang sẽ trở về mặc định.

## User Stories

1. Là người dịch video, tôi muốn thấy ảnh thật của video đã chọn để đánh giá phụ đề trên nội dung nguồn.
2. Là người dịch video, tôi muốn khung xem trước giữ đúng tỉ lệ video để đánh giá vị trí chính xác.
3. Là người dịch video, tôi muốn kéo thanh thời gian đến một cảnh bất kỳ để kiểm tra vùng đặt phụ đề.
4. Là người dịch video, tôi muốn ảnh cập nhật trong lúc kéo để tìm cảnh cần kiểm tra nhanh hơn.
5. Là người dịch video, tôi muốn kết quả của yêu cầu cũ không thay thế cảnh mới chọn để không đánh giá nhầm ảnh.
6. Là người dịch video, tôi muốn thấy thời điểm đang chọn và thời lượng video để biết mình đang kiểm tra đoạn nào.
7. Là người dịch video, tôi muốn phụ đề mẫu phủ trên ảnh thật để biết có che phụ đề gốc hoặc nội dung quan trọng không.
8. Là người dịch video, tôi muốn kéo phụ đề theo chiều dọc để chọn vị trí trực tiếp trên ảnh.
9. Là người dịch video, tôi muốn chỉnh cùng vị trí bằng thanh trượt để tinh chỉnh chính xác.
10. Là người dịch video, tôi muốn thao tác kéo và thanh trượt luôn đồng bộ để biết giá trị sẽ được sử dụng khi chạy.
11. Là người dịch video, tôi muốn vị trí đã chọn giữ nguyên khi đổi cảnh để kiểm tra một vị trí cho toàn video.
12. Là người dịch video, tôi muốn sửa phụ đề mẫu để thử câu có dấu, câu dài và xuống dòng.
13. Là người dịch video, tôi muốn đổi kiểu chữ và cỡ chữ rồi thấy kết quả tương ứng để chọn cách trình bày phù hợp.
14. Là người dịch video, tôi muốn phụ đề mẫu tuân theo cách dựng chữ khi xuất để có cơ sở tin vào hình xem trước.
15. Là người dịch video, tôi muốn được báo khi câu mẫu không vừa hoặc vị trí không đủ vùng an toàn để điều chỉnh trước khi chạy.
16. Là người dịch video, tôi muốn câu mẫu chỉ dùng xem trước để không làm thay đổi nội dung dịch.
17. Là người dịch video, tôi muốn chọn tốc độ đọc trên cùng giao diện để chuẩn bị tham số xử lý.
18. Là người dịch video, tôi muốn thiết lập riêng của mỗi video được giữ khi chuyển qua lại để không phải chỉnh lại.
19. Là người dịch video, tôi muốn video chưa chỉnh bắt đầu với mặc định hiện có để tiếp tục quy trình quen thuộc.
20. Là người dịch video, tôi muốn khi chạy, hệ thống dùng đúng tham số của video đang chọn để video xuất khớp lựa chọn.
21. Là người dịch video, tôi muốn thấy trạng thái tải hoặc lỗi xem trước rõ ràng để không nhầm ảnh cũ với cảnh đang chọn.
22. Là người dịch video, tôi muốn kiểm tra khung hình mà không chạy nhận dạng, dịch hoặc tạo giọng đọc để chuẩn bị nhanh.

## Implementation Decisions

- Mở rộng giao diện và bộ phục vụ HTTP hiện có; không xây một ứng dụng web hoặc pipeline dịch riêng.
- Chỉ thay đổi bộ chỉnh của luồng một video. Luồng xử lý hàng loạt nằm ngoài phạm vi.
- Thông tin video phục vụ xem trước cần bao gồm kích thước và thời lượng. Tái sử dụng cơ chế kiểm tra video nguồn hiện có.
- Bổ sung khả năng lấy ảnh tại một thời điểm trong video nguồn local. Hợp đồng yêu cầu gồm video và thời điểm hợp lệ; phản hồi là ảnh hoặc lỗi rõ ràng. Không cho đọc file ngoài vùng video nguồn được phép.
- Thanh thời gian có phạm vi theo thời lượng video, hiển thị thời điểm đã chọn. Bắt đầu từ đầu video khi chưa có lựa chọn.
- Cập nhật ảnh trong lúc kéo. Có thể gộp các yêu cầu liên tiếp để tránh trích xuất dư thừa; chỉ kết quả tương ứng video và lựa chọn mới nhất được phép hiển thị.
- Khi đổi video hoặc tham số dựng chữ, phản hồi cũ không được ghi đè trạng thái mới. Phân biệt trạng thái đang tải, đã tải và lỗi; không trình bày ảnh cũ như kết quả đã tải cho lựa chọn mới.
- Dựng phụ đề mẫu ở kích thước video nguồn bằng bộ dựng phụ đề hiện có rồi thu toàn bộ lớp ảnh theo cùng tỉ lệ. Giữ quy tắc chữ hoa vàng, viền đen, font, cỡ chữ, căn giữa, tối đa hai dòng và vùng an toàn như khi xuất.
- Phụ đề mẫu đại diện cho một lượt hiện phụ đề Việt. Nếu không vừa, báo lỗi để người dùng sửa câu hoặc tham số; không âm thầm cắt chữ hay thu nhỏ chữ. Không cần mô phỏng toàn bộ chuỗi các lượt hiện của câu dịch dài.
- Kéo phụ đề chỉ đổi vị trí dọc, giữ căn giữa ngang. Vị trí tiếp tục biểu diễn mép dưới khối phụ đề theo tỉ lệ chiều cao tính từ đỉnh. Kéo và thanh trượt dùng chung giá trị, cùng giới hạn hợp lệ hiện có.
- Vị trí giữ cố định cho toàn video. Thay thời điểm xem trước không tạo vị trí riêng theo cảnh.
- Nội dung phụ đề mẫu chỉ phục vụ xem trước; không được dùng làm đầu vào dịch, giọng đọc hoặc phụ đề xuất.
- Giữ bộ chọn giọng, tốc độ và âm lượng hiện có. Không thay đổi mặc định hoặc ý nghĩa tốc độ đọc.
- Lưu trạng thái trong bộ nhớ trang theo định danh video: vị trí phụ đề, kiểu chữ, cỡ chữ, giọng đọc, tốc độ, âm lượng giọng Việt và âm lượng gốc. Có thể giữ thêm thời điểm và câu mẫu để khôi phục khung đang kiểm tra. Không lưu bền qua lần tải lại trang.
- Khi gửi yêu cầu chạy, lấy tham số của video đang chọn. Giữ nguyên hợp đồng và xử lý lỗi của luồng dịch hiện có.
- Xem trước chỉ cần đọc thông tin video, lấy ảnh và dựng phụ đề mẫu; không nạp hoặc chạy các model nhận dạng, dịch hay giọng đọc.

## Testing Decisions

- Ranh giới kiểm thử chính được đề xuất là hành vi Web UI qua trình duyệt, nối tới máy chủ local và dùng video fixture ngắn. Đây là điểm cao nhất kiểm tra được cả thao tác, ảnh trả về và tham số gửi chạy. Chưa có bộ kiểm thử Web UI trong repo; chỉ thêm khả năng chạy kiểm thử cần thiết, không tạo một giao diện nghiệp vụ song song dành riêng cho test.
- Kiểm tra hành vi quan sát được, không kiểm tra tên biến JavaScript, cấu trúc DOM ngẫu nhiên hoặc số lần gọi hàm nội bộ.
- Dùng fixture có các cảnh màu hoặc dấu hiệu khác nhau tại những thời điểm biết trước để xác nhận kéo thời gian lấy đúng cảnh, thay vì chỉ xác nhận có ảnh trả về.
- Kiểm tra video dọc và ngang: tỉ lệ đúng, kéo phụ đề và thanh trượt đồng bộ, giữ vị trí khi đổi cảnh, font và cỡ chữ tác động đúng lớp phụ đề.
- Dùng phản hồi trễ có kiểm soát để kiểm tra kéo nhanh hoặc đổi video không làm xuất hiện kết quả cũ. Không dựa vào thời gian chờ ngẫu nhiên.
- Kiểm tra câu mẫu có dấu và hai dòng; đối chiếu lớp chữ với đầu ra từ bộ dựng phụ đề hiện có tại cùng kích thước và tham số. Tái sử dụng kiểm thử ảnh và vùng an toàn bằng unittest/Pillow của bộ phụ đề gọn; chỉ bổ sung kiểm tra mức thấp nếu ranh giới trình duyệt không xác minh được chính xác ảnh.
- Kiểm tra lỗi câu quá dài, vị trí không đủ chỗ, video không hợp lệ và lỗi lấy ảnh được hiển thị rõ ràng; không cho truy cập file ngoài vùng nguồn.
- Kiểm tra đổi qua lại hai video khôi phục thiết lập riêng, video mới dùng mặc định và tải lại trang đặt lại trạng thái.
- Kiểm tra yêu cầu chạy chứa đúng vị trí, font, cỡ chữ, giọng, tốc độ và âm lượng đang chọn; không dùng nội dung câu mẫu. Quan sát yêu cầu tại ranh giới HTTP, không chạy model để kiểm thử giao diện.
- Chạy lại các kiểm thử dựng phụ đề và CLI liên quan để bảo đảm thay đổi xem trước không làm đổi hành vi xuất hiện có. Xác minh trực quan trên video thật trong repo trước khi hoàn tất triển khai.
- Người dùng đã yêu cầu triển khai ngay; phạm vi kiểm thử trên được dùng cho lần triển khai này.

## Out of Scope

- Khung xem trước và bộ chỉnh cho xử lý hàng loạt.
- Thay đổi vị trí phụ đề theo từng đoạn hoặc tự chọn vị trí bằng OCR.
- Kéo ngang, đổi căn lề, thêm màu chữ hay hiệu ứng mới.
- Tạo trước bản dịch thật, đồng bộ phụ đề thật với giọng đọc hoặc biên tập nội dung dịch trong khung xem trước.
- Nghe thử áp dụng tốc độ hoặc âm lượng đã chọn; thay đổi chức năng nghe thử hiện có.
- Lưu cấu hình qua lần tải lại trang, preset lâu dài hoặc đồng bộ giữa thiết bị.
- Đổi pipeline nhận dạng, dịch, giọng đọc, chia lượt hiện hoặc xử lý hàng loạt.
- Tải video từ URL, hỗ trợ thêm định dạng hoặc xây trình phát/chỉnh sửa video đầy đủ.

## Further Notes

- Các lựa chọn sản phẩm trên được tổng hợp từ cuộc thảo luận ngày 2026-11-21. Người dùng đã chốt phạm vi một video, vị trí cố định, kéo trực tiếp kèm thanh trượt, câu mẫu có thể sửa, cập nhật ảnh trong lúc kéo và giữ tham số riêng trong phiên.
- Đặc tả đã được chốt để triển khai theo yêu cầu tiếp tục của người dùng; không cần triage bổ sung.
- Không cần ADR mới: thay đổi này mở rộng bộ chỉnh hiện có, chưa đặt ra quyết định kiến trúc khó đảo ngược.

## Comments

- 2026-11-21: Người dùng yêu cầu triển khai ngay. Chuyển sang ready-for-agent và triển khai theo phạm vi đã thống nhất.

- 2026-11-21: Đã triển khai khung xem trước, API ảnh thật/phụ đề và trạng thái từng video. Kết quả kiểm chứng nằm trong validation/report.md; 5 lỗi CLI đã được tái hiện trên HEAD.
