# `light_map.core.calibration`

Stereo calibration data model re-exports, sequential multi-phase stereo calibration solver, lens intrinsics/ROI utilities, and calibration wizard.

## Interface

- `[models.py:CalibrationResult]`, `[models.py:LensIntrinsics]`, `[models.py:SensorROI]`, `[models.py:StereoExtrinsics]`: Backward-compatible re-exports from `light_map.calibration.models`.
- `[solver.py:compute_rotation_angle]`: Computes the rotation angle in radians from a 3x3 rotation matrix using Rodrigues' trace theorem (`cos(theta) = (Tr(R) - 1) / 2`).
- `[solver.py:SequentialSolver]`: Multi-phase stereo calibration solver (`solve`) executing Phase 1 (PPI scale from ruler markers 40–41 and Z=0 tabletop homography from markers 42–49), Phase 2 (joint non-planar `cv2.stereoCalibrate` with `CALIB_FIX_INTRINSIC`), and Phase 3 (orientation verification, camera-role swap, `cv2.solvePnP` tabletop extrinsics, and two-pass ROI envelope).
- `[utils.py:load_calibration_npz]`: Loads `K` and `dist` arrays from a NumPy `.npz` file.
- `[utils.py:resolve_lens_intrinsics]`: Resolves left/right camera intrinsics from `calibration_data/camera_{left,right}_calibration.npz` with fallback to `calibration_data/camera_calibration.npz` and finally default dummy intrinsics.
- `[utils.py:get_marker_partition]`: Returns the `DICT_4X4_50` marker ID partition (`user_tokens`: 0–39, `ppi_ruler`: 40–41, `projected_arena`: 42–49).
- `[utils.py:compute_roi_pass2]`: Projects 3D points into left and right cameras via `cv2.projectPoints`, clamps bounding boxes to `sensor_res`, and expands each ROI by a 5% safety margin.
- `[wizard.py:CalibrationWizard]`: Orchestrates `run_calibration` by resolving lens intrinsics, partitioning detections, resolving positive token heights from `tokens.json`, running `SequentialSolver.solve`, and saving `stereo_calibration.json`.

## Invariants

- `[solver.py:compute_rotation_angle]`: Rejects improper rotation matrices (reflections where `det(R[:3, :3]) < 0`) by raising `ValueError`.
- `[solver.py:SequentialSolver.solve]`: Enforces positive stereo baseline translation along X (`T_stereo[0] >= 0`) by swapping camera roles (`R = R.T`, `T = -R @ T_raw`) whenever `T_stereo[0] < 0`.
- `[solver.py:SequentialSolver._solve_phase_2]`: Requires at least 4 common markers visible in both cameras to run `cv2.stereoCalibrate`; otherwise returns identity rotation and default `[0.128, 0, 0]` translation.
- `[utils.py:get_marker_partition]`: Marker IDs are strictly partitioned into disjoint ranges: 0–39 (`user_tokens`), 40–41 (`ppi_ruler`), and 42–49 (`projected_arena`).
- `[wizard.py:CalibrationWizard._resolve_token_heights]`: Only tokens with strictly positive resolved heights (`h > 0`) are included in calibration; tokens lacking explicit or profile height default to `50.0` mm.

## Side Effects

- `[utils.py:load_calibration_npz]`, `[utils.py:resolve_lens_intrinsics]`: Reads `.npz` calibration files from disk under `calibration_data/`.
- `[wizard.py:CalibrationWizard.__init__]`: Opens and reads `tokens_json_path` from disk.
- `[wizard.py:CalibrationWizard._save_calibration_result]`: Writes `stereo_calibration.json` to `StorageManager().get_data_path("stereo_calibration.json")` via `ConfigStore.save` and attempts to write a local copy to `./stereo_calibration.json`.

## Verification

```bash
pytest
```
