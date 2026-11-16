# Yêu cầu dịch video Trung–Việt

## Trạng thái

Các yêu cầu sản phẩm bên dưới đã được người dùng xác nhận qua các vòng thảo luận. Bộ model trong `docs/research/local-models.md` là ứng viên để thử, chưa phải lựa chọn đã kiểm chứng toàn bộ. Người dùng đã yêu cầu thử giọng Mai Anh; các mẫu nghe nằm trong `outputs/voice-tests/mai-anh`. Chưa triển khai pipeline dịch video hoàn chỉnh.

## Các quyết định đã xác nhận

- Nội dung dịch ưu tiên lời nói tiếng Trung. Phụ đề Trung hỗ trợ đối chiếu khi nghe không rõ; không dịch chữ trong cảnh như biển hiệu hoặc trang web.
- Đầu ra có giọng đọc Việt là giọng chính, giữ giọng Trung nhỏ bên dưới. Giữ nhạc và âm thanh nền khi có thể.
- Giọng Việt bắt đầu trễ nhẹ so với lời gốc khi phù hợp. Độ trễ linh hoạt, ưu tiên đọc tự nhiên, giữ nghĩa và không để các câu giọng Việt nói chồng nhau. Được rút gọn cách diễn đạt, điều chỉnh nhịp đọc và tận dụng khoảng nghỉ.
- Phụ đề Việt nằm ngay trên vùng phụ đề Trung, không che chữ Trung. Cỡ chữ chọn theo kích thước khung hình và giữ ổn định trong từng video, tối đa hai dòng.
- Các câu phụ đề Việt xuất hiện lần lượt; có thể nối ngay nhau nhưng không cùng hiện hoặc chồng lên nhau.
- Phiên bản đầu phục vụ sử dụng cá nhân, nhận file video và xuất video hoàn chỉnh có giọng đọc và phụ đề Việt. Thiết kế hướng đến cả video ngắn và dài.
- Luồng nhận liên kết TikTok/YouTube và xử lý hàng loạt được bàn sau khi chốt luồng xử lý file.
- Không cần bước xem, duyệt và sửa thủ công trước khi xuất video (loại đề xuất Q10).
- Không đưa giao diện trình duyệt được đề xuất ở Q11 vào phạm vi hiện tại.
- Giọng đọc mong muốn: nữ, miền Bắc, nhịp nhanh tương tự video tham chiếu. Khoảng 1,5× là ước lượng của người dùng, chưa phải tốc độ đã đo hoặc thông số cố định.
- Phụ đề Việt cần nằm ngay trên phụ đề Trung, không chồng nhau và không tràn ra ngoài khung hình.
- Ưu tiên model miễn phí chạy local; chưa chọn model hoặc API cụ thể.
- Bản đầu chạy hoàn toàn local: tải model ban đầu, sau đó xử lý không gửi video đến dịch vụ ngoài; chấp nhận thời gian chờ (Q12).
- Phụ đề Việt chạy theo giọng Việt. Chấp nhận nội dung phụ đề Việt và Trung lệch nhau nhẹ do giọng Việt bắt đầu trễ (Q13).
- Dùng chữ vàng, đậm, viết hoa như mẫu; tối đa hai dòng. Chia câu dài thành các lượt hiện nối tiếp, giữ cỡ chữ ổn định thay vì liên tục thu nhỏ (Q14).
- Giữ thời lượng và nhịp hình gốc. Khi bản Việt dài, ưu tiên dịch gọn nhưng đủ ý, tận dụng khoảng nghỉ rồi tăng tốc đọc vừa phải; không kéo dài hình hoặc cắt mất ý để ép vừa (Q15).
- Phạm vi thời lượng hiện tại: ưu tiên video ngắn hơn hoặc bằng 1 phút; video người dùng thường xử lý dài tối đa khoảng 5 phút. Kiểm chứng video ≤ 1 phút trước, sau đó kiểm chứng video 5 phút; không đưa các mốc 10/60 phút của đề xuất Q20 vào phạm vi hiện tại.
- Bản đầu dùng một giọng nữ Bắc thống nhất, kể cả khi video có nhiều người nói; giữ đúng người nói qua nội dung và cách xưng hô. Dịch tự nhiên, không tự thêm bình luận (Q16).
- Video không có phụ đề Trung vẫn dịch từ lời nói; đặt phụ đề Việt gần đáy với khoảng cách mép an toàn. Khi có phụ đề Trung, đặt phía trên và giữ vùng hiển thị ổn định theo từng đoạn (Q17).
- Khi không nghe rõ đoạn quan trọng hoặc không thể căn vừa lời Việt: tự thử lại; nếu vẫn thất bại thì dừng xuất bản cuối và báo đoạn gặp lỗi. Không bịa lời, cắt mất ý hoặc cho các câu chồng nhau (Q18).
- Chạy bằng một lệnh nhận đường dẫn file đầu vào, tự xử lý và xuất MP4 có giọng đọc và phụ đề Việt. Giữ tỷ lệ khung hình và độ phân giải gốc khi phù hợp (Q19).
- Thử giọng Mai Anh trước. Nhịp đọc cần nhanh nhất có thể trong khi người nghe vẫn hiểu; tốc độ giữa các câu không được chênh lệch quá nhiều. Không khóa cứng ở 1,5×; mức nhanh và khoảng dao động chấp nhận được sẽ chọn bằng nghe thử.
- Sau khi nghe ba mẫu Mai Anh 1,5×/1,6×/1,7×, người dùng ban đầu chọn **Mai Anh ở 1,7×**, sau đó điều chỉnh nhịp mặc định thành **1,6×**. Hệ số này tính so với bản TTS gốc của phép thử, không phải giọng Trung hoặc video tham chiếu. Giữ nhịp quanh mức đã chọn và chỉ điều chỉnh nhẹ để căn câu; chưa chốt khoảng dao động bằng số.

## Video tham chiếu

- File: `/Users/nganh.cc/Downloads/snaptik.vn_7704696727432858898.mp4`.
- Metadata: thời lượng khoảng 6 phút 43 giây, 768 × 576, khung hình 4:3, khoảng 29,97 fps, video H.264 và âm thanh AAC; không có luồng phụ đề rời.
- Qua các khung hình lấy mẫu: phụ đề Việt màu vàng, chữ đậm viết hoa, nằm phía trên phụ đề Trung màu trắng gần đáy; có câu Việt xuống hai dòng. Chữ Trung trong sơ đồ vẫn được giữ nguyên.
- Đây là tham chiếu hình thức đầu ra, không phải nguồn nội dung cần dịch. Màu vàng, chữ đậm và viết hoa đã được xác nhận ở Q14.

## Các điểm cần kiểm chứng bằng mẫu thử

- Đã nghe thử và chọn Mai Anh 1,6×; cần kiểm chứng nhịp này khi căn câu trong video thực tế và giữ tốc độ tương đối đều.
- Đo lỗi nhận dạng tiếng Trung, bản dịch, thời gian chạy và bộ nhớ trên máy local.
- Kiểm tra phụ đề không chồng thời gian, không che phụ đề Trung và không vượt khung hình với cả video dọc và ngang.
- Kiểm tra cơ chế tự thử lại, báo lỗi và giữ đồng bộ âm thanh/phụ đề trên video ≤ 1 phút, sau đó video 5 phút.

## Giới hạn chưa được xác nhận

- Chưa cam kết hỗ trợ mọi định dạng hoặc thời lượng không giới hạn.
- Đã chọn giọng Mai Anh và nhịp mặc định 1,6× từ phép thử local. Các model ASR/dịch/OCR và thông số độ trễ, âm lượng, kích thước chữ vẫn cần kiểm chứng.

## Cập nhật 2026-11-16: bỏ định vị phụ đề bằng OCR, thêm xử lý hàng loạt

Người dùng đã thay đổi hai quyết định ở trên sau khi dùng thử:

- **Vị trí phụ đề Việt không còn suy ra từ OCR phụ đề Trung nữa.** Lý do: phụ đề Trung trong các video nguồn của người dùng thường nằm ở một vị trí cố định, nên không cần (và không muốn) cơ chế dò tự động phức tạp, chậm (OCR tốn thêm 30-50s/video trong các phép đo trước đó) và có thể sai. Thay bằng tham số dòng lệnh `--subtitle-position` (tỉ lệ 0-1 tính từ đỉnh khung hình xuống mép dưới khối phụ đề Việt, mặc định 0,91), người dùng tự chọn một lần cho video/bộ video có cùng layout. Toàn bộ module `subtitle_ocr.py`, `.venv-ocr`, `scripts/setup_ocr.sh` và cơ chế đối chiếu lời khó nghe qua OCR (`reconcile_unclear_speech`) đã bị gỡ khỏi repo — không giữ lại dù chỉ cho mục đích đối chiếu ASR, theo yêu cầu đơn giản hóa của người dùng.
- **Xử lý hàng loạt theo thư mục đã được xác nhận và triển khai**, không còn "bàn sau" như dòng gốc ở trên: truyền một thư mục làm đối số `video` sẽ xử lý mọi video hợp lệ trong đó và xuất vào thư mục `--output` (mặc định `<tên-thư-mục>-outputs` cạnh thư mục nguồn). Mỗi video vẫn dùng chính sách lỗi/không ghi đè như luồng một file; một video lỗi không dừng các video còn lại trong lô. Liên kết TikTok/YouTube trực tiếp vẫn ngoài phạm vi.

## Cập nhật 2026-11-16 (tiếp): bỏ căn mốc phụ đề nhiều lượt bằng nhận dạng lại giọng Việt

Code WIP có sẵn trong working tree (`align_subtitle_chunks`/`subtitle_boundaries`, chưa từng commit) dùng whisper-cli nhận dạng lại giọng Việt sau khi tăng nhịp 1,6× để tìm mốc đổi lượt phụ đề chính xác theo từng tiếng; cơ chế này fail-closed (báo lỗi `Không xác định được mốc đổi lượt phụ đề theo giọng Việt` khi không đủ khớp) và trong thực tế hay fail với câu dịch dài trên video thật. Người dùng yêu cầu đơn giản hóa: **chia đều thời lượng giọng đọc cho các lượt hiện theo tỉ lệ số tiếng mỗi lượt**, không nhận dạng lại giọng Việt nữa — ví dụ câu Việt dài 30 giây chia 5 lượt bằng nhau thì mỗi lượt hiện khoảng 6 giây liên tiếp (tỉ lệ chính xác theo số tiếng từng lượt, không nhất thiết bằng nhau tuyệt đối nếu các lượt có độ dài chữ khác nhau). `align_subtitle_chunks(chunks, duration)` nay chỉ tính boundary theo tỉ lệ `len(chunk.split())`, không còn gọi whisper-cli lần hai, không còn validate khớp nhận dạng. Đây là đổi hướng có chủ đích khỏi nguyên tắc "không ước lượng theo độ dài chữ" đã nêu ở các mục trên, áp dụng riêng cho bước chia mốc hiển thị phụ đề trong một câu (không áp dụng cho các bước fail-closed khác như căn vừa lời đọc, dịch, hay ASR tiếng Trung).
