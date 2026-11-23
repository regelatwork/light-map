# Scripts

Standalone CLI utilities for environment setup, camera/projector calibration, ArUco/QR asset generation, TypeScript config schema synchronization, desktop packaging, and automated verification harnesses (`__init__.py` is an empty package marker).

## Interface

- `[bless_tactical_tests.py:bless]` (`bless(case_name=None)`): Copies one or all tactical test result JSON files from `tests/tactical_cases/results` to `tests/tactical_cases/golden`. CLI: `python3 scripts/bless_tactical_tests.py [case_name]`.
- `[build-opencv.sh]`: Shell script that clones `opencv-python` branch `4.x`, builds a wheel with GStreamer and GTK enabled (`-DWITH_GSTREAMER=ON -DWITH_GTK=ON -DBUILD_EXAMPLES=OFF`), and force-reinstalls it via `python3.12 -m pip`.
- `[calculate_poses.py:get_position]` (`get_position(rotation_vector, translation_vector)`): Computes 3D world coordinates (`-R^T @ t`) from Rodrigues rotation and translation vectors.
- `[calculate_poses.py:main]` (`main()`): CLI entry point that loads camera extrinsics, projector 3D calibration, and optional config overrides to print 3D poses in millimeters.
- `[calibrate.py:main]` (`main()`): Thin CLI wrapper delegating camera intrinsics calibration to `light_map.calibration.cli:run_calibrate`. CLI flags: `--base-dir`, `--image-dir` (default `./images`).
- `[detect_aruco.py:detect_aruco]` (`detect_aruco()`): CLI entry point that captures a frame from `Camera`, detects `DICT_4X4_50` markers, annotates IDs and pixel side lengths, and saves `detected_markers.png`.
- `[generate_aruco.py:img_to_b64]` (`img_to_b64(img)`): Encodes a marker image array as a base64 PNG string.
- `[generate_aruco.py:generate_aruco_svg]` (`generate_aruco_svg(filename, mode, marker_size_in=1.0)`): Generates an SVG sheet of `DICT_4X4_50` ArUco markers in `sizes` or `grid` (5x4) mode. CLI flags: `--mode {sizes,grid}`, `--size`, `--size-mm`, `--output` (default `aruco_markers.svg`).
- `[generate_calibration_target.py:generate_target]` (`generate_target(filename="calibration_target.svg")`): CLI entry point that generates a 250mm x 120mm SVG PPI calibration ruler with `DICT_4X4_50` markers IDs 40 and 41.
- `[generate_player_qr.py:main]` (`main()`): CLI entry point that generates a US-Letter SVG QR code for `http://<host>:<port>/player`, with optional Inkscape PDF export. CLI flags: `--host`, `--port`, `--output`, `--pdf`.
- `[generate_ts_schema.py:OUTPUT_FILE]`: Target path constant (`"frontend/src/types/schema.generated.ts"`).
- `[generate_ts_schema.py:python_type_to_ts]` (`python_type_to_ts(py_type)`): Maps Python/Pydantic types to TypeScript type strings.
- `[generate_ts_schema.py:generate_ts_interface]` (`generate_ts_interface(model_name, model)`): Emits a TypeScript `export interface` for a Pydantic `BaseModel`.
- `[generate_ts_schema.py:generate_ts_enum]` (`generate_ts_enum(enum_class)`): Emits a TypeScript `export enum` for a Python `Enum`.
- `[generate_ts_schema.py:generate_metadata_registry]` (`generate_metadata_registry(model_name, model)`): Emits `<MODEL_NAME>_METADATA` containing field titles, descriptions, numeric bounds, JSON-serializable defaults, and enum options.
- `[generate_ts_schema.py:generate_ts_metadata_interface]` (`generate_ts_metadata_interface()`): Emits the `FieldMetadata` TypeScript interface.
- `[generate_ts_schema.py:main]` (`main()`): CLI entry point that regenerates `frontend/src/types/schema.generated.ts` from `light_map.core.config_schema`.
- `[install_app.py:build_executable]` (`build_executable()`): Builds a single-file `light-map` executable from `src/light_map_entry.py` via `pyinstaller`.
- `[install_app.py:install_binary]` (`install_binary()`): Installs `dist/light-map` to `~/.local/bin/light-map` (`0o755`).
- `[install_app.py:create_desktop_entry]` (`create_desktop_entry()`): Creates `~/.local/share/applications/light-map.desktop` (`0o644`).
- `[install_app.py:main]` (`main()`): CLI entry point that runs build, binary install, and desktop entry creation.
- `[projector_calibration.py:main]` (`main()`): Thin CLI wrapper delegating projector homography (`projector`), PPI (`ppi`), and camera-to-world extrinsics (`extrinsics`) calibration to `light_map.calibration.cli:run_projector_calibrate`. CLI flags: `--base-dir`, `--steps {projector,ppi,extrinsics}+`.
- `[run_real_frontend_e2e.py:find_free_port]` (`find_free_port()`): Finds an available ephemeral TCP port.
- `[run_real_frontend_e2e.py:cleanup_old_resources]` (`cleanup_old_resources()`): Cleans leftover `/tmp/light_map_e2e_*`, `/var/tmp/light_map_e2e_*`, and `/dev/shm/light_map_*` files.
- `[run_real_frontend_e2e.py:run_real_e2e]` (`run_real_e2e(initial_config_dir=None, keep_on_failure=True, skip_ui=False)`): Runs a hermetic backend-to-frontend E2E test (Playwright or API-only with `--skip-ui`). CLI flags: `--config-dir`, `--no-keep`, `--skip-ui`.
- `[run_tactical_tests.py:STATUS_MAP]`: Raycast status lookup `{0: "CLEAR", 1: "BLOCKED", 2: "OBSCURED_LOW"}`.
- `[run_tactical_tests.py:run_test_case]` (`run_test_case(case_path)`): Executes one `.yaml`/`.svg` tactical visibility case, writes result `.json` and `.png`, and compares JSON against golden output.
- `[run_tactical_tests.py:main]` (`main()`): CLI entry point that runs all `.yaml` cases in `tests/tactical_cases`.
- `[setup_env.sh]`: Bash script that verifies apt dependencies, provisions Python via `pyenv`, creates `.venv`, builds OpenCV `4.11.0` with GStreamer/GTK if needed, and installs project dependencies.
- `[verify_map_grid_layer.py:verify_map_grid_layer]` (`verify_map_grid_layer()`): CLI entry point that renders `MapGridLayer` at 1920x1080 and validates non-empty BGRA patch output.
- `[verify_performance.py:verify]` (`verify()`): CLI entry point that starts `light_map` on `maps/grass-cave.svg`, drives remote API state transitions, and prints filtered performance logs.
- `[verify_remote_api.py:verify_remote_api]` (`verify_remote_api()`): CLI entry point that starts `light_map` on `maps/test_blocker.svg` and exercises remote driver API endpoints.
- `[visualize_distortion.py:visualize_distortion]` (`visualize_distortion(calib_file="projector_calibration.npz", output_file="distortion_field.png")`): Loads `projector_calibration.npz`, computes homography residuals, prints mean/max/median statistics, and renders a 5x-scaled residual vector field image.

## Invariants

- `[bless_tactical_tests.py:bless]`: Only `.json` files in `tests/tactical_cases/results` are eligible to be copied into `tests/tactical_cases/golden`.
- `[calculate_poses.py:get_position]`: 3D world position is computed strictly as `(-R^T @ t).flatten()`.
- `[calculate_poses.py:main]`: Manual `projector_pos_{x,y,z}_override` values in `~/.config/light_map/map_state.json` supersede calibrated projector coordinates when non-`None`.
- `[calibrate.py:run_calibrate]`: Aborts without saving `camera_calibration.npz` if no calibration images are found or `calibrate_camera_from_images` raises `RuntimeError`.
- `[detect_aruco.py:detect_aruco]`: Uses `cv2.aruco.DICT_4X4_50` and reads 15 warmup frames from `Camera` before marker detection.
- `[generate_aruco.py:generate_aruco_svg]`: Uses `cv2.aruco.DICT_4X4_50` at 96 DPI (`inch_to_px = 96.0`); `--size-mm` takes precedence over `--size` and defaults to `1.0` inch.
- `[generate_calibration_target.py:generate_target]`: Generates `DICT_4X4_50` markers IDs 40 and 41 at 40mm square and 100mm center-to-center spacing using 96 DPI (`mm_to_px = 96 / 25.4`).
- `[generate_player_qr.py:main]`: Exits with status `1` if the SVG `<path d="...">` data cannot be extracted from the generated QR code.
- `[generate_ts_schema.py:generate_ts_interface]`: Marks a TypeScript field optional (`?`) only when its Python annotation is a `Union` containing `None`.
- `[generate_ts_schema.py:python_type_to_ts]`: Strips a trailing `Schema` suffix when referencing nested `BaseModel` subclasses in TypeScript.
- `[projector_calibration.py:run_projector_calibrate]`: The `ppi` step requires `projector_matrix`; the `extrinsics` step requires `projector_matrix`, `camera_calibration.npz`, and `ground_points_camera`/`ground_points_projector` from the `projector` step.
- `[run_real_frontend_e2e.py:run_real_e2e]`: Runs the backend with `MOCK_CAMERA=1` in isolated XDG directories, always terminates (or kills after 5s) the backend process in `finally`, and preserves the temp directory on failure unless `keep_on_failure=False`.
- `[run_tactical_tests.py:run_test_case]`: Requires a sibling `.svg` for every `.yaml` case, rasterizes blockers with fixed mask values (`WALL=255`, `DOOR=200`, `TALL_OBJECT=100`, `LOW_OBJECT=50`), and requires exact JSON equality against `tests/tactical_cases/golden/<case_name>.json`.
- `[setup_env.sh]`: Executes under `set -e`, aborts if required apt packages or `pyenv` are missing, and skips building OpenCV from source if `cv2.getBuildInformation()` already reports `GStreamer:.*YES`.
- `[verify_map_grid_layer.py:verify_map_grid_layer]`: Exits with status `1` if `MapGridLayer.render()` produces no patches, `None` data, a shape other than `(1080, 1920, 4)`, or an all-zero buffer.
- `[verify_performance.py:verify]` and `[verify_remote_api.py:verify_remote_api]`: Always send `SIGINT` (escalating to `kill()` after 5s) to the spawned `light_map` subprocess in `finally`.
- `[verify_remote_api.py:verify_remote_api]`: Asserts `time_monotonic` in `/state/clock`, HTTP 200 on `/config/viewport` and `/input/hands/world`, and `screen_x`/`screen_y` keys in `/state/tokens`.

## Side Effects

- `[bless_tactical_tests.py:bless]`: Creates `tests/tactical_cases/golden` if absent and overwrites golden `.json` files.
- `[calculate_poses.py:main]`: Reads `~/.config/light_map/map_state.json`, `~/.local/share/light_map/camera_extrinsics.npz`, and `~/.local/share/light_map/projector_3d_calibration.npz`.
- `[calibrate.py:run_calibrate]`: Creates storage directories and writes `camera_calibration.npz`.
- `[detect_aruco.py:detect_aruco]`: Opens the hardware camera via `Camera()` and writes `detected_markers.png`.
- `[generate_aruco.py:generate_aruco_svg]`: Writes the generated ArUco SVG file (default `aruco_markers.svg`).
- `[generate_calibration_target.py:generate_target]`: Writes the generated calibration ruler SVG file (default `calibration_target.svg`).
- `[generate_player_qr.py:main]`: Writes the QR SVG file and, when `--pdf` is passed, runs `inkscape` as a subprocess to write a `.pdf` file.
- `[generate_ts_schema.py:main]`: Overwrites `frontend/src/types/schema.generated.ts`.
- `[install_app.py:build_executable]`, `[install_app.py:install_binary]`, `[install_app.py:create_desktop_entry]`: Runs `pyinstaller` to build `dist/light-map`, copies it to `~/.local/bin/light-map`, and writes `~/.local/share/applications/light-map.desktop`.
- `[projector_calibration.py:run_projector_calibrate]`: Queries display resolution, opens the hardware camera via `Camera()`, projects calibration patterns, and writes `projector_calibration.npz`, `camera_extrinsics.npz`, and `MapConfigManager` state.
- `[run_real_frontend_e2e.py:cleanup_old_resources]`: Deletes matching temp and shared-memory paths in `/tmp/light_map_e2e_*`, `/var/tmp/light_map_e2e_*`, and `/dev/shm/light_map_*`.
- `[run_real_frontend_e2e.py:run_real_e2e]`: Creates isolated temp XDG directories, writes dummy `.npz` calibration files and `backend_e2e.log`, spawns `light_map` via `.venv/bin/python3`, issues HTTP requests to `127.0.0.1`, deletes `frontend/node_modules/.vite`, and runs `npx playwright test` in `frontend/`.
- `[run_tactical_tests.py:run_test_case]`: Writes `<case_name>.json` and `<case_name>.png` under `tests/tactical_cases/results`, and runs `inkscape` as a subprocess to render a temporary `<case_name>_base.png` (deleted in `finally`).
- `[setup_env.sh]`: Installs Python via `pyenv`, creates/mutates `.venv`, clones `opencv-python` into a temp directory, compiles/installs an OpenCV wheel, and runs `pip install` for `mediapipe`, `requirements.txt`, and `-e .`.
- `[verify_performance.py:verify]` and `[verify_remote_api.py:verify_remote_api]`: Change working directory to the project root, spawn `python3 -m light_map` as a subprocess, and send HTTP GET/POST requests to `http://127.0.0.1:8000`.

## Verification

```bash
pytest
```
