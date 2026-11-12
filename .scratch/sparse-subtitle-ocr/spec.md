# Kế hoạch triển khai OCR thưa cho phụ đề

Status: ready-for-agent

Resolution: completed
Completed: 2026-11-12

## Kết quả cần có

Lệnh dịch hiện tại dùng OCR hai mẫu đầu lời thoại và một mẫu mỗi30giây để ước lượng vị trí phụ đề. Các câu Việt dùng vị trí đã biết, không cần OCR riêng cho mỗi câu. OCR nội dung chỉ lấy thêm tối đa ba frame trên toàn video; nếu chưa đủ căn cứ thì dùng ASR. Giữ Qwen3 8B, Mai Anh1,6× và xử lý local.

Quyết định sản phẩm nằm tại [thiết kế đã chốt](../local-chinese-vietnamese-video/approximate-subtitle-placement.md). Tài liệu này là kế hoạch cho thay đổi mới, chưa phải bằng chứng code hiện tại đã thực hiện. Khi triển khai phải cập nhật trực tiếp các yêu cầu xung đột trong spec/ticket cũ; không đóng các ticket cũ chỉ vì hạng mục này hoàn thành.

## Các yêu cầu đã chốt

- Chấp nhận chồng chữ gốc/chữ trong cảnh giữa hai lần quét; không còn bảo đảm không che chữ trên mọi frame.
- Giữ vị trí ổn định suốt một câu Việt, kể cả câu đó chia thành nhiều lượt chữ. Chỉ áp dụng vị trí cập nhật cho câu kế tiếp; vẫn giữ hai dòng, chữ trong khung và câu Việt không chồng nhau về thời gian.
- Chưa có vị trí đáng tin: dùng gần đáy trong lề an toàn. Mẫu sau không tìm được vị trí mới: giữ vị trí hợp lệ trước đó.
- Không đủ bằng chứng OCR để sửa lời thoại hoặc có bất đồng: giữ ASR và tiếp tục. Không dịch chữ trong cảnh thành lời thoại; chỉ sửa ký tự ASR khi có bằng chứng đủ mạnh, không bắt buộc sửa cho bằng được.
- Không tăng số mẫu vô hạn, quét toàn bộ frame hoặc tái chạy OCR toàn video khi thiếu bằng chứng. Lỗi OCR đơn lẻ dùng fallback; lỗi không có lời thoại dùng được, model ASR/dịch/giọng không chạy hoặc file đầu ra hỏng vẫn báo lỗi thật.

## Thiết kế thực hiện

### 1. Lập danh sách mẫu sau ASR

- Dùng timestamp lời thoại đã kiểm tra hợp lệ; mẫu đầu tại khoảng0,5giây và2giây sau bắt đầu đoạn lời thoại đầu, giới hạn trong thời lượng video.
- Thêm các mốc30,60,90…giây còn nằm trong video. Loại timestamp/frame trùng, xử lý clip rất ngắn và video nhịp hình biến đổi theo timestamp thực.
- Đọc độ tin cậy token ASR để chọn đoạn cần hỗ trợ; ưu tiên đoạn kém chắc chắn nhất và chọn tối đa ba frame bổ sung cho toàn video. Tái sử dụng mẫu định vị đã nằm trong đoạn trước khi thêm mẫu. Không đủ token độ tin cậy thì giữ ASR, không mở rộng quét toàn video.
- Gộp thành một manifest tạm có phiên bản, timestamp và mục đích mẫu; không truyền danh sách lớn qua chuỗi shell. Danh sách có trần theo thời lượng và ngân sách; việc thiếu bằng chứng về sau không tự tăng trần.

### 2. Worker OCR chỉ suy luận các mẫu đã chọn

- Giữ model PaddleOCR hiện có, nạp một lần. Có thể giải mã tuần tự để giữ pixel/timestamp; chỉ gọi detector/recognizer ở frame đã chọn. Đo chi phí giải mã trước khi thêm tối ưu seek.
- Worker trả dữ liệu chỉ cho frame thực sự OCR, kèm phạm vi lấy mẫu và thống kê; không nhân kết quả ra thành bằng chứng quan sát từng frame.
- Giữ stdout dữ liệu tách với stderr tiến độ. Hiển thị số mẫu hoàn tất/tổng mẫu, thời gian OCR và số mẫu bổ sung. Giữ timeout hữu hạn và cơ chế Ctrl+C dừng cả nhóm tiến trình.
- Kiểm tra manifest, số lượng, timestamp và lỗi worker. Timeout mặc định `min(172800, 60 + 30 × số mẫu yêu cầu)` giây, giữ override `TTVIDEO_OCR_TIMEOUT` hữu hạn trong `(0,172800]`. Mẫu không sử dụng được không được làm tăng vòng tìm kiếm; thiếu runtime/model OCR, worker lỗi/timeout, JSON sai/rỗng/không đọc được đều ghi log và fallback. Ctrl+C vẫn hủy và dừng nhóm tiến trình.

### 3. Tách vị trí ước lượng khỏi bằng chứng nội dung

- Thay việc yêu cầu OCR khớp lặp trên nhiều frame bằng đánh giá ứng viên từ mẫu hiện có: chữ Trung, vùng ảnh và tương quan với lời thoại. Không thấy ứng viên đủ căn cứ thì fallback, không coi mọi chữ đáy là phụ đề.
- Lưu các mốc vị trí theo thời gian nguồn. Câu Việt chọn vị trí hợp lệ gần nhất không muộn hơn đoạn nguồn tương ứng; trước mốc đầu tiên dùng mặc định. Giữ vị trí đó cho toàn câu Việt.
- Bỏ kiểm tra va chạm bắt buộc với mọi box ở mọi khoảng cue; vẫn kiểm tra kích thước chữ đã render và lề khung. Vùng nguồn quá cao không đủ chỗ đặt chữ thì dùng mặc định thay vì lỗi định vị.
- Đối chiếu lời thoại sử dụng mọi mẫu có timestamp thực, kể cả mẫu định vị; thiếu mẫu không được coi là phụ đề không tồn tại. Chỉ sửa ký tự ASR có confidence token hữu hạn dưới0,3 khi ít nhất hai timestamp OCR thực đồng ý, confidence OCR trong[0,9;1], vùng khớp lời thoại và các ký tự còn lại đồng ý. Không cần quan sát vắng phụ đề ở frame khác. Thiếu dữ liệu/token hợp lệ, OCR bất đồng hoặc chỉ một mẫu thì giữ ASR. Không sửa theo chữ trong cảnh.
- Chỉ hạ các lỗi thuộc OCR/đối chiếu sang fallback, không bọc toàn pipeline bằng catch-all rồi thông báo thành công.

## Thứ tự ticket

1. `issues/01-sampled-ocr-worker.md`: manifest, lịch mẫu, worker suy luận hữu hạn, thống kê.
2. `issues/02-estimated-subtitle-placement.md`: vị trí ước lượng và fallback bố cục. Phụ thuộc01.
3. `issues/03-bounded-content-corroboration.md`: OCR nội dung có ngân sách, fallback ASR, cập nhật spec/hướng dẫn và kiểm thử cũ. Phụ thuộc02.
4. `issues/04-real-video-validation.md`: đo video thật và review thay đổi. Phụ thuộc03.

Các thay đổi cùng luồng OCR được tích hợp tuần tự trên nhánh integration hiện có. Không thêm giao diện, batch processing, cloud hay đổi model trong hạng mục này.

## Kiểm chứng qua CLI đã thống nhất

- Video có phụ đề ổn định; intro chưa có chữ; không có phụ đề; chữ trong cảnh trông giống phụ đề.
- Phụ đề đổi vùng giữa hai mốc: vị trí Việt không đổi giữa câu; câu sau mốc cập nhật có thể dùng vị trí mới. Không yêu cầu tránh được mọi lần che chữ gốc.
- OCR rỗng, không nhận dạng được, timeout hoặc mẫu không đáng tin: vẫn tạo được video bằng vị trí mặc định/cũ và ASR khi các phần bắt buộc khác hoạt động.
- Nhiều đoạn lời thoại kém chắc chắn: ngân sách bổ sung vẫn tối đa ba frame; OCR không giúp thì tiếp tục ASR. Mẫu đủ căn cứ vẫn có thể sửa đúng ký tự không chắc chắn.
- Clip ngắn, mốc trùng, dọc/ngang/vuông và timestamp biến đổi; kiểm tra chữ Việt trong khung, hai dòng và không chồng câu.
- Giữ các kiểm thử lỗi thật: thiếu ASR/Qwen/TTS, đầu vào hỏng, lỗi ghép, đầu ra đã tồn tại, timeout/Ctrl+C và không để tiến trình con còn sót.
- Chỉ kiểm thử ở lệnh dịch video công khai đã thống nhất. Bộ đếm mẫu/log là hợp đồng ngân sách và phạm vi quan sát, không khóa tên hàm, prompt hoặc bố cục module.

## Đo tốc độ và điều kiện hoàn tất

- Chạy cùng `inputs/1.mp4`49,805giây,1494frame. Dự kiến ba mẫu định vị, tối đa ba mẫu bổ sung. Chạy tuần tự khi không có tác vụ OCR khác; đầu ra dùng tên riêng, không ghi đè file của người dùng.
- Ghi số mẫu được yêu cầu/thực hiện, thời gian nạp model, OCR, ASR, dịch, TTS, ghép và tổng thời gian; ghi RAM quan sát và điều kiện tải máy.
- Dự toán riêng OCR25–65giây, mục tiêu kiểm chứng ban đầu dưới90giây trên video này. Đây không phải SLA; nếu vượt thì đo lại công đoạn gây chậm, không che số đo hoặc nới ngân sách ngầm.
- Không chạy lại baseline từng frame nhiều giờ chỉ để lấy tỷ lệ. Dùng dữ liệu đã đo cho tham chiếu và ghi rõ đó là phép ngoại suy. Chỉ gọi tỷ lệ tổng thời gian là số đo khi có hai lượt toàn luồng hoàn tất tương ứng.
- Giải mã MP4, kiểm tra thời lượng/âm thanh và ảnh quanh mốc đổi vị trí. Đối chiếu lời thoại/bản dịch trên các đoạn OCR đã hỗ trợ; không coi MP4 giải mã được là đã nghiệm thu toàn bộ nội dung.
- Sau video50giây, thử lịch mẫu/giới hạn trên video khoảng300giây; nếu chưa có fixture thực đại diện thì ghi rõ chưa chứng minh workload đó, không tự đóng ticket07 cũ.
- Hoàn tất hạng mục khi CLI dùng đúng lịch/ngân sách, fallback đúng lựa chọn, các kiểm thử liên quan đạt và có số đo video thật cùng hạn chế được ghi lại. Nếu video thật thất bại ở phần khác, báo riêng và chưa tuyên bố toàn luồng hoàn tất.

## Hoàn tất integration

- 2026-11-12: Bốn ticket triển khai đã tích hợp; review hai trục hoàn tất, finding P2 sửa tại `01fc98e` và reviewer xác minh lại. Xem [review](review.md).
- Kiểm chứng video thật: 6 mẫu OCR, 49,306 giây OCR và 145,763 giây toàn luồng; file giải mã được, ảnh/âm thanh được kiểm tra theo báo cáo. Không thay Qwen3:8b hoặc Mai Anh 1,6×. Giới hạn kiểm chứng nội dung và video thực 300 giây vẫn được giữ; không đóng các ticket gốc.
