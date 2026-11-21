# Kế hoạch sửa lỗi phụ đề vượt vùng an toàn

Status: ready-for-agent

Kế hoạch đã được người dùng cho phép triển khai. Đã sửa lỗi vùng an toàn; kết quả chạy lại và lỗi độc lập còn lại được ghi ở cuối tài liệu.

## Lỗi quan sát được

Người dùng chạy `inputs/1.mp4` và dừng sau OCR/dịch tại đoạn nguồn 0,00–5,68 giây: `Phụ đề vượt vùng an toàn`. Video đầu vào có độ phân giải 922×576. Lỗi xảy ra trong `subtitle_chunks()` khi thử dựng ảnh bằng `subtitle_image()`, trước khi tạo giọng và nhận dạng lại giọng Việt của đoạn đầu.

Log không chứa bản dịch cụ thể gây lỗi. Repro bên dưới xác nhận cùng cơ chế và thông báo bằng một cụm tiếng Việt hợp lệ, không khẳng định đây là nguyên văn bản dịch của lượt chạy người dùng.

## Nguyên nhân và bằng chứng

- Font hiện tại tại độ cao 576 là 13 px; chiều cao dòng đang ước lượng bằng `round(font.size * 1.35)` = 18 px.
- Dựng `CẤP ĐỘ ĐIỆN ẢNH` bằng Arial Bold, `anchor='mt'`, viền 2 px: mốc đáy cho phép 524, y đặt chữ 506, alpha bbox thực `(401, 505, 521, 525)`. Mép dưới vượt 1 px dù chiều ngang nằm trong lề an toàn `(56, 866)`.
- Bỏ viền trong phép đo đối chứng thì bbox kết thúc ở 523 và vừa vùng. Giữ viền, đổi sang mốc phụ đề gốc `above=450` thì bbox kết thúc ở 442, vượt đáy cho phép 441 đúng 1 px.
- Tái hiện ba lần với mỗi cách đặt, cùng kết quả. Vì vậy thiếu chiều cao cho nét chữ/viền là cơ chế đã xác nhận; lỗi không phụ thuộc riêng mốc OCR hoặc chiều rộng câu.
- Kiểm tra trước đây dùng nhiều cụm không dấu nên chưa bao phủ tổ hợp dấu tiếng Việt, chữ số và viền ở font nhỏ.

Lệnh tái hiện nhanh đã chạy; hiện trả lỗi `RuntimeError: Phụ đề vượt vùng an toàn`:

```sh
cd /Users/nganh.cc/ttvideo
.venv-voice/bin/python - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
from translate_video import subtitle_chunks
with TemporaryDirectory() as directory:
    print(subtitle_chunks('Cấp độ điện ảnh', 922, 576,
                          Path(directory), 0, None))
PY
```

## Các bước triển khai

1. **Thêm regression test trước sửa.** Dùng cụm `Cấp độ điện ảnh` qua đường gọi `subtitle_chunks()` → `subtitle_image()` ở 922×576, cả đặt gần đáy và `above=450`. Đọc alpha bbox ảnh đầu ra để kiểm tra đầy đủ nét chữ và viền nằm trong vùng cho phép. Thêm biến thể chữ số `95 phút điện ảnh`, dấu tiếng Việt và hai dòng.
2. **Sửa phép đo và đặt khối chữ.** Đo bbox thật với đúng font, nội dung viết hoa, anchor, khoảng cách dòng và viền dùng lúc vẽ. Tính điểm đặt để toàn khối nằm trong lề và mép dưới cho phép. Giữ font bằng 50% cỡ cũ, tối đa bốn tiếng, màu/kiểu chữ và mốc vị trí ổn định suốt câu. Việc chia chữ tiếp tục độc lập với tạo giọng liền câu.
3. **Đồng bộ kiểm tra chỗ trống.** Phần dự trữ hai dòng và quyết định fallback trong `process()` phải dùng cùng phép đo với renderer. Nếu phía trên thiếu chỗ thực, dùng vị trí gần đáy cho cả câu theo chính sách đã có. Khi vẫn không bố trí được, thông báo cần có bbox, vùng cho phép và cỡ font cùng khoảng nguồn để chẩn đoán được.
4. **Kiểm chứng tự động.** Chạy regression, bộ phụ đề gọn và các test CLI về chuyển lượt, vị trí cố định, fallback, video dọc/ngang/vuông. Chạy bộ `unittest discover` sau khi các kiểm tra hẹp qua. Giữ bằng chứng MP4 có đủ hình/âm thanh và không chồng lượt chữ.
5. **Chạy lại đầu vào thật.** Chạy đúng video `inputs/1.mp4`, ghi log và xuất sang tên đầu ra chưa tồn tại. Kiểm tra đoạn đầu 0–5,68 giây và frame quanh ranh giới đổi chữ; đối chiếu dấu/viền, khoảng hở với phụ đề gốc, giọng liền câu và chữ theo lời đọc. Giải mã toàn MP4 và kiểm tra kích thước/thời lượng đầu ra.

## Điều kiện hoàn tất

- Repro bốn tiếng có dấu ở đúng độ phân giải người dùng chạy qua; bbox có cả viền nằm trong vùng an toàn.
- Các cỡ khung và trường hợp hai dòng/fallback liên quan vẫn qua kiểm tra.
- Cỡ chữ 50%, giới hạn bốn tiếng và giọng liền câu được giữ nguyên.
- Lượt chạy lại video thật hoàn tất hoặc ghi rõ một lỗi độc lập mới nếu còn xuất hiện ở bước sau; không coi riêng unit test là bằng chứng toàn luồng đã đạt.

## Phạm vi

Thay đổi tập trung vào hình học dựng chữ và phần kiểm tra chỗ đặt liên quan. Tối ưu OCR, cảnh báo ccache, chất lượng dịch và thuật toán căn thời gian lời đọc không thuộc bản sửa này. Cảnh báo ccache không phải lỗi kết thúc trong log đã cung cấp.

## Kết quả triển khai

- Đã sửa `subtitle_image()` để đo bbox với đúng anchor và viền 2 px, tính điểm đặt từ mép dưới của khối chữ thực, đồng thời dự trữ chiều cao gồm dấu/viền và khoảng cách giữa hai dòng. Cỡ font không thay đổi so với yêu cầu 50%.
- `process()` dùng kết quả kiểm tra chỗ trống của renderer; khi thiếu chỗ phía trên, thử lại toàn bộ các lượt của câu ở vị trí gần đáy. Thông báo lỗi hình học kèm bbox, vùng cho phép và cỡ font.
- Repro tại 922×576 đã qua: alpha bbox `Cấp độ điện ảnh` gần đáy là `(401, 504, 521, 524)`; với `above=450` là `(401, 421, 521, 441)`. Cả hai đều vừa mép dưới cho phép; [ảnh dựng đã xem](validation/layout-fix-caption.png).
- Đã thêm regression ở mức renderer/chia lượt với dấu Việt, chữ số, hai dòng, và CLI tại đúng độ phân giải người dùng. [12 kiểm tra tập trung](validation/layout-fix-focused.log) qua; [toàn bộ 82 kiểm tra](validation/layout-fix-tests.log) hoàn tất trong 107,489 giây: 77 qua, 5 test model thật chưa bật.
- [Chạy lại video thật](validation/layout-fix-real-run.log): dùng đúng `inputs/1.mp4`, đường xuất `outputs/1-vi-small.mp4`. Hai đoạn nguồn 0,00–5,68 và 5,68–11,10 giây đã qua cả dựng chữ, tạo giọng và căn mốc; lỗi vùng an toàn cũ không còn xuất hiện.
- Chương trình dừng ở lỗi độc lập: `Căn phụ đề 11.10–16.88s: Mốc từng tiếng của giọng Việt không hợp lệ`. Tổng thời gian 108,162 giây. File MP4 chưa được công bố; chưa thể kiểm tra frame/giải mã/nghe nghiệm thu toàn video. Cần chẩn đoán riêng dữ liệu mốc nhận dạng tiếng Việt ở đoạn này; không thay thuật toán căn thời gian trong bản sửa hình học.
