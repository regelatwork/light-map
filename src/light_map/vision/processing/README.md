# Vision Processing (`light_map.vision.processing`)

Post-detection vision processing: hand convex-hull masking, MediaPipe-to-`HandInput` conversion, temporal token filtering and grid snapping, multi-source token merging, and unified token detection dispatch.

## Interface

- `[hand_masker.py:HandMasker]` — Provides GM-position input masking (`is_point_masked`), convex-hull extraction with temporal persistence (`get_mask_hulls`, `compute_hulls`), and cached binary mask rasterization (`generate_mask_image`).
- `[input_processor.py:DummyResults]` — Adapter wrapping serialized IPC landmark/handedness dictionaries into MediaPipe-compatible `multi_hand_landmarks` / `multi_handedness` objects.
- `[input_processor.py:InputProcessor]` — Converts MediaPipe results into projector-space `HandInput` objects (`convert_mediapipe_to_inputs`), computing pointing unit vectors, virtual cursor extensions, and GM-position input filtering.
- `[token_filter.py:TokenFilter]` — Applies map-bounds filtering, exponential smoothing (`alpha`), occlusion retention (`occlusion_timeout_ms`), and square/hex grid snapping (`update`).
- `[token_merge_manager.py:TokenMergeManager]` — Tracks physical and remote `ResultType.ARUCO` token streams (`update_source`), compares semantic changes (`_tokens_equal`), and merges snapped or raw tokens (`get_merged_tokens`, `get_merged_raw_tokens`) according to `TokenMergePolicy` (`set_policy`).
- `[token_tracker.py:TokenTracker]` — Unified facade dispatching `detect_tokens` across `ArucoTokenDetector`, `StructuredLightTokenDetector`, and `FlashTokenDetector`, plus `get_scan_pattern`, `set_aruco_calibration`, and synchronized `debug_mode` property.

## Invariants

- `[hand_masker.py:HandMasker.is_point_masked]` always returns `False` for points inside `[0, width) x [0, height)` and returns `True` for outside points when `gm_position == GmPosition.NONE`.
- `[hand_masker.py:HandMasker.compute_hulls]` retains `last_hulls` while `current_time - last_detection_time <= persistence_seconds`, then clears `last_hulls` once expired.
- `[input_processor.py:InputProcessor.convert_mediapipe_to_inputs]` uses MediaPipe landmark `8` (`INDEX_FINGER_TIP`) for position, landmark `6` (`INDEX_FINGER_PIP`) for `GestureType.POINTING` ray direction, and filters out hands rejected by `HandMasker.is_point_masked`.
- `[token_filter.py:TokenFilter.update]` operates on `dataclasses.replace` copies of input tokens, immediately purges tokens that fall outside `map_bounds`, snaps odd-sized square tokens to cell centers and even-sized square tokens to grid intersections, and retains missing tokens with `is_occluded=True` while `elapsed < occlusion_timeout_s`.
- `[token_merge_manager.py:TokenMergeManager.update_source]` ignores results where `result.type != ResultType.ARUCO` or `"tokens"` is absent; `_tokens_equal` compares grid coordinates when present or world coordinates within `1.0` unit tolerance plus occlusion/duplicate flags.
- `[token_tracker.py:TokenTracker.detect_tokens]` returns `[]` when both `frame_white` and `frame_pattern` are `None`, and falls back to `FlashTokenDetector` when `algorithm == TokenDetectionAlgorithm.STRUCTURED_LIGHT` and `frame_dark is None`.

## Side Effects

- `[hand_masker.py:HandMasker]` mutates internal persistence and mask caches (`last_hulls`, `last_detection_time`, `_cached_mask`, `_cached_hulls_hash`, `_cached_params`).
- `[token_filter.py:TokenFilter.update]` mutates internal tracking dictionaries (`last_seen_tokens`, `last_seen_times`).
- `[token_merge_manager.py:TokenMergeManager]` mutates internal source token lists (`_physical_tokens`, `_remote_tokens`, `_physical_raw_tokens`, `_remote_raw_tokens`) and `policy`.
- `[token_tracker.py:TokenTracker]` propagates `debug_mode` and calibration matrices to its child detectors (`_aruco_detector`, `_flash_detector`, `_sl_detector`).
- `[input_processor.py:InputProcessor._project_to_projector]` logs warnings via `logging.warning` if 3D projection fails and falls back to homography.

## Verification

```bash
pytest
```
