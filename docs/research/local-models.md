# Mô hình local cho video Trung → Việt trên M2 Pro 32 GB

Đối chiếu tài liệu chính chủ ngày 12-11-2026. Nghiên cứu ban đầu chưa cài model; sau đó đã thử riêng giọng Mai Anh theo yêu cầu người dùng (xem cập nhật cuối tài liệu). Những lựa chọn dưới đây là ứng viên cần đo trên máy thật, không phải cam kết tốc độ/chất lượng toàn pipeline.

## Đề xuất thử trước

Pipeline gọn: **Whisper multilingual → Qwen3-8B lượng tử hóa → VieNeu-TTS v3 Turbo ONNX CPU → xử lý thời lượng/ghép video**. Chạy từng công đoạn nối tiếp và giải phóng mô hình giữa các bước để giảm áp lực RAM. Đây là đề xuất kỹ thuật, chưa phải cấu hình đã kiểm chứng.

### Giọng nữ Bắc: ưu tiên VieNeu-TTS v3 Turbo

- Bắt đầu nghe thử **Mai Anh** (Bắc, nữ, News), rồi **Trúc Ly** (Bắc, nữ, Natural); thêm Ngọc Huyền nếu muốn giọng tự nhiên. Có preset nên không cần clone giọng. Model card ghi Apache-2.0 áp dụng cả trọng số, ONNX và preset; tác giả cho phép âm thanh preset dùng trong nội dung thương mại/kiếm tiền. Đây là xác nhận của bên phát hành. [Model card và bảng giọng](https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo).
- SDK có đường **CPU/macOS dùng ONNX Runtime, không cần torch**. Nên lấy đường này làm baseline Apple Silicon; không dùng cấu hình CUDA/RTX để suy ra hiệu năng M2. Bản v4 là API độc quyền, không nằm trong lựa chọn offline miễn phí. [Repo chính chủ](https://github.com/pnnbao97/VieNeu-TTS).
- Card và README lệch phiên bản (23 so với 25 preset, khác default); cần pin SDK và lấy danh sách runtime bằng `list_preset_voices()`. `style` đã bị bỏ qua: muốn phong cách khác phải chọn preset/reference phù hợp. [Model card](https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo).
- Với nhịp mẫu khoảng 1,5×: tổng hợp câu tự nhiên, nghe A/B ở 1,0×/1,25×/1,5× rồi chọn; không mặc định mọi câu cùng hệ số. Cần đo độ rõ dấu, tên Trung Quốc, khoảng nghỉ và độ dài từng câu. Chưa có bằng chứng giọng nào giống mẫu nhất.

### Dịch: Qwen3 qua Ollama, MLX là phương án thay thế

- Qwen3 liệt kê cả tiếng Trung và tiếng Việt; dòng dense 8B/14B phát hành Apache-2.0. Hỗ trợ ngôn ngữ không đồng nghĩa bản dịch phụ đề đạt chất lượng mong muốn. [Qwen chính chủ](https://qwenlm.github.io/blog/qwen3/), [Qwen3-8B card](https://huggingface.co/Qwen/Qwen3-8B).
- Baseline dễ tích hợp: **Ollama native + qwen3:8b Q4_K_M** (gói trọng số 5,2 GB, không phải tổng RAM chạy). Ollama hỗ trợ Apple GPU qua Metal. Nếu 8B dịch sai ngữ cảnh có thể A/B 14B lượng tử hóa; phải đo RAM/context, không suy ra chỉ từ kích thước file. [Ollama model](https://ollama.com/library/qwen3:8b), [hardware support](https://docs.ollama.com/gpu).
- **MLX-LM** là lựa chọn Python cho Apple Silicon, hỗ trợ lượng tử hóa; chỉ cần chọn một runtime trước để tránh nhân đôi công việc. [MLX-LM](https://github.com/ml-explore/mlx-lm).
- Đề xuất prompt: dịch theo cụm câu có ngữ cảnh, giữ ID/timestamp, glossary tên người và xưng hô; chỉ xuất tiếng Việt, không thêm giải thích; kiểm tra thiếu/thừa câu bằng code. Chạy non-thinking cho baseline nếu model/runtime cung cấp tùy chọn đó. Cần chấm thủ công một đoạn 1–3 phút có thành ngữ, nói nhanh, tên riêng và câu nhiều nghĩa.

## ASR dự phòng và lựa chọn TTS khác

- **whisper.cpp**: Apple Silicon là nền tảng ưu tiên, có Metal/Accelerate/Core ML. **mlx-whisper** cung cấp Python API, word timestamps và đường dẫn checkpoint local; default nhỏ, nên chủ động chọn model multilingual phù hợp. Thử medium hoặc large-v3/turbo rồi so lỗi tiếng Trung và thời gian; chưa chọn người thắng. [whisper.cpp](https://github.com/ggml-org/whisper.cpp), [MLX Whisper](https://github.com/ml-explore/mlx-examples/tree/main/whisper).
- **FunASR**: có hướng CPU và runtime native Linux/macOS cho SenseVoice/Paraformer/Fun-ASR-Nano, là ứng viên A/B tiếng Trung. Không coi ví dụ `device="cuda"` là hỗ trợ MPS; cần xác minh đúng backend và giấy phép từng checkpoint, tách khỏi giấy phép toolkit MIT. [FunASR](https://github.com/modelscope/FunASR).
- **Piper vi_VN-vais1000-medium**: xác nhận tiếng Việt, một speaker, 22.050 Hz, card dẫn dataset CC BY 4.0. Card không xác nhận giọng nữ Bắc; không nên hứa đáp ứng accent mẫu. Engine hiện hành GPL-3.0, giấy phép giọng cần xem riêng. Có thể làm baseline nhẹ sau khi kiểm chứng cài arm64/ONNX và nghe thử; chưa chứng minh trên M2. [Voice card](https://huggingface.co/rhasspy/piper-voices/blob/main/vi/vi_VN/vais1000/medium/MODEL_CARD), [engine](https://github.com/OHF-Voice/piper1-gpl).
- **F5-TTS Vietnamese**: `hynt/F5-TTS-Vietnamese-ViVoice` thực sự là checkpoint tiếng Việt, nhưng **CC-BY-NC-SA-4.0**, không phải lựa chọn mặc định cho video kiếm tiền. F5 upstream code MIT, pretrained upstream CC-BY-NC; không lấy license code thay cho weights. Source inference có MPS fallback nhưng chưa chứng minh checkpoint Việt/vocoder chạy ổn hoặc nhanh trên M2; accent phụ thuộc reference, cần mẫu nữ Bắc. [Checkpoint Việt](https://huggingface.co/hynt/F5-TTS-Vietnamese-ViVoice), [F5-TTS](https://github.com/SWivid/F5-TTS), [source MPS](https://github.com/SWivid/F5-TTS/blob/main/src/f5_tts/infer/utils_infer.py).

## Thành phần tùy chọn

- **Demucs** dùng khi cần thử giữ nhạc nền và bỏ thoại gốc; là mô hình tách nguồn nhạc/vocals, không bảo đảm tách thoại/hiệu ứng sạch cho mọi video. Repo Meta đã archived, tác giả chỉ nhận sửa lỗi quan trọng ở fork. Đo CPU trước; chưa xác minh đường MPS cho cấu hình này. [Repo chính chủ](https://github.com/facebookresearch/demucs).
- Phát hiện vùng chữ còn phục vụ định vị phụ đề Trung đã cháy vào hình để đặt chữ Việt phía trên; nhận dạng OCR phục vụ đối chiếu/khôi phục nội dung. Đề xuất lấy mẫu theo đoạn, theo dõi vùng phụ đề và tách nó khỏi chữ trong cảnh; không mặc định mọi chữ ở đáy hình đều là phụ đề. Không cần nhận dạng chữ trên mọi frame. PP-OCRv5 có nhận dạng tiếng Trung; chưa benchmark cài đặt/backend Apple cho pipeline này. [PaddleOCR chính chủ](https://github.com/PaddlePaddle/PaddleOCR/blob/main/docs/version3.x/algorithm/PP-OCRv5/PP-OCRv5.en.md).
- Whisper dùng để nhận dạng tiếng Trung; chức năng speech translation của Whisper hướng tới tiếng Anh, nên vẫn cần bước dịch Trung → Việt riêng. [Whisper gốc](https://github.com/openai/whisper).
- Ghép chữ có thể dùng ASS qua filter `subtitles`; điều chỉnh nhịp WAV bằng `atempo=1.5` là một phép thử cho yêu cầu nhanh, vẫn cần căn lại theo timestamp từng câu. [FFmpeg subtitles](https://ffmpeg.org/ffmpeg-filters.html#subtitles), [FFmpeg atempo](https://ffmpeg.org/ffmpeg-filters.html#atempo).

## Điều kiện đạt trước khi xây pipeline đầy đủ

Phạm vi thời lượng người dùng đã chốt: ưu tiên video ≤ 1 phút, hỗ trợ video khoảng 5 phút. Chạy một clip đại diện ≤ 1 phút trước; ghi thời gian từng bước, RAM đỉnh/swap, lỗi ASR tiếng Trung, lỗi dịch/xưng hô, câu TTS sai dấu/lặp/thiếu, cảm nhận giọng nữ Bắc và độ rõ ở các nhịp thử. Chỉ sau khi nghe/đọc đạt mới kiểm chứng video 5 phút; tải sẵn toàn bộ model/tokenizer/vocoder/preset rồi thử chạy ngắt mạng để xác nhận offline thực tế. Chưa có benchmark toàn pipeline.

## Cập nhật: thử riêng giọng Mai Anh

Đã chạy VieNeu 3.7.1, ONNX CPU FP32 trên máy hiện tại với `HF_HUB_OFFLINE=1`, tạo lời đọc tự soạn và ba biến thể 1,5×/1,6×/1,7× từ cùng một waveform. File tại `outputs/voice-tests/mai-anh`; cách tạo lại và các revision model được ghi trong README cùng thư mục. Các MP3 giải mã được và có tín hiệu; chất giọng, độ đúng lời và tốc độ người nghe vẫn hiểu đang chờ nghe đánh giá. Kết quả này không chứng minh chất lượng ASR, dịch hoặc căn thời gian video.
