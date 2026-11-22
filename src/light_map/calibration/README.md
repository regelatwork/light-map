# `light_map.calibration`

Camera intrinsics/extrinsics calibration, projector homography and PPI estimation, interactive calibration scenes, canonical stereo calibration Pydantic models, ArUco marker detection, ROI parallax envelope calculation, token height resolution, and sequential stereo calibration solvers/wizard.

## Interface

- `[calibration.py:load_calibration_images]`, `[calibration.py:find_corners]`, `[calibration.py:process_chessboard_images]`, `[calibration.py:save_camera_calibration]`, `[calibration.py:save_camera_extrinsics]`, `[calibration.py:calibrate_camera_from_images]`: Chessboard corner detection, `cv2.calibrateCamera` intrinsics solver, and `.npz` persistence (`CHECKERBOARD_DIMS`, `CALIBRATION_FILE`).
- `[calibration_logic.py:run_calibration_sequence]`, `[calibration_logic.py:calculate_ppi_from_frame]`, `[calibration_logic.py:solve_table_transform_from_ppi]`, `[calibration_logic.py:calibrate_extrinsics]`, `[calibration_logic.py:resolve_camera_roles]`, `[calibration_logic.py:solve_joint_extrinsics]`, `[calibration_logic.py:resolve_lens_intrinsics]`, `[calibration_logic.py:filter_candidate_tokens]`: Projector pattern capture sequence, ruler-based PPI calculation (markers 40–41), `cv2.solvePnPRansac` / `cv2.stereoCalibrate` extrinsics solvers, camera-role discovery, intrinsics file resolution, and positive-height token filtering.
- `[calibration_scenes.py:IntrinsicsCalibrationScene]`, `[calibration_scenes.py:GridOverlay]`, `[calibration_scenes.py:MapGridCalibrationScene]`, `[calibration_scenes.py:StereoCalibStage]`, `[calibration_scenes.py:StereoCalibrationScene]`: Interactive calibration scenes for chessboard intrinsics, gesture-driven map grid alignment, and unified dual-camera stereo calibration; also exports deprecated subclasses (`FlashCalibrationScene`, `ProjectorCalibrationScene`, `ExtrinsicsCalibrationScene`, `PpiCalibrationScene`, `Projector3DCalibrationScene`) and legacy enums (`FlashCalibStage`, `Projector3DCalibStage`).
- `[intrinsics_loader.py:load_intrinsics]`: Loads `(K, dist)` from `camera_{left,right}_calibration.npz` or `camera_calibration.npz` under `base_path`, falling back to default 640x480 intrinsics.
- `[lens_resolver.py:resolve_lens_intrinsics]`: Loads `(camera_matrix, distortion_coefficients)` from `.npz` files adjacent to the module, raising `FileNotFoundError` if missing.
- `[marker_detector.py:MarkerDetector]`: `cv2.aruco.ArucoDetector` wrapper for `DICT_4X4_50` returning `(id, corners)` tuples (`detect`).
- `[models.py:LensIntrinsics]`, `[models.py:StereoExtrinsics]`, `[models.py:SensorROI]`, `[models.py:CalibrationResult]`: Canonical Pydantic calibration data models (`CalibrationResult` supports dict-like `__contains__`/`__getitem__` including `"R"` and `"t"`).
- `[roi.py:calculate_roi]`: Projects tabletop corners at `Z=0` and `Z=200` mm through both cameras and returns `[min_x, min_y, max_x, max_y]` ROIs with 5% width margin.
- `[roi_calculator.py:compute_roi_pass1]`, `[roi_calculator.py:compute_roi_pass2]`: Two-pass ROI computation — Pass 1 uncalibrated bounds from grid markers 42–49 (+10% margin) and Pass 2 3D parallax volume envelope (`Z=0` and `Z=max_height_mm * 1.05`, +5% margin, discarding points with `Z_cam <= 10.0` mm).
- `[sequential_solver.py:SequentialSolver]`: Three-phase stereo solver (`solve_phase1_table_scale`, `solve_phase2_stereo_extrinsics`, `solve_phase3_auto_discovery`) using ruler markers 40–41, 2x4 grid markers 42–49, and corner tokens 0–3.
- `[solver.py:SequentialStereoSolver]`: Four-phase stereo solver (`solve`, `solve_phase_1`, `solve_phase_2`, `solve_phase_3`, `solve_phase_4`) integrating projector homography, joint extrinsics, role assignment, and two-pass ROI computation.
- `[token_manager.py:Token]`, `[token_manager.py:TokenManager]`: Loads `tokens.json`, resolves profile heights, and filters candidate tokens with positive `height_mm` (`get_candidate_tokens`, `get_token_by_id`).
- `[token_resolver.py:TokenResolver]`: Resolves token heights (`resolve_height`, `get_height_map`), sizes (`get_token_sizes`), and candidate user token IDs 0–39 (`get_candidate_tokens`) from `tokens.json`.
- `[wizard.py:StereoCalibrationWizard]`: End-to-end calibration runner (`run_calibration`) coordinating `MarkerDetector`, `TokenManager`, `load_intrinsics`, `SequentialSolver`, and `compute_roi_pass2`.

## Invariants

- `[calibration_logic.py:calculate_ppi_from_frame]`: Requires both ArUco ruler markers `40` and `41` to compute PPI; returns `None` otherwise.
- `[calibration_logic.py:calibrate_extrinsics]`, `[calibration_logic.py:solve_joint_extrinsics]`: Requires at least 4 combined 3D–2D point correspondences to invoke `cv2.solvePnPRansac` / `cv2.stereoCalibrate`.
- `[calibration_logic.py:filter_candidate_tokens]`, `[token_resolver.py:TokenResolver.get_candidate_tokens]`: Restricts candidate calibration tokens to user token IDs `0..39` with strictly positive `height_mm`.
- `[calibration_scenes.py:StereoCalibrationScene._solve_stereo_calibration]`: Requires at least 3 common markers and 6 corner correspondences visible in both cameras (outside test mode, raises `ValueError`); marks ruler/grid markers `40..49` at `Z=0.0` mm.
- `[sequential_solver.py:SequentialSolver.solve_phase2_stereo_extrinsics]`: Requires exactly 12 markers per camera (8 grid markers 42–49 + 4 tokens 0–3); raises `ValueError` otherwise.
- `[sequential_solver.py:SequentialSolver.solve_phase3_auto_discovery]`: Rejects inter-camera rotation exceeding 10 degrees by raising `RuntimeError`.
- `[wizard.py:StereoCalibrationWizard.run_calibration]`: Requires ruler markers 40 and 41 in both cameras and all 12 target IDs (`42..49`, `0..3`); swaps `roi_left` and `roi_right` when `t_stereo[0] < 0`.

## Side Effects

- `[calibration.py:save_camera_calibration]`, `[calibration.py:save_camera_extrinsics]`: Writes `.npz` files to disk via `np.savez`.
- `[calibration.py:load_calibration_images]`, `[calibration.py:calibrate_camera_from_images]`: Globs and reads image files from disk via `cv2.imread`.
- `[calibration_logic.py:run_calibration_sequence]`: Opens/closes a fullscreen `ProjectorWindow`, reads frames from `Camera`, sleeps during settle loop, and writes `captured_frame.jpg` to disk.
- `[calibration_logic.py:resolve_lens_intrinsics]`, `[intrinsics_loader.py:load_intrinsics]`, `[lens_resolver.py:resolve_lens_intrinsics]`: Reads `.npz` files from disk via `np.load`.
- `[calibration_logic.py:filter_candidate_tokens]`, `[token_manager.py:TokenManager._load_data]`, `[token_resolver.py:TokenResolver.load_tokens]`: Reads `tokens.json` from disk.
- `[calibration_scenes.py:IntrinsicsCalibrationScene]`, `[calibration_scenes.py:MapGridCalibrationScene]`, `[calibration_scenes.py:StereoCalibrationScene]`: Mutates `WorldState.calibration` and grid metadata, saves `camera_calibration.npz` / map grid config / `stereo_calibration.json`, schedules/cancels `TimerKey.CALIBRATION_STAGE` timers, updates `AppContext.stereo_triangulator`, and posts notifications.

## Verification

```bash
pytest
```
