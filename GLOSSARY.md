# Dịch video Trung–Việt

Các thuật ngữ dùng khi thảo luận việc chuyển lời thoại và phụ đề tiếng Trung sang tiếng Việt.

## Language

**Lời thoại gốc**:
Lời nói tiếng Trung nghe được trong video, bao gồm lời dẫn và hội thoại.

**Bản dịch web**:
Bản tiếng Việt theo từng đoạn **lời thoại gốc**, do mô hình dịch trên web trả về và được người dùng đưa vào pipeline để tạo **giọng đọc Việt** và **phụ đề Việt**.

**Tác vụ bản dịch web**:
Một lượt xử lý một video nguồn, từ nhận dạng **lời thoại gốc** để tạo yêu cầu dịch đến xuất video bằng **bản dịch web**, kể cả khi cần bổ sung hoặc rút gọn câu dịch.

**Phụ đề gốc**:
Chữ tiếng Trung xuất hiện theo thời gian để thể hiện lời thoại trong video.

**Chữ trong cảnh**:
Chữ xuất hiện trên vật thể hoặc nội dung được quay, như biển hiệu và trang web; khác với phụ đề gốc.

**Phụ đề Việt**:
Bản dịch tiếng Việt được hiển thị thành chữ theo thời gian trong video.

**Lượt hiện phụ đề Việt**:
Một phần của phụ đề Việt xuất hiện trong một khoảng thời gian liên tục, trước khi được thay bằng phần tiếp theo.

**Tiếng trong phụ đề Việt**:
Đơn vị chữ được phân cách bằng khoảng trắng khi đếm độ dài một lượt hiện; ví dụ “Việt Nam” gồm hai tiếng.

**Giọng đọc Việt**:
Lời nói tiếng Việt đọc nội dung đã dịch cho video.

**Căn giọng đọc Việt**:
Xác định thời điểm phát từng đoạn **giọng đọc Việt** theo **lời thoại gốc**, sao cho các đoạn giữ đúng thứ tự, không chồng nhau và nằm trong thời lượng video.

**Thiết lập xuất theo video**:
Các lựa chọn về **giọng đọc Việt**, âm lượng và cách trình bày **phụ đề Việt** dùng để xuất một video.

**Vị trí phụ đề cố định**:
Tọa độ mép dưới khối phụ đề Việt, do người dùng chọn trước khi chạy (tham số `--subtitle-position`, tỉ lệ 0–1 tính từ đỉnh khung hình xuống) và giữ nguyên cho toàn bộ video. Thay thế cho cơ chế định vị bằng OCR trước đây.

**Khung xem trước phụ đề**:
Khung hiển thị ảnh tại thời điểm được chọn trong video nguồn, có phụ đề mẫu phủ lên để kiểm tra cách trình bày trước khi xử lý video.

**Phụ đề mẫu**:
Nội dung do người dùng nhập để kiểm tra vị trí, kiểu chữ, cỡ chữ và cách xuống dòng trong khung xem trước phụ đề. Nội dung này không được đưa vào video xuất.

**File style dịch**:
File `translation_style.json` ở repo root, lưu xưng hô cố định, thuật ngữ Trung–Việt cố định và ví dụ dịch mẫu, dùng để giữ nhất quán văn phong giữa các câu trong một video và giữa các video khác nhau.

**Lượt biên tập**:
Lượt gọi model thứ hai sau khi dịch đúng nghĩa, viết lại câu Việt cho tự nhiên như người bản ngữ, không đổi nghĩa.
