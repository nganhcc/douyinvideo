# Local OCR runtime investigation (2026-11-12)

Read-only repo/source investigation. Only /tmp probe files written; existing models reused, no downloads or dependency/model changes. No signal sent to user process by this investigator. Parent later reported user CLI exited and cleaned orphan OCR; its absence was checked before controlled probes.

## Runtime facts

- Host arm64,10 physical/logical CPU cores (`uname`, `sysctl`). Installed PaddleOCR3.3.3, PaddleX3.3.13, Paddle3.2.2.
- PaddleOCR `_constants.py:18-20`: default enable_mkldnn=True, cache capacity10, cpu_threads10. `_common_args.py:31-89` accepts cpu_threads and enable_mkldnn at PaddleOCR construction; CPU values forwarded via PaddlePredictorOption.
- Paddle version source says with_mkl=OFF and cuda=False. Actual lightweight inference probe confirms Config lacks set_mkldnn_cache_capacity, and recognizer pp_option.run_mode is `paddle`. PaddleX `inference/utils/misc.py:19-23` uses this Config capability check. Thus enabling mkldnn/cache tuning will not enable a supported acceleration path on this installed build. No GPU/MPS path demonstrated.
- `inference/models/common/static_infer.py:463-475` disables GPU, enables/disables MKLDNN per mode, then calls set_cpu_math_library_num_threads(cpu_threads).
- `otool -L .../paddle/libs/libblas.dylib` links Homebrew libopenblas.0.dylib and libgomp.1.dylib. Paddle cpu_threads may not capture all external BLAS threading behavior. Filtered environment read of original PID80974 showed OMP_NUM_THREADS,OPENBLAS_NUM_THREADS,VECLIB_MAXIMUM_THREADS,MKL_NUM_THREADS,FLAGS_paddle_num_threads,PADDLE_PDX_ENABLE_MKLDNN_BYDEFAULT all unset. No other environment values printed.

## Bounded first-frame probe

Probe script `/tmp/ttvideo-ocr-runtime-probe.py`, exact same FFmpeg-decoded BGR first frame PNG `/tmp/ttvideo-ocr-first-frame.png`, unchanged local server det/rec models, disabled orientation/unwarping. One prediction per freshly loaded model, no warmup. Startup measured separately. Each subprocess timeout100s, sequential runs. No full video benchmark. Raw JSON `/tmp/ttvideo-ocr-probe-10.json` and `/tmp/ttvideo-ocr-probe-1-blas1.json` retain texts/scores/boxes/polygons.

Initial measurements while original job partly competed: cpu_threads10 inference10.350s startup1.876s; cpu_threads1 inference10.096s startup1.830s. These are contaminated by original-job load and cannot demonstrate a speedup.

After original PID80974 absent, sequential measurements: cpu_threads1 with OPENBLAS_NUM_THREADS=1 and OMP_NUM_THREADS=1 inference9.319s startup1.698s; default cpu_threads10 with thread env unset inference9.199s startup1.399s. All70 texts, scores, boxes, and detector polygons exactly equal across every configuration. BLAS1 ratio default/BLAS1=0.987, so no demonstrated gain. Single cold predictions and shared-machine load remain limitations; do not select a default from a ~1% difference.

Visual first frame: Safari screen recording of Higgsfield page with navigation, body text and desktop chrome;70 text regions are plausible actual page content. No large Chinese subtitle appears on this first image. This first-frame probe is workload-specific, not representative full subtitle ground truth.

## Crop / batching facts and implications

- `paddlex/configs/pipelines/OCR.yaml`: recognition batch_size6. `pipelines/ocr/pipeline.py:397-449` crops detector polygons, optionally rotates, sorts crops by width/height ratio per frame, invokes text_rec_model, then restores original region order. Existing code disables orientation.
- Crop operator `pipelines/components/common/crop_image_regions.py:149-192` uses polygon edge norms, cv2 perspective warp, INTER_CUBIC, BORDER_REPLICATE; vertical crops aspect>=1.5 rotated90. An axis-aligned bounding box crop is not equivalent.
- `models/text_recognition/processors.py:31-89` preprocesses each crop separately: BGR image normalized float32 (pixel/255-.5)/.5, height48, width at least320, at most3200; resize widths use floor/ceil rules. `ToBatch:305-342` then zero pads each crop to maximum normalized width of its batch and stacks. Predictor `predictor.py:88-132` infers the padded tensor and decodes CTC; full batch context therefore matters.
- Removing cached hits before invoking predictor can change padding width/group boundaries and therefore alter predictions for misses. A raw-crop-only per-crop cache is not proven exact. Keep existing exact whole-batch cache as safe fallback.
- Conservative finer reuse: keep full inference tensor shape and raw batch ordering unchanged; reuse entire batches, and potentially deduplicate same whole-batch keys across frames. A finer sample cache needs normalized padded input identity (including effective width/config), and tests of inference independence across changed batch size; a width-only raw-crop key by itself does not prove numerical identity.
- Changing recognizer batch_size1 stabilizes per-crop padding but changes baseline semantics and may be slower; not justified without controlled quality/performance evidence. Do not force static input_shape to match batch width: staticResize stretches each crop and differs from resize+right-padding.
- For more aggressive safe per-crop reuse, intercept already normalized/padded inference tensors and cache each sample with complete effective tensor key; infer only misses while restoring output order, then verify exact texts/boxes/scores on baseline clips. Batch-size numerical differences still require validation. Only turn this on after evidence, retain flag-off path.

## Recommended next actions

1. Keep cpu_threads10 default; expose optional setting for future representative controlled checks. Do not promise MKLDNN/GPU improvement on this installation.
2. Instrument detector predictor, recognition predictor and decoder/write stages; measure pipeline and static infer separately. Count crops, batches, cache hits, effective widths, inference calls. Preserve full detector/timestamp contracts.
3. Avoid enabling built-in `PADDLE_PDX_INFER_BENCHMARK` blindly: local benchmark utility has iteration/warmup machinery; lightweight perf_counter wrappers give one-pass measurements without replay.
4. Add exact normalized tensor cache only with explicit width/batch tests and bounded memory, or retain whole-batch cache and first measure natural hit rate. Approximate crop matching requires separate content/position/time quality gate.
5. Later benchmark sequential representative beginning/middle/end clips with unchanged full-frame detector and same local models, controlling thread settings and recording output equality. No threading result here meets5× target; cache/ROI must be investigated with evidence.

## Approximate-key experiments and release decision

Two temporary prototypes were tested outside the repository against the same first three source frames. Neither is shipped.

- A binary foreground mask from the mean normalized RGB channels, retaining exact mask bits and geometry, took19.887s against27.945s for the exact cache. It changed49 recognized texts and63 confidence values; dim text on dark backgrounds collapsed to indistinguishable masks. Detector boxes stayed unchanged. This speedup fails the content gate.
- A refinement trimmed trailing zero padding and used the mask only when normalized grayscale p95−p5 was at least0.2 and foreground fraction was between0.01 and0.99; other samples retained exact keys. It took26.449s, only about5.4% less than the exact cache, and still changed one recognized text (`今` to `2` in a tiny top-bar box), plus13 confidence values. It also fails the content gate.

These results reject these two designs, not all possible approximate matching. No approximate cache is enabled or included in product code. Full-frame pixel-change measurements on the first four frames also span the whole image, including after pixel-difference thresholds; a simple changed-rectangle ROI has no demonstrated benefit here. Reducing detector frequency or restricting its region needs a separately validated design for brief and moving subtitles. The5× target remains unmet; this iteration does not establish full-video or five-minute acceptance.
