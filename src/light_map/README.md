# Light Map (`src/light_map`)

Core Python application package for the Light Map AR tabletop platform. Bootstraps hardware devices, shared-memory vision workers, the main loop, `WorldState`, specialized managers, scene transitions, and action dispatch across ten domain subpackages.

## Interface

### Package Exports & Entry Points

- `[__init__.py:calibrate_camera_from_images]`, `[__init__.py:load_calibration_images]`: Re-exported camera intrinsics calibration functions from `light_map.calibration.calibration`.
- `[__init__.py:compute_projector_homography]`, `[__init__.py:generate_calibration_pattern]`: Re-exported projector homography calibration functions from `light_map.rendering.projector`.
- `[__init__.py:Camera]`: Re-exported camera wrapper from `light_map.vision.infrastructure.camera`.
- `[__main__.py:main]`: CLI entry point (`light-map`) supporting subcommands `run` (default when omitted or flag-prefixed), `calibrate`, `projector-calibrate`, and `version`.
- `[__main__.py:run_app]`: Bootstraps `StorageManager`, logging, signal/exception hooks, calibration loading, `InteractiveApp`, `Camera` (and optional stereo right camera), `ProjectorWindow`, `VisionProcessManager`, `FrameProducer`, `InputManager`, `MainLoopController`, and the `mp.Manager` `state_mirror`.
- `[__main__.py:camera_capture_loop]`: Background thread loop reading frames from `Camera` and publishing them to `CameraOperator._publish_frame`.
- `[interactive_app.py:InteractiveApp]`: Central application orchestrator owning `WorldState`, `MapConfigManager`, `NotificationManager`, `Renderer`, `MapSystem`, `TrackingCoordinator`, `InputProcessor`, `PersistenceService`, `EnvironmentManager`, `SceneManager`, `LayerStackManager`, `ActionDispatcher`, and `InputCoordinator`. Exposes `process_state`, `load_map`, `save_session`, `reload_config`, `refresh_base_scale`, `switch_to_viewing`, `set_debug_mode`, `get_layer_stack`, and `aruco_mapper`.
- `[action_dispatcher.py:ActionDispatcher]`: Maps action payloads (`action` string and legacy `map_file` key) to registered `ActionHandler` callables or `MenuActions` scene transitions (`register`, `dispatch`).
- `[action_dispatcher.py:handle_*]`: Default action handlers (`handle_sync_vision`, `handle_trigger_menu`, `handle_reset_zoom`, `handle_update_grid`, `handle_toggle_grid`, `handle_set_grid_color`, `handle_inject_hands_world`, `handle_set_viewport`, `handle_reset_fow`, `handle_toggle_fow`, `handle_update_system_config`, `handle_toggle_hand_masking`, `handle_toggle_stereo_vision`, `handle_set_gm_position`, `handle_set_selection`, `handle_toggle_debug_mode`, `handle_inspect_token`, `handle_clear_inspection`, `handle_toggle_door`, `handle_zoom`, `handle_update_token`, `handle_delete_token_override`, `handle_delete_token`, `handle_update_token_profile`, `handle_delete_token_profile`, `handle_menu_interact`, `handle_quit`, `handle_trigger_ping`, `handle_toggle_exclusive_vision`).

### Subpackages

| Subpackage | Contract | Summary |
| --- | --- | --- |
| `calibration` | [./calibration/README.md](./calibration/README.md) | Camera intrinsics/extrinsics, projector homography/PPI, ArUco detection, ROI envelopes, stereo solvers, and calibration scenes. |
| `core` | [./core/README.md](./core/README.md) | Shared types, Pydantic config schemas, storage, display utilities, scene/layer managers, stereo triangulator, and main loop. |
| `input` | [./input/README.md](./input/README.md) | Hand gesture detection, dwell selection tracking, unified input management, and map pan/zoom interaction math. |
| `map` | [./map/README.md](./map/README.md) | Map configuration persistence, viewport transforms, session serialization, and interactive/viewing map scenes. |
| `menu` | [./menu/README.md](./menu/README.md) | Dynamic menu tree construction, timing/color configuration, hierarchical menu state machine, and menu scene. |
| `persistence` | [./persistence/README.md](./persistence/README.md) | File I/O and configuration persistence service syncing maps, sessions, tokens, and stereo calibration to `WorldState`. |
| `rendering` | [./rendering/README.md](./rendering/README.md) | Layered frame composition, 2D/3D projection models, projector distortion correction, layers, and SVG rasterization. |
| `state` | [./state/README.md](./state/README.md) | Central `WorldState`, monotonic-timestamp `VersionedAtom`, and `TemporalEventManager` scheduler. |
| `visibility` | [./visibility/README.md](./visibility/README.md) | Grid-resolution line-of-sight engine, Starfinder 1e tactical cover, Fog of War manager, and exclusive vision scene. |
| `vision` | [./vision/README.md](./vision/README.md) | `EnvironmentManager`, `ScanningScene`, token detectors, shared-memory multiprocessing workers, post-processing, and FastAPI remote driver. |

## Invariants

- `[interactive_app.py:InteractiveApp._load_camera_calibration]`: Exits with `sys.exit(1)` when `camera_calibration.npz` or `camera_extrinsics.npz` is missing or unreadable outside test environments (`pytest`/`unittest` in `sys.modules`).
- `[interactive_app.py:InteractiveApp._normalize_calibration]`: Rescales `camera_matrix` and multiplies `config.projector_matrix` when runtime camera resolution differs from `projector_matrix_resolution`.
- `[interactive_app.py:InteractiveApp._update_tactical_bonuses]`: Recomputes tactical cover only when `max(tokens_version, visibility_version, fow_version, selection_version)` or selected attacker ID changes, and only for targets within `20.0 * grid_spacing_svg`.
- `[action_dispatcher.py:ActionDispatcher._handle_menu_transition]`: Blocks `SCAN_SESSION` when no map is loaded and blocks `CALIBRATE_STEREO` unless `stereo_vision.enable_stereo` is enabled.
- `[action_dispatcher.py:handle_trigger_ping]`: Automatically schedules ping removal after `2.0` seconds via `app.events.schedule`.
- `[__main__.py:run_app]`: Exits with `sys.exit(1)` if `projector_calibration.npz` is missing; mirrors `WorldState` and config to `state_mirror` only when monotonic timestamps or tracked config values change; falls back to single-camera mono mode if stereo right camera or `StereoTriangulator` is unavailable.

## Side Effects

- `[__main__.py:run_app]`: Installs `SIGINT`/`SIGTERM` handlers and `sys.excepthook`/`threading.excepthook`; creates storage directories and rotating log file; opens hardware camera(s) and `ProjectorWindow`; spawns `mp.Manager`, `VisionProcessManager` worker processes, and `CamCaptureLeft`/`CamCaptureRight` daemon threads; saves session on shutdown and calls `cv2.destroyAllWindows()`.
- `[interactive_app.py:InteractiveApp]`: Reads calibration `.npz` and `stereo_calibration.json` files; mutates `WorldState`, `AppConfig`, `MapSystem`, and `LayerStackManager`; schedules timers on `TemporalEventManager`; posts notifications.
- `[action_dispatcher.py:ActionDispatcher.dispatch]`: Delegates state mutations and persistence to `PersistenceService`, `EnvironmentManager`, `SceneManager`, and `MapSystem`, and updates `WorldState` (`inputs`, `viewport`, `selection`, `active_pings`, `is_running`).

## Verification

```bash
pytest
```
