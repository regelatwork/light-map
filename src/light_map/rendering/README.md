# Rendering (`light_map.rendering`)

Layered frame composition, 2D/3D camera-to-projector geometry models, non-linear projector distortion correction, calibration pattern generators, and global UI overlay rendering.

## Interface

- `[renderer.py:Renderer]` — Composites an ordered stack of `Layer` instances into a BGR `output_buffer`, skipping compositing when neither the layer stack nor any layer version has changed.
- `[composition_utils.py:composite_patch]` — Blends a single `ImagePatch` in-place onto a BGR/BGRA buffer according to `LayerMode` (`BLOCKING`, `MASKED`, or `NORMAL` with uniform-alpha `cv2.addWeighted` fast path).
- `[overlay_renderer.py:OverlayRenderer]` — Generates BGRA `ImagePatch` lists for ghost tokens (`draw_ghost_tokens`), diagnostic overlays (`draw_debug_overlay`), and active notifications (`draw_notifications`).
- `[projection.py:CameraProjectionModel]` — Encapsulates camera intrinsics/extrinsics to reconstruct 3D/2D world points at a given `height_mm` (`reconstruct_world_points_3d`, `reconstruct_world_points`) and project 3D world points to camera pixels (`project_world_to_camera`).
- `[projection.py:Projector3DModel]` — Encapsulates projector 3D calibration and 2D homography, exposing `get_projector_center`, `is_calibrated_3d`, `project_world_to_projector`, and `load_from_storage`.
- `[projection.py:ProjectionService]` — Coordinates `CameraProjectionModel`, `Projector3DModel`, and optional distortion/PPI fallbacks in `project_camera_to_projector` to map camera pixels to parallax-corrected projector pixels.
- `[projector.py:generate_calibration_pattern]` — Generates a centered checkerboard BGR image and layout metadata dict (`square_size`, `border_size`, `start_x`, `start_y`, `rows`, `cols`).
- `[projector.py:compute_projector_homography]` — Detects chessboard corners in a captured camera image, corrects 180-degree rotation or mirroring using ArUco marker `0` if present, and returns `(transformation_matrix, camera_points, screen_points)`.
- `[projector.py:ProjectorDistortionModel]` — Computes screen-space homography residuals over a calibration grid and applies bilinearly interpolated non-linear corrections via `apply_correction` and `correct_theoretical_point`.
- `[stereo_pattern.py:generate_stereo_calibration_pattern]` — Generates the single-sweep stereo calibration pattern containing a 2x4 grid of `DICT_4X4_50` ArUco markers (`IDs 42-49`, 40mm spacing), a 100mm physical PPI ruler guide (`IDs 40-41`), and 4 corner square token targets (`IDs 0-3`).

### Subpackages

- [layers](./layers/README.md) — Composable `Layer` implementations for map, visibility, fog-of-war, masks, menus, cursors, and calibration overlays.
- [svg](./svg/README.md) — Modular SVG parser, OpenCV rasterizer, grid detector, and visibility-blocker extractor.

## Invariants

- `[renderer.py:Renderer.render]` returns `None` and performs no compositing when `layers == _last_layer_stack` and every layer's `get_current_version()` matches `last_layer_versions`.
- `[composition_utils.py:composite_patch]` clips patches partially or fully outside `[0, screen_width) x [0, screen_height)` before blending and uses out-of-place OpenCV operations for non-contiguous buffer ROIs.
- `[projection.py:Projector3DModel.get_projector_center]` falls back to nominal overhead `[0.0, 0.0, 1200.0]` mm when neither a non-zero `override` nor calibrated extrinsics are available.
- `[projection.py:ProjectionService.project_camera_to_projector]` returns an empty `(0, 2)` float32 array for empty inputs and aligns `target_z` sign with `camera_model.camera_center[2]`.
- `[projector.py:compute_projector_homography]` raises `RuntimeError` if `cv2.findChessboardCorners` fails to detect the inner grid.
- `[projector.py:ProjectorDistortionModel._interpolate_residual]` clamps out-of-bounds screen coordinates to edge grid residuals (nearest-neighbor extrapolation).
- `[overlay_renderer.py:OverlayRenderer.draw_notifications]` returns a 1x1 transparent patch at `(50, 100)` when no notifications are active so the layered renderer clears cached notification output.

## Side Effects

- `[composition_utils.py:composite_patch]` mutates the destination `buffer` array in place.
- `[renderer.py:Renderer.render]` overwrites `self.output_buffer` in place and updates `self.last_layer_versions` and `self._last_layer_stack`.
- `[projection.py:Projector3DModel.load_from_storage]` reads `projector_3d_calibration.npz` and `projector_calibration.npz` from disk via `np.load` and logs status/errors via `logging`.
- `[projector.py:compute_projector_homography]` logs orientation corrections via `logging.info`.

## Verification

```bash
pytest
```
