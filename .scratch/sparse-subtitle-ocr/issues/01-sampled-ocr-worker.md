# 01: Lịch mẫu hữu hạn và worker OCR theo mẫu

Status: ready-for-agent

Resolution: completed
Completed: 2026-11-12

**Blocked by:** Không.

**What to build:** Phần1–2 của [kế hoạch](../spec.md): lập manifest sau ASR, hai mẫu đầu, mốc30giây, gộp mẫu trùng và tối đa ba mẫu nội dung; worker chỉ suy luận các frame đã chọn, nạp model một lần.

- [x] Có hợp đồng manifest/kết quả phân biệt dữ liệu lấy mẫu với quan sát toàn frame.
- [x] Giữ timestamp thực, hỗ trợ clip ngắn và mốc trùng; số lượt suy luận hữu hạn.
- [x] Log số mẫu, profile và giữ timeout/Ctrl+C; không fallback quét dày.
- [x] Có lát cắt kiểm thử qua CLI; không thêm seam kiểm thử nội bộ chưa thống nhất.

## Comments

-2026-11-12: Chỉ lập kế hoạch, chưa triển khai.

- 2026-11-12: Implemented version-1 sampled manifest after validated ASR; initial +0.5/+2s and 30s positions, three global content extras ranked by token confidence, reusing available samples. Worker loads PaddleOCR once, sequentially decodes actual timestamps, deduplicates selected frames, and infers only selected pixels. JSONL/result scope remains sampled; parent rejects over-budget/nonfinite/nonmonotonic sampled results. Legacy injected OCR adapters retain compatibility; the default worker requires a versioned sampled result.
- Validation through `translate_video.py` only: red→green initial schedule and oversized sampled-result rejection; eight focused CLI cases cover schedule/budget/reuse, short timestamp/frame deduplication, actual frame timestamps and VFR. The real worker/FFmpeg is exercised with a substitute external PaddleOCR runtime; no private worker/unit seam was added. Existing `tests.test_subtitle_cli tests.test_cli` passed (52 tests at that checkpoint); the final focused additions passed separately (7 cases together, then the distinct-request/same-frame case). Compile and `git diff --check` passed. Existing timeout/Ctrl+C process-group cleanup tests passed in the regression suite.
- Limits: sequential decode remains intentional and separately profiled from OCR/model load. No real model or video benchmark was performed in this ticket. Sample placement/corroboration still retains old strict behavior pending tickets 02–03; this resolution does not complete the feature, parent tickets, or real-video validation ticket 04.
