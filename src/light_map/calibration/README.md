# `light_map.calibration`

Canonical calibration package for camera intrinsics/extrinsics, projector homography and PPI estimation, interactive calibration scenes, CLI calibration entry points, stereo calibration Pydantic models, ArUco marker detection, ROI parallax envelopes, token height management, and sequential stereo calibration solvers/wizard.

## Interface

- `[calibration.py:load_calibration_images]`, `[calibration.py:find_corners]`, `[calibration.py:process_chessboard_images]`, `[calibration.py:save_camera_calibration]`, `[calibration.py:save_camera_extrinsics]`, `[calibration.py:calibrate_camera_from_images]`: Chessboard corner detection, `cv2.calibrateCamera` intrinsics solver, and `.npz` persistence (`CHECKERBOARD_DIMS`, `CALIBRATION_FILE`).
- `[calibration_logic.py:run_calibration_sequence]`, `[calibration_logic.py:calculate_ppi_from_frame]`, `[calibration_logic.py:solve_table_transform_from_ppi]`, `[calibration_logic.py:calibrate_extrinsics]`, `[calibration_logic.py:resolve_camera_roles]`, `[calibration_logic.py:solve_joint_extrinsics]`, `[calibration_logic.py:resolve_lens_intrinsics]`, `[calibration_logic.py:filter_candidate_tokens]`: Projector pattern capture sequence, ruler-based PPI calculation (markers 40–41), `cv2.solvePnPRansac` / `cv2.stereoCalibrate` extrinsics solvers, camera-role discovery, intrinsics file resolution, and positive-height token filtering.
- `[calibration_scenes.py:IntrinsicsCalibrationScene]`, `[calibration_scenes.py:GridOverlay]`, `[calibration_scenes.py:MapGridCalibrationScene]`, `[calibration_scenes.py:StereoCalibStage]`, `[calibration_scenes.py:StereoCalibrationScene]`: Interactive calibration scenes for chessboard intrinsics, gesture-driven map grid alignment, and unified dual-camera stereo calibration; also exports deprecated subclasses (`FlashCalibrationScene`, `ProjectorCalibrationScene`, `ExtrinsicsCalibrationScene`, `PpiCalibrationScene`, `Projector3DCalibrationScene`) and legacy enums (`FlashCalibStage`, `Projector3DCalibStage`).
- `[cli.py:run_calibrate]`, `[cli.py:run_projector_calibrate]`: Package-level CLI runners for `light-map calibrate` and `light-map projector-calibrate`.
- `[intrinsics_loader.py:load_intrinsics]`: Loads `(K, dist)` from `camera_{left,right}_calibration.npz` or `camera_calibration.npz` under `base_path`, falling back to default 640x480 intrinsics.
- `[marker_detector.py:MarkerDetector]`: `cv2.aruco.ArucoDetector` wrapper for `DICT_4X4_50` returning `(id, corners)` tuples (`detect`).
- `[models.py:LensIntrinsics]`, `[models.py:StereoExtrinsics]`, `[models.py:SensorROI]`, `[models.py:CalibrationResult]`: Canonical Pydantic calibration data models (`CalibrationResult` supports dict-like `__contains__`/`__getitem__` including `"R"` and `"t"`).
- `[roi_calculator.py:compute_roi_pass1]`, `[roi_calculator.py:compute_roi_pass2]`: Two-pass ROI computation — Pass 1 uncalibrated bounds from grid markers 42–49 (+10% margin) and Pass 2 3D parallax volume envelope (`Z=0` and `Z=max_height_mm * 1.05`, +5% margin, discarding points with `Z_cam <= 10.0` mm).
- `[sequential_solver.py:SequentialSolver]`: Three-phase stereo solver (`solve_phase1_table_scale`, `solve_phase2_stereo_extrinsics`, `solve_phase3_auto_discovery`) used by `StereoCalibrationWizard`.
- `[stereo_solver.py:compute_rotation_angle]`, `[stereo_solver.py:SequentialSolver]`: Multi-phase stereo calibration solver (`solve`) with Rodrigues trace angle validation, camera-role swap on `T_stereo[0] < 0`, and tabletop extrinsics/ROI derivation.
- `[token_manager.py:Token]`, `[token_manager.py:TokenManager]`: Loads `tokens.json`, resolves profile heights, and filters candidate tokens with positive `height_mm` (`get_candidate_tokens`, `get_token_by_id`).
- `[utils.py:load_calibration_npz]`, `[utils.py:resolve_lens_intrinsics]`, `[utils.py:get_marker_partition]`, `[utils.py:compute_roi_pass2_points]`: Stereo calibration `.npz` loader, `DICT_4X4_50` marker ID partitioning (`0-39`, `40-41`, `42-49`), and 3D-point ROI projection helper.
- `[wizard.py:StereoCalibrationWizard]`: End-to-end calibration runner (`run_calibration`) coordinating `MarkerDetector`, `TokenManager`, `load_intrinsics`, `SequentialSolver`, and `compute_roi_pass2`.

## Invariants

- `[calibration_logic.py:calculate_ppi_from_frame]`: Requires both ArUco ruler markers `40` and `41` to compute PPI; returns `None` otherwise.
- `[calibration_logic.py:calibrate_extrinsics]`, `[calibration_logic.py:solve_joint_extrinsics]`: Requires at least 4 combined 3D–2D point correspondences to invoke `cv2.solvePnPRansac` / `cv2.stereoCalibrate`.
- `[calibration_logic.py:filter_candidate_tokens]`: Restricts candidate calibration tokens to user token IDs `0..39` with strictly positive `height_mm`.
- `[calibration_scenes.py:StereoCalibrationScene._solve_stereo_calibration]`: Requires at least 3 common markers and 6 corner correspondences visible in both cameras (outside test mode, raises `ValueError`); marks ruler/grid markers `40..49` at `Z=0.0` mm.
- `[sequential_solver.py:SequentialSolver.solve_phase2_stereo_extrinsics]`: Requires exactly 12 markers per camera (8 grid markers 42–49 + 4 tokens 0–3); raises `ValueError` otherwise.
- `[sequential_solver.py:SequentialSolver.solve_phase3_auto_discovery]`: Rejects inter-camera rotation exceeding 10 degrees by raising `RuntimeError`.
- `[stereo_solver.py:compute_rotation_angle]`: Rejects improper rotation matrices (`det < 0`) with `ValueError`.
- `[stereo_solver.py:SequentialSolver.solve]`: Enforces `T_stereo[0] >= 0` by swapping camera roles when negative; `_solve_phase_2` requires `>= 4` common markers.
- `[utils.py:get_marker_partition]`: Strictly partitions `DICT_4X4_50` IDs into disjoint ranges `0-39` (`user_tokens`), `40-41` (`ppi_ruler`), and `42-49` (`projected_arena`).
- `[wizard.py:StereoCalibrationWizard.run_calibration]`: Requires ruler markers 40 and 41 in both cameras and all 12 target IDs (`42..49`, `0..3`); swaps `roi_left` and `roi_right` when `t_stereo[0] < 0`.

## Side Effects

- `[calibration.py:save_camera_calibration]`, `[calibration.py:save_camera_extrinsics]`: Writes `.npz` files to disk via `np.savez`.
- `[calibration.py:load_calibration_images]`, `[calibration.py:calibrate_camera_from_images]`: Globs and reads image files from disk via `cv2.imread`.
- `[calibration_logic.py:run_calibration_sequence]`: Opens/closes a fullscreen `ProjectorWindow`, reads frames from `Camera`, sleeps during settle loop, and writes `captured_frame.jpg` to disk.
- `[cli.py:run_calibrate]`, `[cli.py:run_projector_calibrate]`: Creates storage directories, initializes logging, opens `Camera()`, projects calibration patterns, and writes `camera_calibration.npz`, `projector_calibration.npz`, `camera_extrinsics.npz`, and `MapConfigManager` state.
- `[calibration_logic.py:resolve_lens_intrinsics]`, `[intrinsics_loader.py:load_intrinsics]`, `[utils.py:load_calibration_npz]`: Reads `.npz` files from disk via `np.load`.
- `[calibration_logic.py:filter_candidate_tokens]`, `[token_manager.py:TokenManager._load_data]`: Reads `tokens.json` from disk.
- `[calibration_scenes.py:IntrinsicsCalibrationScene]`, `[calibration_scenes.py:MapGridCalibrationScene]`, `[calibration_scenes.py:StereoCalibrationScene]`: Mutates `WorldState.calibration` and grid metadata, saves calibration files/config, schedules/cancels `TimerKey.CALIBRATION_STAGE`, updates `AppContext.stereo_triangulator`, and posts notifications.

## Verification

```bash
pytest
```
