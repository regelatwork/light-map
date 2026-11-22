# Vision Detectors (`light_map.vision.detectors`)

Token detection algorithms that locate physical tabletop tokens from camera frames using ArUco markers, white-flash silhouette segmentation, or structured-light dot displacement.

## Interface

- `[aruco_detector.py:ArucoTokenDetector]` — Detects ArUco markers (`detect_raw`), maps raw marker corners to 3D/world `Token` objects (`map_to_tokens`) with stereo triangulation, stereo coasting, or monocular fallback, and provides a combined `detect` method plus `set_calibration`, `set_extrinsics`, and `get_fov_roi`.
- `[flash_detector.py:FlashTokenDetector]` — Warps a white-flash camera frame into projector space, segments token blobs via adaptive thresholding and watershed (`detect`), and converts blobs to grid-snapped or centroid-based `Token` objects; exposes `set_calibration` and `set_extrinsics`.
- `[structured_light_detector.py:StructuredLightTokenDetector]` — Generates deterministic jittered hexagonal dot patterns (`get_scan_pattern`) and detects tokens from dot displacement and missing dots (`detect`) with global median-shift drift correction and grid/cluster grouping; exposes `set_calibration` and `set_extrinsics`.

## Invariants

- `[aruco_detector.py:ArucoTokenDetector.detect_raw]` deduplicates multiple detections of the same marker ID by keeping the marker with the largest `cv2.contourArea`, and downscales frames wider than `target_width` (`1920`) when `crop_offset is None` before rescaling corners back to original coordinates.
- `[aruco_detector.py:ArucoTokenDetector.map_to_tokens]` returns `[]` if `projection_model`, `projection_service`, and `stereo_triangulator` are all `None`; when stereo drops out, it coasts on the last stereo elevation for `mono_fallback_timeout_s` (default `2.0s`) and prunes stereo cache entries older than `60.0s` when cache size exceeds `50`.
- `[flash_detector.py:FlashTokenDetector._extract_tokens_from_markers]` ignores watershed markers with `marker_id <= 1` or area `< FLASH_MIN_BLOB_AREA` (`300`), and deduplicates grid cells via `found_cells` when `grid_spacing_svg > 0`.
- `[structured_light_detector.py:StructuredLightTokenDetector.get_scan_pattern]` uses a local `random.Random(SL_SEED)` (`42`) for deterministic, thread-safe dot generation clamped inside `SL_EDGE_MARGIN` (`12` px).
- `[structured_light_detector.py:StructuredLightTokenDetector.detect]` enforces `SL_MIN_GRAY_VAL` (`30`), `SL_MIN_CONTOUR_AREA` (`2`), `SL_SHIFT_THRESHOLD_PX` (`15.0`), and `SL_MISSING_THRESHOLD_PX` (`15.0`), and deduplicates grid-snapped tokens per `(gx, gy)` cell.

## Side Effects

- `[aruco_detector.py:ArucoTokenDetector.__init__]` reads optional `.npz` calibration and extrinsics files from disk via `np.load` and logs status/warnings via `logging`.
- `[aruco_detector.py:ArucoTokenDetector.map_to_tokens]` mutates internal stereo hysteresis caches (`_last_stereo_ts`, `_last_stereo_z`); `[aruco_detector.py:ArucoTokenDetector._get_fov_mask]` and `[structured_light_detector.py:StructuredLightTokenDetector._get_fov_mask]` cache `_fov_mask` and `_fov_mask_params`.
- `[flash_detector.py:FlashTokenDetector.detect]` writes timestamped PNG debug images to the current working directory via `DebugVisualizer.save_debug_image` when `debug_mode=True`.
- `[structured_light_detector.py:StructuredLightTokenDetector.detect]` writes timestamped PNG debug images (`debug_sl_*` and `debug_token_detection_sl_*`) to the current working directory via `cv2.imwrite` and `DebugVisualizer.save_debug_image` when `debug_mode=True`.

## Verification

```bash
pytest
```
