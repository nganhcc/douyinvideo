# Dịch video Trung–Việt

CLI nhận một clip tiếng Trung rõ lời (hoặc một thư mục chứa nhiều clip), nhận dạng giọng nói local, dịch sang tiếng Việt, tổng hợp giọng đọc Mai Anh ở nhịp 1,5× và burn phụ đề Việt vào video. Toàn bộ chạy local sau khi đã chuẩn bị model; không gửi video ra ngoài.

Các đoạn được dịch theo batch nhỏ (3 câu) nhưng với ngữ cảnh là toàn bộ lời thoại tiếng Trung gốc của video cộng các câu Việt đã dịch ở phần trước, để xưng hô và thuật ngữ nhất quán xuyên suốt video; đọc tuần tự, giữ độ trễ mỗi đoạn trong 1,5 giây và kết thúc lời đọc trong thời lượng video. Sau khi dịch đúng nghĩa, mặc định có thêm một lượt biên tập lại cho câu văn tự nhiên hơn (tắt được qua `TTVIDEO_TRANSLATION_EDIT_PASS=0`); xem [Dịch tự nhiên hơn](#dịch-tự-nhiên-hơn) bên dưới. Giọng Việt được tạo liền từng câu dịch. Phụ đề Việt vừa tối đa hai dòng theo chiều rộng video, kiểu chữ và cỡ chữ đã chọn. Có thể giới hạn mỗi lượt hiện ở bốn tiếng hoặc để phần mềm tự gom chữ cho vừa khung. Câu có nhiều lượt chữ được chia thời lượng giọng đọc theo tỉ lệ số tiếng mỗi lượt (không nhận dạng lại giọng Việt), nên các lượt hiện nối tiếp mà không cần bước Whisper thứ hai.

Vị trí hiển thị phụ đề Việt là **cố định, do người dùng chọn trước** qua `--subtitle-position` (xem bên dưới) — không còn dò vị trí phụ đề Trung bằng OCR.

## Chuẩn bị

- FFmpeg/ffprobe có `libx264`, `aac`, filter `overlay`, `atempo`, `amix`, `alimiter`; `whisper-cli` của whisper.cpp và model `ggml-large-v3-turbo.bin` tại `.models/whisper/`, hoặc đặt `TTVIDEO_WHISPER_MODEL` tới model đó.
- Ollama chạy trên máy tại `127.0.0.1:11434`, tải sẵn `qwen3:8b` (mặc định; đổi model qua `TTVIDEO_OLLAMA_MODEL`, ví dụ `qwen3:4b` nếu máy yếu — nhưng model nhỏ hơn không hẳn đã nhanh hơn, cân nhắc đo thử trước khi đổi). Lệnh chỉ gửi yêu cầu tới loopback, không tự gọi cloud. Có thể đổi cổng loopback qua `TTVIDEO_OLLAMA_PORT`.
- (Tùy chọn) `translation_style.json` ở repo root để chỉnh xưng hô, thuật ngữ cố định và ví dụ dịch mẫu; xem [Dịch tự nhiên hơn](#dịch-tự-nhiên-hơn).
- Python với `vieneu==3.7.1`, NumPy và Pillow. Chuẩn bị sẵn VieNeu-TTS v3 Turbo ONNX CPU FP32 và codec vào cache materialize `.models/hf-voice`, hoặc trỏ `HF_HUB_CACHE` tới cache tương đương. Chi tiết revision và tránh symlink: [mẫu giọng Mai Anh](outputs/voice-tests/mai-anh/README.md). Cần font Verdana Bold của macOS hoặc đặt `TTVIDEO_FONT` tới font TrueType hỗ trợ đầy đủ dấu tiếng Việt (Arial Black/Impact/Trebuchet MS Bold thiếu glyph dấu, không dùng được).

## Chạy một video

```sh
HF_HUB_CACHE="$PWD/.models/hf-voice" .venv-voice/bin/python translate_video.py inputs/clip.mp4 --output outputs/clip-vi.mp4 --subtitle-position 0.85
```

`--subtitle-position` là tỉ lệ 0–1 tính từ đỉnh khung hình xuống mép dưới khối phụ đề Việt (mặc định `0.91`, tức gần đáy khung hình). Vì phụ đề Trung trong video nguồn thường nằm ở vị trí cố định, hãy xem thử một frame có phụ đề Trung, ước lượng tỉ lệ chiều cao của mép trên phụ đề đó, rồi chọn một giá trị hơi thấp hơn (để phụ đề Việt nằm ngay trên, không che chữ Trung). Cùng một giá trị có thể dùng lại cho các video có layout giống nhau.

Chọn màu chữ qua `--subtitle-color '#FFFF00'`, màu nền qua `--subtitle-background-color '#000000'` (mã HEX `#RRGGBB`). Nền mặc định bật, là hộp chữ nhật đặc ôm toàn bộ khối chữ với khoảng đệm nhỏ. Dùng `--no-subtitle-background` để tắt nền, `--subtitle-background` để bật lại; viền chữ vẫn đen. Các cờ này dùng được cho cả một video và một thư mục. Tốc độ giọng mặc định `--voice-speed 1.5`, có thể chỉnh trong khoảng 0.5–2.0.

Khi xử lý một video, nếu một câu bị lỗi ở lượt biên tập sau khi thử lại với JSON schema và tách nhóm, CLI dùng bản dịch lượt đầu đã kiểm tra cho câu đó và ghi cảnh báo. Nếu thiếu bản dịch lượt đầu hợp lệ, CLI báo lỗi ở đoạn tương ứng.

Khi giọng đọc quá dài, CLI tận dụng khoảng trống và có thể tăng nhịp riêng câu bị vướng tối đa 10%, với trần 2,0×. Dùng `--lock-voice-speed` để khóa nhịp đã chọn, hoặc chọn **Khóa nhịp đọc** trên Web UI. Nếu giọng vẫn dài, CLI thử diễn đạt gọn hơn cho câu vướng rồi tạo lại giọng và phụ đề. Khi vẫn thiếu thời gian, thông báo cho biết câu bị vướng và số giây còn thiếu.

Không ghi đè file đã tồn tại. Bản ghi từng đoạn nguồn, bản dịch, thời gian phát và nhịp đọc được in ra stdout để đối chiếu. Khi thất bại, file tạm bị xóa và không công bố MP4 thành công. Phụ đề mặc định là chữ vàng đậm viết hoa, viền đen trên hộp nền đen; giọng Mai Anh dùng `atempo=1.5` so với waveform TTS gốc, nền gốc được hạ xuống 18%.

## Chỉnh tham số bằng giao diện web

Trên macOS, nhấp đúp **Start TTVideo.command** trong Finder để khởi động Web UI và mở trình duyệt. Nếu Web UI đang chạy, file sẽ mở trang hiện có. Bạn cũng có thể chạy từ Terminal bằng lệnh sau.

```sh
.venv-voice/bin/python webui.py
```

Mở `http://127.0.0.1:8787`. Mỗi video trong `inputs/` có một khung riêng.

1. Đánh dấu các video cần dịch. Dùng **Chỉnh thông số và xem trước** để chọn giọng, tốc độ, âm lượng, tên đầu ra và kiểu phụ đề cho từng video. Kéo thanh thời gian để xem cảnh khác hoặc kéo trực tiếp phụ đề mẫu để đặt vị trí cố định.
2. Bấm **Tạo prompt cho video đã chọn**. Khi mỗi video nhận dạng xong, bấm **Sao chép prompt** và dán vào ChatGPT hoặc Claude. Prompt chỉ chứa lời thoại, ID đoạn và hướng dẫn dịch.
3. Dán JSON trả về vào đúng khung. Web UI kiểm tra ngay và lưu bản dịch hợp lệ. Nếu chỉ thiếu một số đoạn, khung sẽ hiện prompt bổ sung cho các đoạn đó.
4. Bấm **Xuất video sẵn sàng**. Một lượt xuất dùng chung tiến trình tạo giọng và chạy các video đã có bản dịch hợp lệ. Bạn có thể tiếp tục dán JSON vào các khung còn chờ rồi bấm xuất thêm.

Mặc định Web UI dùng giọng Xuân Vĩnh, tốc độ 1,2×, âm lượng giọng Việt 1,0, âm lượng gốc 0,07 và tối đa 4 tiếng mỗi lượt phụ đề. Có thể chọn **Tự gom chữ vừa tối đa 2 dòng** cho từng video. Dịch qua web không cần Ollama. Mục **Dịch một video** vẫn mở được chế độ Ollama và các tác vụ web cũ.

Lỗi hiển thị trong khung video tương ứng. Khi cần rút gọn một câu, bạn có thể sao chép prompt và dán JSON trả về, hoặc sửa câu tiếng Việt ngay trên thẻ video. Ô sửa có sẵn câu hiện tại, lời thoại tiếng Trung ở phía trên và số tiếng gợi ý. Bấm **Lưu và thử xuất lại** để lưu câu sửa và thử xuất riêng video đó. Nếu vẫn thiếu thời gian, thẻ video hiện câu cần chỉnh tiếp.

Có thể tạo lại prompt nếu nhận dạng thất bại hoặc thử xuất lại với JSON đã lưu. Nếu khâu ghép lỗi sau khi đã dựng xong giọng và phụ đề, lần thử sau dùng lại dữ liệu dựng. Sau khi tải lại trang hoặc khởi động lại server, các tác vụ đã gửi cùng prompt và JSON đã lưu vẫn hiện trong danh sách. Nút **Tắt server** dừng tiến trình đang chạy và giải phóng cổng Web UI.

## Chạy hàng loạt theo thư mục

Truyền một thư mục thay vì một file để xử lý toàn bộ video hợp lệ (`.mp4 .mov .mkv .webm .avi .m4v`) bên trong:

```sh
HF_HUB_CACHE="$PWD/.models/hf-voice" .venv-voice/bin/python translate_video.py inputs --output outputs --subtitle-position 0.85
```

Mỗi video trong `inputs/` được xuất thành `outputs/<tên-file>-vi.mp4`. Không bỏ `--output`, mặc định là thư mục `<tên-thư-mục-input>-outputs` cạnh thư mục nguồn. Một video lỗi (hoặc có output trùng đã tồn tại, sẽ bị bỏ qua) không dừng các video còn lại; lệnh in tóm tắt số thành công/lỗi khi xong và trả về mã lỗi khác 0 nếu có video thất bại.

Dù chạy một video, một thư mục hay `--jobs-manifest` (xem ngay dưới), mỗi lượt chạy xử lý theo **giai đoạn trên toàn bộ video** thay vì hết toàn bộ giai đoạn cho một video rồi mới sang video kế tiếp: tất cả video qua nhận dạng giọng nói, rồi tất cả qua dịch, rồi tất cả qua lồng giọng Việt, rồi tất cả qua ghép/kiểm tra. Nhờ vậy model TTS (và các kiểm tra môi trường dùng chung) chỉ cần nạp một lần cho cả lượt chạy, không phải nạp lại cho từng video hay từng câu phụ đề.

## Chạy hàng loạt với tham số riêng từng video (`--jobs-manifest`)

Khi mỗi video cần giọng đọc, tốc độ, âm lượng hoặc vị trí phụ đề khác nhau, dùng `--jobs-manifest` với một file JSON là mảng các job:

```sh
HF_HUB_CACHE="$PWD/.models/hf-voice" .venv-voice/bin/python translate_video.py --jobs-manifest jobs.json --output-dir outputs
```

```json
[
  {"video": "inputs/a.mp4", "voice_name": "Mai Anh", "subtitle_position": 0.85},
  {"video": "inputs/b.mp4", "voice_name": "Thái Sơn", "voice_speed": 1.5, "output": "outputs/b-custom.mp4"}
]
```

Mỗi job cần `video`; các trường còn lại (`output`, `subtitle_position`, `voice_speed`, `voice_volume`, `original_volume`, `voice_name`, `font_scale`, `font_path`, `subtitle_color`, `subtitle_background_color`, `subtitle_background`) là tùy chọn, thiếu thì lấy theo cờ `--subtitle-position`/`--voice-speed`/... hoặc mặc định của chúng. Thiếu `output` thì dùng `--output-dir` (hoặc cùng thư mục video nguồn nếu không truyền `--output-dir`) với hậu tố `-vi.mp4`. Quy tắc bỏ qua/báo lỗi/tóm tắt giống hệt chế độ thư mục ở trên. `subtitle_background` dùng boolean JSON `true`/`false`; màu chữ/nền dùng chuỗi HEX. Dùng `--subtitle-length 4` để giới hạn bốn tiếng mỗi lượt hiện khi chạy CLI. Mặc định CLI dùng `--subtitle-length auto` để tự gom chữ vừa hai dòng.

Giá trị ghi đè trong manifest tuân theo cùng phạm vi với các cờ CLI tương ứng. CLI báo video và trường có giá trị sai trước khi bắt đầu nhận dạng.

## Dịch tự nhiên hơn

Bản dịch chạy 2 lượt gọi model Qwen3 (`TTVIDEO_OLLAMA_MODEL`, mặc định `qwen3:8b`) cho mỗi đoạn: lượt dịch (giữ đúng nghĩa, số liệu) rồi lượt biên tập lại cho câu văn tự nhiên như người Việt bản ngữ viết, không đổi nghĩa. Cả hai lượt đều thấy toàn bộ lời thoại tiếng Trung gốc của video và các câu Việt đã xử lý ở phần trước, để xưng hô/thuật ngữ nhất quán xuyên video thay vì chỉ dựa vào vài câu lân cận.

Sửa `translation_style.json` ở repo root để:
- `address_terms`: câu mô tả xưng hô cố định, ví dụ `"Người dẫn xưng 'mình', gọi người xem là 'bạn'."` — để trống nếu muốn model tự quyết.
- `glossary`: danh sách `{"zh": ..., "vi": ...}` cho thuật ngữ hay gặp trong niche nội dung của bạn, áp dụng nhất quán cho mọi video sau này.
- `examples`: vài cặp câu Trung–Việt mẫu thể hiện văn phong mong muốn, dùng làm ví dụ few-shot. Khi thấy câu dịch nào gượng, sửa tay rồi thêm cặp (câu gốc, câu đã sửa) vào đây để các lần dịch sau học theo.

File này tùy chọn; không có thì dùng cấu hình rỗng. Đổi đường dẫn qua `TTVIDEO_TRANSLATION_STYLE`.

Biến môi trường điều chỉnh tốc độ/chất lượng dịch (mặc định ưu tiên chất lượng):
- `TTVIDEO_TRANSLATION_EDIT_PASS=0`: tắt lượt biên tập thứ hai, chỉ còn 1 lượt gọi model mỗi đoạn — nhanh hơn, phù hợp khi debug hoặc chạy thử nhanh.
- `TTVIDEO_OLLAMA_THINK=0`: tắt chế độ suy luận (thinking) của Qwen3 — nhanh hơn đáng kể nhưng câu dịch có thể kém mượt hơn.
- `TTVIDEO_OLLAMA_NUM_CTX`: ghi đè kích thước ngữ cảnh gửi tới Ollama (mặc định ước lượng theo độ dài transcript, trần 32768); tăng nếu video dài bị cắt ngữ cảnh.
- `TTVIDEO_OLLAMA_MODEL`: đổi model Qwen3 dùng để dịch (mặc định `qwen3:8b`).

## Kiểm thử tự động

Bộ test thay thế cục bộ cho ba model (ASR/dịch/giọng) ở phần lớn test case; một số test gọi thật VieNeu để kiểm tra end-to-end nếu môi trường giọng đã sẵn sàng, không chứng minh chất lượng inference trên dữ liệu thật:

```sh
.venv-voice/bin/python -m unittest discover -s tests -v
```

Để nghiệm thu, dùng clip tiếng Trung rõ lời một câu 10–20 giây; chạy lệnh trên với model thật, đối chiếu nội dung với bản chuẩn độc lập, nghe giọng so với mẫu Mai Anh 1,5×, xem phụ đề ở vị trí đã chọn, kiểm tra thời lượng/framing và giải mã MP4. Lặp lại khi chặn mạng; ghi lại phiên bản whisper.cpp, digest model Whisper và Qwen, thời gian xử lý và các giới hạn quan sát được.

## Giới hạn thời gian và thử lại

Các tiến trình FFmpeg, FFprobe và Whisper có giới hạn 600 giây mỗi lượt (có thể giảm bằng `TTVIDEO_STAGE_TIMEOUT`, tính bằng giây); khi hết thời gian, cả nhóm tiến trình con được dừng; lỗi mã 75 hoặc hết thời gian được thử tối đa ba lượt, các lỗi tiến trình khác dừng ngay. Dịch Qwen thử tối đa ba lượt mỗi nhóm cho cả lượt dịch lẫn lượt biên tập, sau đó có thể tách nhóm và thử tối đa ba lượt mỗi đoạn; thiếu dịch vụ hoặc model được báo ngay. TTS chạy trong tiến trình riêng có timeout 600 giây mỗi lượt; lỗi tài nguyên tạm thời và giọng rỗng, im lặng hoặc không hữu hạn được thử tối đa ba lượt. Với thư mục và manifest, nếu lời đọc không căn vừa, toàn bộ câu được tạo lại tối đa ba lần với cùng nhịp đã chọn; nếu vẫn không vừa thì dừng. TTS chạy trong một tiến trình thường trú sống suốt cả lượt chạy (nạp model đúng một lần cho toàn bộ batch, không phải mỗi video hay mỗi câu phụ đề); nếu tiến trình đó treo quá timeout hoặc gặp lỗi, nó bị kill và khởi động lại, chỉ video đang xử lý lúc đó thất bại, các video khác trong batch không bị ảnh hưởng. Các kiểm tra này không bảo đảm phát hiện lời đọc thừa/lặp hay lỗi ngữ nghĩa. Đầu ra chỉ được công bố sau kiểm tra luồng, codec, kích thước, thời lượng, giải mã và tín hiệu âm thanh; việc tạo tên đích nguyên tử từ chối ghi đè ngay cả khi file xuất hiện trong lúc xử lý.

CLI ghi `PIPELINE_PHASE` và `PIPELINE_TIMING` dạng JSON trên stderr, mỗi dòng có trường `video` (tên file) vì các video trong một batch chạy xen giai đoạn với nhau: thời gian thực của preflight, ASR, dịch, TTS/căn thời gian, ghép/kiểm tra và tổng cho video đó; nếu lỗi có công đoạn dừng cùng thời gian đã chạy.

Nguồn, revision, digest và giấy phép model/codec/giọng đã đối chiếu được ghi tại [docs/model-licenses.md](docs/model-licenses.md). Các digest này ghi nhận môi trường đã thử; CLI chưa bắt buộc pin chúng khi model hoặc cache được cập nhật.

## Lịch sử: định vị phụ đề bằng OCR (đã bỏ)

Bản trước từng dò vị trí phụ đề Trung bằng PaddleOCR để tự đặt phụ đề Việt ngay phía trên, kèm cơ chế đối chiếu OCR để sửa các ký tự ASR nghe không rõ. Người dùng đã quyết định bỏ hẳn hướng này (ngày 2026-11-16) vì phụ đề Trung trong video nguồn thường ở vị trí cố định, không cần cơ chế dò tự động tốn thêm 30-50 giây/video và có thể sai; xem [REQUIREMENTS.md](REQUIREMENTS.md) mục cập nhật 2026-11-16. Các số đo OCR trong lịch sử phát triển (thời gian, RSS, tỉ lệ cache hit...) vẫn còn trong `.scratch/` làm hồ sơ, nhưng không còn mô tả hành vi hiện tại của CLI.
