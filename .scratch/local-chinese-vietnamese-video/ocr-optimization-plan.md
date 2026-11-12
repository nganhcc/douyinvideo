# Kế hoạch tối ưu OCR

Ngày: 2026-11-12. Phạm vi: nút thắt OCR của ticket 07, giữ các yêu cầu nội dung và bố cục của ticket 04–05.

## Mục tiêu và giới hạn

- Giảm thời gian OCR trên video thực `inputs/1.mp4`, báo tiến độ để người dùng biết chương trình đang hoạt động.
- Giữ Qwen3 8B, model OCR local hiện có, Mai Anh 1,6× và lệnh chạy hiện tại.
- Không sửa hoặc dừng tiến trình người dùng đang chạy. Thay đổi chỉ áp dụng cho lượt chạy mới.
- Không lấy việc tạo được MP4 làm bằng chứng OCR đúng; không tự đóng ticket 04–07 sau tối ưu.

## Bằng chứng ban đầu

Lượt chạy được quan sát mất khoảng 19 phút để ghi 140 frame, tới giây 4,63 trong video 49,805 giây. Tiến trình OCR còn dùng khoảng 108% CPU. Đây là số đo trong một lượt chạy, không phải benchmark có kiểm soát.

`subtitle_ocr.py` gọi pipeline phát hiện và nhận dạng toàn ảnh với từng frame khác byte. Cache hiện yêu cầu frame hoặc cả batch nhận dạng giống từng byte; nền chuyển động và nhiễu nén làm giảm khả năng tái sử dụng. `translate_video.py::run` giữ stdout/stderr đến khi subprocess kết thúc nên chỉ thêm print trong OCR chưa đủ để người dùng thấy tiến độ.

## Trình tự triển khai

### 1. Đo chuẩn và hiển thị tiến độ

- Đo riêng thời gian giải mã, phát hiện vùng chữ, nhận dạng chữ và ghi dữ liệu; đếm số lần suy luận, cache hit, frame đã xử lý.
- Ghi log tiến độ có giới hạn tần suất khoảng 5 giây: công đoạn, frame/tổng frame, thời gian video đã kiểm tra, thời gian thực và ETA sau khi đủ mẫu. Flush log ngay.
- Cho tiến trình cha chuyển tiếp tiến độ OCR khi đang chạy; giữ stdout JSON làm hợp đồng dữ liệu. Đọc các pipe đồng thời để tránh deadlock, giữ timeout và cơ chế dừng cả nhóm tiến trình.
- Benchmark một số đoạn ngắn có lời, đổi câu và chuyển cảnh ở đầu/giữa/cuối video. Dùng cùng đoạn và cấu hình cho trước/sau; lưu kết quả OCR tham chiếu để không phải chạy lại baseline dài nhiều lần.
- Thử cấu hình luồng CPU trên cùng mẫu và giữ cấu hình thực sự nhanh hơn; không giả định CPU dùng nhiều hơn sẽ nhanh hơn. Không benchmark nặng song song với lượt người dùng đang chạy.

### 2. Giảm lượt nhận dạng trước, giữ detector mỗi frame

- Dùng vùng chữ do detector trả về để ghép vùng tương ứng giữa các frame. Khi triển khai phải kiểm tra đúng hành vi crop, resize, padding và batch của runtime local.
- Thử cache từng crop giống hệt với chuẩn hóa đầu vào và cách gọi recognizer ổn định. Cách cũ cache nguyên batch không được thay trực tiếp bằng cache từng crop nếu padding phụ thuộc batch; đối chiếu kết quả trên cùng input trước khi bật.
- Sau đó thử so sánh thay đổi gần đúng trên crop đã căn chỉnh để chống nhiễu nén. Không dùng so sánh cả ảnh hoặc chỉ một điểm hash để quyết định chữ không đổi.
- Khi khác biệt không chắc chắn, vùng dịch chuyển, đổi số dòng hoặc độ tin cậy thấp: nhận dạng lại. Có lượt nhận dạng lại định kỳ để chặn kết quả cũ bị giữ mãi.
- Giới hạn RAM cache và giữ một bản ghi cho mỗi timestamp như hợp đồng hiện tại. Cache gần đúng chỉ được bật mặc định sau cổng kiểm chứng chất lượng.

### 3. Giảm diện tích và số lượt phát hiện

- Chỉ làm khi bước 2 vẫn chưa đạt mục tiêu tốc độ. Xác lập vùng ứng viên bằng phát hiện toàn ảnh và bằng chứng theo thời gian/lời thoại; không mặc định chữ ở đáy là phụ đề.
- Kiểm tra vùng có biên dự phòng trên từng frame. Tái quét toàn ảnh khi chuyển cảnh, mất dấu, chữ gần biên, thay đổi đáng ngờ bên ngoài vùng và theo chu kỳ bảo vệ.
- Giữ tọa độ theo khung hình gốc. Khi chưa đủ bằng chứng về vùng phụ đề hoặc video không có phụ đề, tiếp tục đường quét toàn ảnh.
- ROI và quét toàn ảnh định kỳ vẫn có nguy cơ bỏ sót chữ mới ngoài vùng. Đo bằng mẫu có phụ đề đổi vị trí; chưa đạt thì giữ detector toàn ảnh làm mặc định.
- Quét thích ứng 3–5 fps và kiểm tra dày quanh chuyển câu là thử nghiệm sau cùng, không phải thay đổi mặc định ban đầu. Việc kiểm tra dày không khôi phục được câu ngắn đã lọt hoàn toàn giữa hai mẫu; phải có kiểm tra thay đổi trên từng frame và ca kiểm chứng câu ngắn.

### 4. Kiểm chứng và chốt cấu hình

- Chạy bộ test CLI hiện có và bổ sung ca hành vi: câu giữ nguyên trên nền chuyển động, đổi một ký tự/dấu câu, câu rất ngắn, hai dòng, đổi vị trí, chuyển cảnh, mất/xuất hiện lại phụ đề, chữ trong cảnh và video không phụ đề.
- Với crop/cache chính xác: đối chiếu kết quả với baseline trên cùng frame. Với cache gần đúng/ROI: kiểm tra riêng nội dung, vùng và thời điểm thay đổi bằng ground truth đã đọc thủ công; sự giống nhau với baseline không tự chứng minh đúng.
- Với toàn luồng: chạy cùng CLI trên video thực, kiểm tra vị trí phụ đề Việt trước/trong/sau chuyển câu và giữ hành vi đối chiếu lời thoại. Nếu bước đối chiếu ASR/OCR từ chối nội dung, báo riêng lỗi đó; không bỏ kiểm tra để đạt MP4.
- Ghi thời gian OCR, tổng thời gian, số lần detector/recognizer, RAM tiến trình và điều kiện máy. Chạy benchmark trước/sau tuần tự, tránh so hai lượt có tải máy khác nhau.
- Mục tiêu thử nghiệm: OCR nhanh hơn ít nhất 5× trên các đoạn thực đại diện và không có hồi quy nội dung/vị trí trong bộ kiểm chứng. Đây là mục tiêu để quyết định, chưa phải cam kết. Nếu không đạt, ghi số đo và nút thắt còn lại.
- Mốc sau khi mẫu ngắn đạt: chạy trọn video 49,805 giây. Video thực khoảng 300 giây là cổng tiếp theo của ticket 07, không suy ra từ phép thử clip ngắn hay nền tĩnh.

## Cách chia công việc

1. Đo thời gian + log trực tiếp + baseline ngắn.
2. Tối ưu recognizer/cache, giữ detector từng frame; kiểm chứng và đo lại.
3. ROI/quét thích ứng chỉ khi số đo cho thấy cần thiết; kiểm chứng riêng trước khi bật.
4. Chạy video thực trọn vẹn, cập nhật hướng dẫn và bằng chứng ticket 07.

Mỗi bước giữ đường chạy đầy đủ để đối chiếu và có thể tắt tối ưu mới. Dừng mở rộng khi đạt mục tiêu trên mẫu đại diện và không có hồi quy đã biết; không thêm batch processing, đổi model hay thay đổi dịch/TTS trong hạng mục này.
