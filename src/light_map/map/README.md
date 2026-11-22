# `light_map.map`

Map configuration persistence, viewport/coordinate transformations, session serialization, and interactive/viewing map scenes.

## Interface

- `[map_config.py:SizeProfile]`, `[map_config.py:ArucoDefinition]`, `[map_config.py:ResolvedToken]`, `[map_config.py:MapEntry]`, `[map_config.py:GlobalMapConfig]`, `[map_config.py:MapConfigData]`: Dataclasses representing map entries, token profiles, ArUco definitions/overrides, and global settings.
- `[map_config.py:MapConfigManager]`: Manages `map_state.json`, `tokens.json`, and per-map Fog of War storage (`get_fow_dir`, `load_fow_masks`, `save_fow_masks`), map discovery (`scan_for_maps`, `forget_map`, `get_map_status`), viewport/grid persistence (`save_map_viewport`, `save_map_grid_config`, `get_map_viewport`, `get_map_grid_spacing`), validated global updates (`update_global_settings`), and token profile resolution (`resolve_token_profile`, `get_aruco_configs`, `set_token_profile`, `set_global_aruco_definition`, `set_map_aruco_override`).
- `[map_scene.py:ScreenCenteredMapAdapter]`: `Transformable` adapter that forces `zoom_pinned` to pivot around screen center.
- `[map_scene.py:BaseMapScene]`, `[map_scene.py:ViewingScene]`, `[map_scene.py:MapScene]`: Map scenes supporting token/door dwell selection (`DwellTracker`), inspection linger (`TimerKey.INSPECTION_LINGER`), menu summoning, and pan/zoom map manipulation with undo/redo snapshot capture.
- `[map_system.py:MapState]`, `[map_system.py:MapSystem]`: Holds active `SVGLoader`, `MapState` (`x`, `y`, `zoom`, `rotation`), undo/redo stacks (max 50), cached `svgelements.Matrix` transforms (`screen_to_world`, `world_to_screen`, `world_mm_to_svg`), and view operations (`pan`, `zoom`, `zoom_pinned`, `set_zoom_around_pivot`, `rotate`, `reset_view`, `reset_zoom_to_base`, `reset_view_to_base`).
- `[session_manager.py:SessionManager]`, `[session_manager.py:SESSION_DIR]`: Static utility for saving/loading Pydantic-validated `SessionData` JSON files keyed by `<stem>_<md5[:8]>.json` (`get_session_path`, `has_session`, `save_for_map`, `load_for_map`, `save_session`, `load_session`).

## Invariants

- `[map_config.py:MapConfigManager.set_global_aruco_definition]`, `[map_config.py:MapConfigManager.set_map_aruco_override]`: Profile assignment and custom `size`/`height_mm` dimensions are mutually exclusive; setting a profile clears custom dimensions and vice versa.
- `[map_config.py:MapConfigManager.resolve_token_profile]`: Resolution precedence is strictly map-specific `aruco_overrides` > `global_settings.aruco_defaults` > deterministic generated fallback (`is_known=False`).
- `[map_config.py:MapConfigManager.load_fow_masks]`: Only loads `fow.png` and `los.png` if their grayscale shape exactly matches `(fow_manager.height, fow_manager.width)`.
- `[map_config.py:MapConfigManager._get_next_version]`: Guarantees strictly increasing version timestamps based on `time.monotonic_ns()`.
- `[map_system.py:MapSystem.set_zoom_around_pivot]`: Clamps non-positive zoom to `0.001` and preserves the `Scale -> Rotate(around center) -> Translate` matrix order matching `SVGLoader`.
- `[map_system.py:MapSystem.push_state]`: Caps `undo_stack` at `max_stack_size` (50) and clears `redo_stack` on every push.
- `[session_manager.py:SessionManager.save_session]`, `[session_manager.py:SessionManager.load_session]`: Validates all serialized and deserialized session payloads through `SessionDataSchema`.

## Side Effects

- `[map_config.py:MapConfigManager]`: Reads and writes `map_state.json` and `tokens.json` via `ConfigStore` (with project-root `tokens.json` fallback on load), globs filesystem paths in `scan_for_maps`, and reads/writes `fow.png`, `los.png`, and `discovered_doors.json` under `<data_dir>/fow/`.
- `[map_scene.py:BaseMapScene]`, `[map_scene.py:ViewingScene]`, `[map_scene.py:MapScene]`: Mutates `AppContext` (`inspected_token_id`, `inspected_token_mask`, `selected_door`, `show_tokens`), `WorldState` (`selection`, `inspected_token_id`), `MapSystem` (`undo_stack`, `redo_stack`, pan/zoom), `TemporalEventManager` timers, `NotificationManager`, and invokes `context.save_session()`.
- `[session_manager.py:SessionManager]`: Creates session directories and reads/writes per-map JSON files via `ConfigStore`.

## Verification

```bash
pytest
```
