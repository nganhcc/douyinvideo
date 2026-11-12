# Review OCR thưa

Phạm vi triển khai: `a7757ec...b760b8b`; bản sửa duy nhất cho finding: `01fc98e`. Hai trục được review độc lập; kết quả gốc và xác minh sau sửa giữ riêng dưới đây.

## Standards

Range: `a7757ec618538a05f5f5b473a4af9cb71fd8454a...b760b8b`.

**Zero documented breaches. Zero material new code smells.**

Reviewed all changed implementation/test hunks and related spec, ticket, README, and validation-document changes against `AGENTS.md`, `docs/agents/domain.md`, `docs/agents/issue-tracker.md`, `docs/agents/triage-labels.md`, `GLOSSARY.md`, and `.scratch/sparse-subtitle-ocr/spec.md`. There is no `docs/adr/` directory.

The changed tests continue to invoke the public `translate_video.py` CLI. Their manifest/counter assertions exercise the explicitly documented sampling-budget contract; external OCR/model substitutions do not add a private application-function seam. Requirements overridden by the approved sparse design were updated in the old specs/tickets, while outstanding real-content and five-minute workload acceptance remains explicitly open. Status labels retain the documented five-label vocabulary, with completion recorded separately.

The large boolean-parameter fixture and existing pipeline-module responsibilities predate this range; their limited extensions do not justify a new material smell finding or broad refactoring requirement. Local boundary duplication of the small empty matches schema is not independently material.

Read-only review; no tests, benchmarks, or user output files modified.

## Spec

Spec axis — baseline a7757ec to HEAD b760b8b

[P2] Preserve ASR when a credible sampled OCR reading contradicts the correction.
Spec `.scratch/sparse-subtitle-ocr/spec.md:16` says “Không đủ bằng chứng OCR để sửa lời thoại hoặc có bất đồng: giữ ASR và tiếp tục”; the corroboration requirement also says “OCR bất đồng ... thì giữ ASR”. In `translate_video.py:512–516`, an OCR reading differing at a single high-confidence ASR character is not recorded as a disagreement at all; other disagreements require two timestamps. Then `translate_video.py:530–536` excludes that reading from the correction candidates because it changes a confident character, allowing the remaining two readings to rewrite ASR. The conflict is silently discarded rather than causing fallback.

Confirmed through the public CLI using existing external-runtime fixtures, no source edits/private-seam tests/model inference: a 31-second source segment `你好世畀`, token probabilities `你好世=.99`, `畀=.1`; sampled OCR `.5s=你好世界`, `2s=你好世界`, `30s=你们世畀`, each confidence `.99`, same valid bottom box. These three samples exactly fit the initial/30s manifest. Expected retained source `你好世畀`; actual successful CLI log publishes `你好世界 | Việt`. A credible conflicting reading should veto the rewrite and retain ASR.

No other confirmed requirement gaps or unrequested scope found. Reviewed finite sample/frame deduplication, real timestamps, no fabricated absence, optional OCR/weak-token fallback versus mandatory failures, source-time placement hold, timeout/cancellation, and validation claims. The real 49.306s OCR / 145.763s total claims agree with stored evidence; the synthetic 300s fixture limitation and absence of an end-to-end baseline ratio are explicit. Original strict per-frame/no-overlap/fail-on-uncertainty requirements are superseded. Qwen3:8b and Mai Anh1.6× remain unchanged.

## Xác minh sau sửa

Final read-only verification of pending implementation at /tmp/ttvideo-sparse-review

P2 fully resolved, including its structural variants. translate_video.py:512–515 now requires each non-equal OCR edit to be an equal-span replacement wholly within uncertain ASR indices. Any credible insert/delete, unequal-span replacement or change outside uncertain source characters vetoes correction, while existing region/confidence/ratio gates remain intact. This meets sparse spec.md:16's ASR-retention rule for the reviewed conflict cases.

Independently reran both exact public CLI counterexamples against the final pending code using external model substitutes, no repository edits or private-seam tests:

- ASR 你好世畀 (你好世=.99, 畀=.1); .5s/2s OCR你好世界 and30s OCR你们世畀, each confidence .99, same bottom box. PASS: successful output retains 你好世畀.
- ASR 甲乙丙丁戊己庚辛 (first seven chars=.99, 辛=.1); .5s/2s OCR甲乙丙丁戊己庚新 and30s OCR啊甲乙丙丁戊己庚, each confidence .99, same bottom box. PASS: successful output retains 甲乙丙丁戊己庚辛.

Both use the exact initial/30s manifest schedule in a 31s clip. The second proves compensating insertion/deletion can no longer bypass fallback. Combined run elapsed 2.175s. Existing additional structural/weak/unrelated regression coverage was inspected; no remaining requirements gap found within the review scope. Original findings in /tmp/ttvideo-sparse-spec-review.md describe the pre-fix revision.

No real model run required: the change only restricts OCR corrections, and the archived real-video run performed no corrections. Existing measured timings remain correctly attributed to its predecessor revision.

## Kiểm thử và kết quả

- Bộ repo trước lần tổng quát hóa opcode cuối: 71 test, 5 skip, đạt; sau bản sửa opcode cuối, toàn bộ 49 test CLI phụ đề đạt. Hai ca counterexample được reviewer chạy lại độc lập và đạt. Không thêm seam kiểm thử riêng cho hàm nội bộ.
- Video thật đã đo tại revision `3f1ff17`: OCR 49,306 giây, tổng 145,763 giây. [Bằng chứng sau sửa](validation/2026-11-12-review-fix-evidence.json) cho thấy mỗi đoạn ASR có nhiều nhất một quan sát OCR, không thể có sửa ASR theo chính sách cũ hoặc mới; không tuyên bố đã chạy lại benchmark trên revision cuối.
- Review không mở rộng thành nghiệm thu chất lượng toàn sản phẩm hoặc workload video thực 300 giây; các ticket gốc còn mở.

Standards: 0 finding. Spec: 1 finding P2, đã sửa và xác minh; không còn finding chưa xử lý trong phạm vi này.
