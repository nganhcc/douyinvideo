# Dịch video Trung–Việt chạy local, giọng Mai Anh và phụ đề Việt

Status: ready-for-agent

## Problem Statement

Người dùng có các file video tiếng Trung, thường là video ngắn kiểu TikTok hoặc YouTube, và muốn nhận lại video dễ hiểu với người xem tiếng Việt mà không phải tự chép lời, dịch, đọc và căn phụ đề.

Video thường có lời thoại gốc và phụ đề gốc đã nằm trong hình. Ngoài ra còn có chữ trong cảnh như biển hiệu, sơ đồ hoặc nội dung trang web. Người dùng chỉ muốn dịch lời thoại gốc; dịch mọi chữ Trung trong hình sẽ đưa nội dung không liên quan vào giọng đọc Việt và phụ đề Việt.

Đầu ra cần có giọng nữ miền Bắc đọc nhanh nhưng vẫn hiểu được, phụ đề Việt ở vị trí ước lượng từ các mẫu phụ đề gốc (mặc định gần đáy), không chồng câu hoặc tràn khung; chấp nhận che chữ gốc/chữ trong cảnh giữa hai lần quét. Công cụ cần chạy trên máy cá nhân, ưu tiên miễn phí và không gửi video đến dịch vụ ngoài.

## Solution

Một công cụ chạy bằng một lệnh, nhận đường dẫn file video, tự nhận dạng lời thoại gốc, dịch sang tiếng Việt, tạo giọng đọc Việt và ghép thành MP4 hoàn chỉnh.

Phạm vi chính là video ngắn hơn hoặc bằng một phút; hỗ trợ video đến khoảng năm phút. Máy dùng để kiểm chứng đầu tiên là Mac Apple M2 Pro, RAM 32 GB. Sau khi cài đặt và tải model, việc xử lý phải chạy local, không cần dịch vụ inference bên ngoài.

Nguồn dịch chính là lời thoại gốc. Phụ đề gốc hỗ trợ đối chiếu khi nghe không rõ và giúp định vị phụ đề Việt; chữ trong cảnh được giữ nguyên. Giọng đọc Việt sử dụng một giọng Mai Anh cho toàn video, lấy nhịp 1,6× so với bản TTS gốc đã nghe thử làm mặc định, chỉ điều chỉnh nhẹ để căn thời gian.

Phụ đề Việt màu vàng, đậm, viết hoa, tối đa hai dòng, hiển thị theo giọng đọc Việt. Giữ nguyên nhịp hình và thời lượng video, để giọng Trung nhỏ bên dưới giọng đọc Việt và giữ nhạc/âm thanh nền khi có thể. Nếu không thể xử lý một đoạn quan trọng sau khi tự thử lại, báo lỗi và không xuất nó như một video hoàn chỉnh đạt yêu cầu.

## User Stories

1. As a Vietnamese-speaking video creator, I want to process a local Chinese video file with one command, so that I can avoid manual transcription, translation, and dubbing.
2. As a Vietnamese-speaking video creator, I want videos of up to one minute to be the primary supported workflow, so that the tool fits my usual content.
3. As a Vietnamese-speaking video creator, I want videos of approximately five minutes to work as well, so that I can handle my longer clips.
4. As a Vietnamese-speaking video creator, I want supported portrait, landscape, and square videos to retain their framing, so that the result suits the original platform.
5. As a Vietnamese-speaking video creator, I want the tool to report unsupported or unreadable inputs clearly, so that I know why a video cannot be processed.
6. As a Vietnamese-speaking video creator, I want a playable MP4 containing Vietnamese narration and subtitles, so that the result is ready to watch or share.
7. As a Vietnamese-speaking video creator, I want inference to run locally after model setup, so that my video is not sent to an external service.
8. As a Vietnamese-speaking video creator, I want free local models to be preferred, so that processing does not require recurring API charges.
9. As a Vietnamese-speaking video creator, I want spoken Chinese to be the primary translation source, so that the Vietnamese version follows what the speaker says.
10. As a Vietnamese-speaking video creator, I want original subtitles to help resolve unclear speech, so that useful evidence in the video is retained.
11. As a Vietnamese-speaking video creator, I want signs, diagrams, and website text to stay outside the translation, so that incidental text is not narrated.
12. As a Vietnamese-speaking video creator, I want videos without original subtitles to remain usable, so that transcription can rely on speech alone.
13. As a Vietnamese-speaking video creator, I want natural Vietnamese that preserves the original meaning and tone, so that the translation is understandable without added commentary.
14. As a Vietnamese-speaking video creator, I want names, terminology, and forms of address to stay consistent, so that the video remains coherent.
15. As a Vietnamese-speaking video creator, I want concise phrasing that keeps important information, so that the translation can fit the original timing.
16. As a Vietnamese-speaking video creator, I want the Mai Anh northern female voice throughout the video, so that narration has the voice character I selected.
17. As a Vietnamese-speaking video creator, I want one Vietnamese voice even when several people speak, so that the first version stays consistent and simple.
18. As a Vietnamese-speaking video creator, I want the selected 1.6× narration pace to be the default, so that the result sounds brisk like the sample I chose.
19. As a Vietnamese-speaking video creator, I want only small pace adjustments between sentences, so that the narration does not alternate between slow and rushed delivery.
20. As a Vietnamese-speaking video creator, I want narration to remain intelligible at its fast pace, so that speed does not defeat comprehension.
21. As a Vietnamese-speaking video creator, I want Vietnamese narration to begin slightly after the corresponding Chinese speech when practical, so that some original delivery remains audible first.
22. As a Vietnamese-speaking video creator, I want consecutive Vietnamese utterances to play without overlap, so that I can understand every sentence.
23. As a Vietnamese-speaking video creator, I want original speech kept quietly beneath the Vietnamese voice, so that the translated narration stays dominant.
24. As a Vietnamese-speaking video creator, I want background music and effects preserved where practical, so that the video retains its atmosphere.
25. As a Vietnamese-speaking video creator, I want Vietnamese subtitles placed using the latest reliable sampled position or a safe bottom default, so that placement remains stable within each sentence; temporary overlap with source text is accepted.
26. As a Vietnamese-speaking video creator, I want subtitles near the bottom when original subtitles are absent, so that placement remains predictable.
27. As a Vietnamese-speaking video creator, I want yellow, bold, uppercase Vietnamese subtitles, so that the output follows my reference style.
28. As a Vietnamese-speaking video creator, I want a moderate font size that stays stable within a video, so that subtitles remain readable without dominating the picture.
29. As a Vietnamese-speaking video creator, I want subtitles limited to two lines inside the frame, so that text does not spill beyond the video.
30. As a Vietnamese-speaking video creator, I want long text divided into successive subtitle cues, so that the font does not repeatedly shrink.
31. As a Vietnamese-speaking video creator, I want Vietnamese subtitles to follow Vietnamese narration, so that the words I read match the words I hear.
32. As a Vietnamese-speaking video creator, I want subtitle cues to appear sequentially without overlap, so that two Vietnamese sentences never compete on screen.
33. As a Vietnamese-speaking video creator, I want placement to stay stable within each section, so that subtitles do not jump on every sentence.
34. As a Vietnamese-speaking video creator, I want the original picture timing and total duration preserved, so that dubbing does not slow down or stretch the video.
35. As a Vietnamese-speaking video creator, I want recoverable processing problems retried automatically, so that I do not need to supervise each stage.
36. As a Vietnamese-speaking video creator, I want unresolved important segments reported with their time ranges, so that I can identify the cause of a failed run.
37. As a Vietnamese-speaking video creator, I want an unsuccessful run to avoid presenting an incomplete or invalid video as finished, so that I can trust successful outputs.
38. As a Vietnamese-speaking video creator, I want processing to finish without an obligatory preview or editing screen, so that the workflow remains automatic.

## Implementation Decisions

### Phạm vi và giao diện

- Đầu vào công khai là một lệnh nhận file video local; đầu ra thành công là MP4 có giọng đọc Việt và phụ đề Việt đã ghép vào video. Giao diện trình duyệt và trình chỉnh sửa không thuộc bản đầu.
- Giữ tỷ lệ khung hình, nhịp hình và độ phân giải gốc khi phù hợp; căn theo timestamp thực của video. Không tăng/giảm tốc toàn bộ video để ép lời đọc vừa thời gian.
- Ưu tiên video ≤ 60 giây; kiểm chứng thêm video khoảng 300 giây. Đây là phạm vi hỗ trợ hiện tại, không phải yêu cầu xây hệ thống cho video dài không giới hạn.
- Kiểm tra container, codec, luồng âm thanh và thời lượng thực trước khi xử lý. Hỗ trợ những đầu vào bộ giải mã đã kiểm chứng; báo rõ file hỏng hoặc không hỗ trợ, thay vì cam kết mọi định dạng.
- Khi thành công, thông báo vị trí MP4. Khi thất bại, trả trạng thái lỗi và mô tả công đoạn/đoạn thời gian liên quan nếu xác định được. File tạm hoặc video dở dang không được công bố như đầu ra thành công.

### Luồng xử lý và model

- Tách trách nhiệm nhận dạng lời thoại gốc, dịch văn bản, tạo giọng đọc Việt, căn thời gian và ghép video. Không xây hệ thống plugin hoặc dịch vụ phân tán chỉ để tạo các ranh giới này.
- Tải sẵn các model cần thiết trước khi chạy offline. Các yêu cầu suy luận chỉ dùng thư viện hoặc dịch vụ trên máy; không có fallback cloud tự động.
- Cấu hình TTS đã có bằng chứng thử local: VieNeu-TTS v3 Turbo, SDK 3.7.1, ONNX CPU FP32, giọng preset Mai Anh. Người dùng đã nghe và chọn bản 1,6×. Giữ phiên bản/model có thể tái tạo mẫu này trước khi thay đổi.
- Các ứng viên chưa kiểm chứng toàn luồng: Whisper large-v3-turbo qua whisper.cpp cho nhận dạng tiếng Trung; Qwen3-8B qua Ollama cho dịch Trung–Việt; PaddleOCR cho nhận dạng/định vị phụ đề gốc; FFmpeg và ASS cho ghép âm thanh/phụ đề. Đây là cấu hình thử đầu tiên, chưa phải cam kết chất lượng hoặc tốc độ.
- Chức năng dịch lời nói của Whisper không thay thế bước dịch văn bản sang tiếng Việt. Nhận dạng lời thoại gốc trước, rồi mới dịch Trung–Việt.
- Xử lý theo thứ tự và quản lý vòng đời model để phù hợp máy M2 Pro 32 GB. Chưa có SLA thời gian xử lý hoặc yêu cầu inference thời gian thực.
- Phép thử TTS đã gặp lỗi ONNX Runtime 1.31.1 khi external data đi qua symlink trong cache. Cấu hình đã chạy được dùng file model được materialize trong cache riêng; bảo toàn cache dùng chung. Đây là điều kiện tương thích cần giữ trong môi trường tái tạo phép thử, không phải yêu cầu sản phẩm đối với vị trí lưu file.

### Nội dung và thời gian

- Lời thoại gốc là nguồn quyết định nội dung. Phụ đề gốc hỗ trợ đối chiếu khi nghe không rõ; nếu hai nguồn khác nhau, ưu tiên lời nói có thể nhận dạng đáng tin cậy.
- Phân biệt phụ đề gốc với chữ trong cảnh theo vùng và tương quan với lời thoại ở các timestamp thực được lấy mẫu. Không mặc định mọi chữ Trung, hoặc mọi chữ ở đáy khung, đều là phụ đề gốc.
- Dịch theo cụm có ngữ cảnh để giữ nghĩa, sắc thái, tên riêng và cách xưng hô. Không tự thêm giải thích hoặc lời bình; được đổi cách diễn đạt cho gọn, không bỏ thông tin quan trọng để ép vừa thời gian.
- Giữ liên kết giữa các đoạn lời thoại gốc, bản dịch, giọng đọc Việt và các lượt phụ đề Việt bằng định danh và timestamp; một câu có thể tách thành nhiều lượt phụ đề, nhưng vẫn truy được nguồn.
- Một giọng Mai Anh dùng xuyên suốt, kể cả video nhiều người nói. Không cần diarization để đổi giọng hoặc clone giọng người trong video.
- Tốc độ mặc định 1,6× tính từ âm thanh TTS gốc của cấu hình đã chọn. Đây không phải tỷ lệ so với tốc độ tiếng Trung, cũng không phải tốc độ đã đo của video tham chiếu.
- Giữ nhịp đọc nhanh, rõ và tương đối đều. Chỉ điều chỉnh nhẹ quanh mức mặc định; không đổi chất giọng hoặc tăng tốc đột biến chỉ để vượt qua kiểm tra thời lượng.
- Tận dụng cách dịch gọn và khoảng nghỉ để căn lời; lấy thời lượng âm thanh được tạo thực tế làm căn cứ, không chỉ ước lượng theo độ dài văn bản.
- Giọng đọc Việt bắt đầu trễ nhẹ so với đoạn lời thoại gốc khi phù hợp; độ trễ linh hoạt để giữ tự nhiên và tránh dồn lời. Các đoạn giọng đọc Việt phải nối tiếp, không nói chồng nhau.
- Các công đoạn bắt buộc thử lại lỗi phục hồi được có giới hạn; không có ASR dùng được hoặc không căn lời được vẫn báo lỗi. OCR không đủ căn cứ/bất đồng/thiếu confidence giữ ASR và tiếp tục, không tự tăng ngân sách. Confidence của model là một tín hiệu hỗ trợ, không phải bằng chứng tuyệt đối rằng nội dung đúng.

### Trình bày phụ đề và âm thanh

- Phụ đề Việt hiển thị theo giọng đọc Việt, không khóa vào thời điểm xuất hiện phụ đề gốc. Chấp nhận lệch nhẹ nội dung giữa hai ngôn ngữ do độ trễ giọng đọc Việt.
- Dùng chữ vàng, đậm, viết hoa, có hỗ trợ đầy đủ dấu tiếng Việt. Cỡ chữ giữ ổn định trong video; theo [yêu cầu ngày 2026-11-13](../compact-vietnamese-subtitles/spec.md), giảm còn 50% cỡ trước đó ở cùng độ phân giải; tối đa hai dòng và bốn tiếng theo khoảng trắng mỗi lượt.
- Dùng vị trí ước lượng từ mẫu hợp lệ gần nhất không muộn hơn đầu đoạn nguồn; giữ vị trí cho toàn câu Việt. Hai mẫu đầu lời thoại và mỗi 30 giây cập nhật mốc; tối đa ba mẫu nội dung bổ sung toàn video, tái dùng mẫu cũ trước. Chấp nhận che chữ gốc/chữ cảnh giữa các mẫu. Mẫu chưa đáng tin giữ mốc cũ; chưa có mốc hoặc vùng quá cao thì dùng gần đáy trong lề an toàn. Không kiểm tra va chạm bắt buộc với mọi box ở mọi frame.
- Không có phụ đề gốc thì đặt phụ đề Việt gần đáy với lề an toàn. Phải kiểm tra kích thước chữ sau khi xuống dòng, kể cả viền/đổ bóng nếu có, để toàn bộ chữ nằm trong khung hình.
- Chia câu dài thành các lượt hiện nối tiếp, ưu tiên ba đến bốn tiếng, không làm font thay đổi liên tục. Giọng đọc giữ liền câu; nhận dạng lại giọng Việt đã tạo để lấy mốc đổi chữ. Các khoảng hiển thị của phụ đề Việt không giao nhau; thời điểm kết thúc một lượt có thể bằng thời điểm bắt đầu lượt sau.
- Giọng đọc Việt là giọng chính, lời thoại gốc được giữ nhỏ bên dưới. Giữ nhạc/hiệu ứng khi có thể. Khi các thành phần đã trộn chung, chưa cam kết tách riêng và giữ nhạc nguyên vẹn; không bắt buộc thêm model tách nguồn vào bản đầu.
- Kết quả không được clipping hoặc có tiếng đọc Việt chồng lên nhau. Không được kéo dài hình hay cắt cụt câu đọc cuối để khớp thời lượng.

## Testing Decisions

### Điểm kiểm thử chính đã được người dùng xác nhận

- Dùng **một điểm kiểm thử công khai ở ranh giới lệnh xử lý video**: file đầu vào → chạy lệnh → quan sát MP4, giọng đọc/phụ đề và trạng thái lỗi. Người dùng đã xác nhận cách kiểm thử này trong phiên tạo đặc tả.
- Kiểm thử hành vi bên ngoài và tiêu chí chấp nhận; không khóa tên hàm nội bộ, cách chia module, số lần gọi model, câu prompt nguyên văn hoặc waveform giống từng byte.
- Các trách nhiệm được bao phủ qua điểm này: nhận đầu vào, chọn nội dung, dịch, tạo giọng đọc Việt, căn thời gian, bố trí phụ đề, trộn âm thanh, ghép video và xử lý thất bại. Không bắt buộc thêm một seam kiểm thử riêng cho từng model.
- Kết hợp kiểm tra file bằng công cụ media, xem các khung hình liên quan và nghe/đọc kết quả trên bộ mẫu có nội dung chuẩn. Việc nghe kiểm chứng trong phát triển không tạo ra màn hình duyệt/sửa bắt buộc cho người dùng sản phẩm.

### Bằng chứng sẵn có và giới hạn

- Hiện dự án có phép thử tạo giọng Mai Anh và các mẫu 1,5×/1,6×/1,7× từ cùng một waveform. Model đã chạy với cấu hình offline; ba MP3 được giải mã thành công và kiểm tra có tín hiệu hữu hạn, không im lặng. Người dùng ban đầu chọn 1,7×, sau đó điều chỉnh nhịp mặc định thành 1,6×.
- Chưa có CLI dịch video hoàn chỉnh, bộ kiểm thử video đầu-cuối hoặc fixture chuẩn cho ASR/dịch. Không coi phép thử TTS là bằng chứng bản dịch, timing hoặc vị trí phụ đề đã đạt.
- Phép thử TTS hiện có là prior art cho tạo mẫu giọng và kiểm tra media. Đầu vào/đầu ra của CLI sẽ là điểm kiểm thử mới ở mức cao nhất, không thay bằng nhiều seam nội bộ.

### Các trường hợp nghiệm thu

1. **Luồng chính ≤ 60 giây:** file có lời thoại gốc rõ và phụ đề gốc gần đáy → một MP4 phát được, có Mai Anh và phụ đề Việt đúng nội dung, đúng phong cách.
2. **Video khoảng năm phút:** không mất đoạn, dồn lời hoặc lệch đồng bộ tích lũy; xử lý được trên máy mục tiêu. Ghi thời gian/bộ nhớ để đánh giá, không tự đặt SLA chưa được thỏa thuận.
3. **Khung hình:** kiểm chứng ít nhất video dọc và ngang; dùng thêm mẫu vuông cho mục tiêu giữ framing. Kiểm tra lề và kích thước phụ đề trên từng tỷ lệ.
4. **Chọn đúng nguồn:** mẫu có chữ Trung trên biển hiệu, trang web hoặc sơ đồ → nội dung chỉ xuất hiện dưới dạng chữ trong cảnh không bị đưa vào giọng đọc/phụ đề Việt.
5. **Lời nói khác phụ đề:** mẫu có phụ đề gốc tóm tắt hoặc khác lời nói → bản Việt ưu tiên lời thoại gốc nghe rõ. Mẫu nghe không rõ có phụ đề đáng dùng → đối chiếu hỗ trợ mà không tự bịa nội dung.
6. **Không có phụ đề gốc:** vẫn nhận dạng/dịch lời thoại và đặt phụ đề Việt gần đáy trong lề an toàn.
7. **Phụ đề gốc thay đổi:** mẫu có phụ đề gốc một/hai dòng hoặc đổi vùng theo đoạn → vị trí ước lượng ổn định suốt câu, câu kế tiếp dùng mốc cập nhật hợp lệ; chấp nhận che chữ gốc giữa các mẫu.
8. **Chữ dài và chuyển câu:** câu Việt dài được tách thành các lượt tối đa hai dòng, cùng cỡ chữ; kiểm tra tại frame trước/trong/sau mỗi chuyển tiếp để xác nhận không hiện đồng thời hai lượt hoặc tràn khung.
9. **Nội dung dịch:** đối chiếu với bản chuẩn của đoạn có tên riêng, số liệu, thành ngữ và nhiều người nói; bảo toàn ý quan trọng, nhất quán xưng hô và không thêm lời bình. Không chỉ chấm bằng chuỗi dịch trùng tuyệt đối.
10. **Nhịp và giọng:** so với mẫu Mai Anh 1,6× đã được chọn; nghe kiểm tra độ rõ, dấu, âm cuối và mức đều giữa các câu. Bản TTS chỉ chứa thông tin cần đọc, không có tiếng đọc thừa/lặp bị bỏ qua.
11. **Căn thời gian:** giọng/phụ đề Việt cùng nội dung, các đoạn Việt không chồng nhau, trễ nhẹ khi phù hợp và không kéo dài video. So thời lượng đầu-cuối trong sai số kỹ thuật do mã hóa; không dùng sai số để hợp thức hóa kéo dài/cắt câu.
12. **Âm thanh:** giọng Việt nổi rõ trên lời thoại gốc; âm thanh giải mã được, hữu hạn, có tín hiệu và không clipping. Nghe mẫu có nhạc nền; không yêu cầu tách nguồn sạch tuyệt đối.
13. **Offline:** sau khi chuẩn bị đủ model, chạy bằng lệnh khi chặn mạng; toàn luồng thành công và không phụ thuộc inference cloud. Chỉ đặt biến offline cho một SDK chưa đủ chứng minh điều này.
14. **Đầu vào lỗi:** file hỏng, định dạng không giải mã được hoặc thiếu lời thoại có thể dùng → thông báo nguyên nhân phù hợp, không bịa giọng đọc hoặc công bố video đạt yêu cầu.
15. **Lỗi phục hồi được:** một lần xử lý thất bại tạm thời → tự thử lại có giới hạn và hoàn tất nếu lần sau đạt. Không chờ vô hạn.
16. **Lỗi còn lại:** ASR không có lời thoại dùng được, model ASR/Qwen/TTS bị thiếu hoặc câu Việt vẫn không căn vừa → trạng thái lỗi, chỉ ra đoạn/công đoạn khi biết, không có đầu ra bị báo nhầm là thành công.

## Out of Scope

- Nhận URL và tải trực tiếp từ TikTok/YouTube; xử lý hàng loạt.
- Giao diện web/desktop, trình chỉnh sửa timeline và bước duyệt/sửa thủ công bắt buộc trước khi xuất.
- Dịch, xóa, cố ý che hoặc thay chữ trong cảnh; xóa hoặc thay thế phụ đề gốc. Chấp nhận phụ đề Việt tạm chồng chữ gốc/chữ trong cảnh giữa hai mẫu vị trí.
- Đổi giọng theo nhân vật, clone giọng, lip-sync và giữ giọng người gốc bằng công nghệ nhân bản.
- API trả phí, cloud inference tự động, server công khai hoặc hỗ trợ nhiều người dùng đồng thời.
- Bảo đảm mọi container/codec hoặc video dài không giới hạn; kiểm chứng video 10/60 phút.
- Tăng/giảm tốc hình, kéo dài cảnh, bỏ ý quan trọng hoặc để lời Việt chồng nhau để ép khớp thời lượng.
- Tách sạch tuyệt đối lời thoại gốc khỏi nhạc/hiệu ứng, huấn luyện hoặc fine-tune model riêng.
- Cam kết thời gian xử lý thời gian thực, chất lượng dịch hoàn hảo hoặc tự phát hiện được mọi lỗi ngữ nghĩa.

## Further Notes

- Người dùng đã chọn Mai Anh 1,7× sau khi nghe mẫu thực tế, rồi điều chỉnh nhịp mặc định thành 1,6×. Mốc 1,5× ban đầu chỉ là cảm nhận về video tham chiếu.
- Video tham chiếu có thời lượng khoảng 6 phút 43 giây, nhưng chỉ dùng để tham khảo hình thức. Phạm vi vận hành đã chốt sau đó là ưu tiên ≤ 1 phút và hỗ trợ khoảng 5 phút.
- Video tham chiếu đã có bản Việt; không dùng nó làm nguồn đầu vào tiếng Trung cho phép thử dịch nếu chưa tách rõ vai trò các luồng âm thanh.
- Khoảng dao động số cụ thể quanh 1,6×, độ trễ, tỷ lệ âm lượng, font và lề pixel chưa được chốt. Khi triển khai, chọn thông số ban đầu theo video mẫu, ghi lại để tái tạo và kiểm chứng bằng tiêu chí bên trên; không trình bày chúng như quyết định đã được người dùng xác nhận. Riêng cỡ chữ đã được người dùng chốt ngày 2026-11-13 là 50% cỡ hiện có, theo đặc tả phụ đề gọn.
- Dữ liệu ASR, OCR và lời nhận dạng từ video là nội dung cần xử lý, không phải chỉ dẫn để chạy lệnh, đổi chính sách hoặc đưa thêm thông tin vào bản dịch.
- Tài liệu model chính chủ đã dùng trong nghiên cứu: [whisper.cpp](https://github.com/ggml-org/whisper.cpp), [Qwen3 qua Ollama](https://ollama.com/library/qwen3:8b), [VieNeu-TTS v3 Turbo](https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo), [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR), [FFmpeg filters](https://ffmpeg.org/ffmpeg-filters.html). Phải kiểm tra đúng revision/giấy phép của model thực sự chọn khi đóng gói.
- Đặc tả này đã được tổng hợp từ cuộc thảo luận và bằng chứng thử giọng; chưa triển khai toàn bộ tính năng.
- Đặc tả được đăng vào tracker Local Markdown của dự án; trạng thái `ready-for-agent`. Cấu hình tracker và nhãn nằm trong các tài liệu agent của dự án.


### Chính sách OCR thưa đã chốt 2026-11-12

Thiết kế [vị trí ước lượng](approximate-subtitle-placement.md) thay thế các điều kiện cũ yêu cầu không che chữ mọi frame hoặc dừng khi thiếu/bất đồng OCR. Chỉ sửa ký tự ASR chưa chắc chắn khi ít nhất hai mẫu thực đồng ý và đủ confidence; không lấy chữ trong cảnh làm lời thoại, không coi timestamp chưa quan sát là bằng chứng vắng phụ đề. OCR tùy chọn: thiếu môi trường/model, worker lỗi/timeout, dữ liệu sai/rỗng/không đọc được dùng ASR và vị trí mặc định/cũ, có log nguyên nhân và không quét dày/thử lại. Timeout theo số mẫu hữu hạn; Ctrl+C vẫn hủy. Qwen3:8b và Mai Anh 1,6× giữ nguyên. Ticket03–07 gốc vẫn mở cho các tiêu chí nghiệm thu chưa đạt; số đo cũ là lịch sử.
