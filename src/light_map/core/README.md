# `light_map.core`

Core application primitives, shared data types, Pydantic configuration schemas, storage, display utilities, scene/layer orchestration, stereo triangulation, and the main polling loop.

## Interface

### Subpackages

- [calibration](./calibration/README.md): Stereo calibration solver, wizard, lens/ROI utilities, and model re-exports.

### Modules

- `[analytics.py:AnalyticsManager]`, `[analytics.py:LatencyInstrument]`, `[analytics.py:track_wait]`: Menu usage telemetry persistence (`menu_stats.json`) and nanosecond pipeline latency instrumentation with percentile reporting (`avg_ms`, `p50_ms`, `p90_ms`, `p95_ms`).
- `[app_context.py:AppContext]`, `[app_context.py:VisionContext]`, `[app_context.py:RemoteContext]`, `[app_context.py:MainContext]`: Dataclass containers for shared services and runtime state across main, vision worker, and remote API processes.
- `[common_types.py:Layer]`, `[common_types.py:CompositeLayer]`, `[common_types.py:ImagePatch]`, `[common_types.py:LayerMode]`: Abstract visual layer base class with versioned patch caching and composite layer flattening.
- `[common_types.py:AppConfig]`, `[common_types.py:StereoVisionConfig]`, `[common_types.py:ViewportState]`, `[common_types.py:MapRenderState]`, `[common_types.py:ProjectorPose]`, `[common_types.py:GridMetadata]`, `[common_types.py:Token]`, `[common_types.py:SessionData]`, `[common_types.py:MenuItem]`, `[common_types.py:CalibrationState]`, `[common_types.py:SelectionState]`, `[common_types.py:CoverResult]`, `[common_types.py:WedgeSegment]`, `[common_types.py:DetectionResult]`: Core domain dataclasses and state snapshots.
- `[common_types.py:GestureType]`, `[common_types.py:TokenMergePolicy]`, `[common_types.py:TokenDetectionAlgorithm]`, `[common_types.py:NamingStyle]`, `[common_types.py:MenuActions]`, `[common_types.py:SceneId]`, `[common_types.py:SelectionType]`, `[common_types.py:GridType]`, `[common_types.py:TimerKey]`, `[common_types.py:ResultType]`, `[common_types.py:Action]`, `[common_types.py:GmPosition]`: Canonical `StrEnum` definitions.
- `[config_schema.py:GlobalConfigSchema]`, `[config_schema.py:MapEntrySchema]`, `[config_schema.py:TokenConfigSchema]`, `[config_schema.py:SizeProfileSchema]`, `[config_schema.py:ArucoDefinitionSchema]`, `[config_schema.py:CameraDeviceSchema]`, `[config_schema.py:StereoVisionConfigSchema]`, `[config_schema.py:TokenSchema]`, `[config_schema.py:ViewportStateSchema]`, `[config_schema.py:SessionDataSchema]`, `[config_schema.py:CoverResultSchema]`, `[config_schema.py:WedgeSegmentSchema]`: Single-source-of-truth Pydantic schemas with validation constraints and UI metadata (`GmPosition`, `TokenDetectionAlgorithm`, `NamingStyle`, `GridType`).
- `[config_store.py:ConfigStore]`: JSON configuration loader/saver with NumPy scalar/array serialization.
- `[config_utils.py:sync_pydantic_to_dataclass]`, `[config_utils.py:sync_pydantic_to_dict]`: Recursive synchronization of explicitly set Pydantic fields (`exclude_unset=True`) into dataclasses or dicts.
- `[constants.py]`: Shared visual, cursor, grid (`GRID_MASK_PPI`), MediaPipe landmark indices, calibration, `AppConfig`, logging, and display constants.
- `[display_utils.py:ProjectorWindow]`, `[display_utils.py:draw_text_with_background]`, `[display_utils.py:setup_logging]`, `[display_utils.py:get_screen_resolution]`, `[display_utils.py:draw_dashed_circle]`, `[display_utils.py:parse_color]`: Fullscreen OpenCV projector window wrapper, OpenCV drawing helpers, rotating-file logging setup, tkinter screen resolution detection, and CSS/hex-to-BGR color parser.
- `[geometry.py:HexGeometry]`, `[geometry.py:PointyTopHex]`, `[geometry.py:FlatTopHex]`: Axial hex coordinate rounding and pixel-to-hex/hex-to-pixel conversions.
- `[layer_stack_manager.py:LayerStackManager]`: Instantiates, orders, and updates `WorldState` references across all rendering layers and `background_composite`.
- `[main_loop.py:MainLoopController]`: Main-process loop (`tick`, `run`, `stop`) pulling shared-memory frames, draining vision result queues, mapping raw ArUco detections, firing temporal events, polling OpenCV keyboard input, and invoking render callbacks.
- `[notification.py:Notification]`, `[notification.py:NotificationManager]`: Deduplicated notification queue backed by a `VersionedAtom` and `TemporalEventManager` expiry mutations.
- `[scene.py:Scene]`, `[scene.py:HandInput]`, `[scene.py:SceneTransition]`: Abstract base class for scenes and standardized hand-input/transition containers.
- `[scene_manager.py:SceneManager]`: Instantiates all scenes, executes `on_exit`/`on_enter` transitions (`transition_to`, `handle_transition`), and delegates active layer stacks to `LayerStackManager`.
- `[stereo_triangulator.py:StereoTriangulationResult]`, `[stereo_triangulator.py:StereoTriangulator]`: Dual-camera 3D triangulation (`triangulate_corners`, `process_left_result`) with sliding nearest-neighbor timestamp matching, reprojection error filtering, and single-camera ray-plane fallback (`intersect_corners_ray_plane`).
- `[storage.py:StorageManager]`: XDG-compliant (`XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_STATE_HOME`) or `base_dir`-rooted path resolver for config, data, and state directories.
- `[token_naming.py:generate_token_name]`, `[token_naming.py:NAMES_AMERICAN]`, `[token_naming.py:NAMES_SCI_FI]`, `[token_naming.py:NAMES_FANTASY]`: Deterministic token name generation seeded by MD5 of `"{map_name}:{aruco_id}"`.

## Invariants

- `[common_types.py:Layer.render]`, `[common_types.py:CompositeLayer.get_current_version]`: Layers re-generate patches only when `get_current_version() != _last_rendered_version` or `_cached_patches is None`; composite layer version is `max()` of child versions (`0` if empty).
- `[common_types.py:MenuItem]`: Menu item configuration is immutable with respect to toggle state (no `toggled` state stored on `MenuItem`).
- `[common_types.py:Token]`, `[config_schema.py:GlobalConfigSchema]`: Enums in `common_types.py` and Pydantic models in `config_schema.py` must remain synchronized with frontend TypeScript definitions (enforced by `tests/test_enum_sync.py` and `tests/test_config_sync.py`).
- `[config_utils.py:sync_pydantic_to_dataclass]`: Only fields explicitly set in the Pydantic model (`exclude_unset=True`) and existing on the target dataclass are updated.
- `[main_loop.py:MainLoopController.tick]`: Raw ArUco detections are only re-mapped when `state.raw_aruco_version != _last_raw_aruco_ts`, and mapped physical results are applied even when empty so removed tokens are cleared.
- `[stereo_triangulator.py:StereoTriangulator]`: Matching window is bounded by `delta_t_match = min(0.4 * frame_time, max_allowed_skew)`; stereo triangulation is accepted only when both left and right reprojection errors are `<= 3.0` pixels, otherwise falls back to single-camera ray-plane intersection (`is_occluded=True`). Buffers are capped at 3 entries per camera.
- `[token_naming.py:generate_token_name]`: Name selection is deterministic for a given `(aruco_id, map_name, style)` tuple.

## Side Effects

- `[analytics.py:AnalyticsManager._load]`, `[analytics.py:AnalyticsManager._save]`: Reads and writes `menu_stats.json` in `storage_manager.get_data_dir()`.
- `[config_store.py:ConfigStore.load]`, `[config_store.py:ConfigStore.save]`: Reads and writes JSON files on disk, creating parent directories on save.
- `[display_utils.py:ProjectorWindow]`: Creates, updates, queries, and destroys an OpenCV fullscreen GUI window (`cv2.namedWindow`, `cv2.setWindowProperty`, `cv2.imshow`, `cv2.waitKey`, `cv2.destroyWindow`).
- `[display_utils.py:setup_logging]`: Replaces root logger handlers, creates log parent directories, and opens a `RotatingFileHandler` on disk.
- `[display_utils.py:get_screen_resolution]`: Creates and destroys a temporary `tkinter.Tk` root window to query display dimensions.
- `[main_loop.py:MainLoopController]`: Polls OpenCV keyboard events (`cv2.waitKey(1)`), reads/releases shared-memory frames via `FrameProducer`, drains multiprocessing `results_queue`, mutates `WorldState`, sleeps to pace FPS, and stops `VisionProcessManager` on `stop()`.
- `[notification.py:NotificationManager.add_notification]`: Mutates `self.atom` and schedules a delayed mutation on `TemporalEventManager`.
- `[scene_manager.py:SceneManager.transition_to]`: Invokes scene `on_exit()`/`on_enter()` hooks and mutates `state._scene_atom`.
- `[stereo_triangulator.py:StereoTriangulator.from_calibration_file]`: Opens and reads a JSON calibration file from disk.
- `[storage.py:StorageManager.ensure_dirs]`: Creates `config`, `data`, `state`, and `data/sessions` directories on disk.

## Verification

```bash
pytest
```
