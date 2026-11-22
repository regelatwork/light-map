# `light_map.persistence`

File I/O and configuration persistence service synchronizing on-disk map, session, token, and stereo calibration state with `WorldState` and `AppConfig`.

## Interface

- `[persistence_service.py:PersistenceService]`: Coordinates map loading (`load_map`), session saving (`save_session`), token/override CRUD (`update_token`, `delete_token_override`, `delete_token`), token profile CRUD (`update_token_profile`, `delete_token_profile`), grid configuration (`update_grid`, `toggle_grid`, `set_grid_color`), projector pose synchronization (`sync_projector_pose`), validated global config updates (`update_system_config`), toggles (`toggle_hand_masking`, `toggle_stereo_vision`, `set_gm_position`), and stereo calibration export (`save_stereo_calibration`).

## Invariants

- `[persistence_service.py:PersistenceService.update_token]`: Enforces mutual exclusivity between named `profile` and custom `size`/`height_mm` overrides; preserves existing `is_map_override` scope unless explicitly overridden.
- `[persistence_service.py:PersistenceService.update_system_config]`: Validates all incoming global config payloads against `GlobalConfigSchema` before persisting to `MapConfigManager` and syncing to `AppConfig`, and invalidates `WorldState` config version via `state.invalidate_config()`.
- `[persistence_service.py:PersistenceService.sync_projector_pose]`: Manual `projector_pos_{x,y,z}_override` values in `GlobalMapConfig` take precedence over `projector_3d_model.calibrated_projector_center` (defaulting to `0.0`).
- `[persistence_service.py:PersistenceService.update_grid]`: Only updates `entry.grid_spacing_svg` when `spacing > 0`, and only pushes `GridMetadata` to `WorldState` when `map_path == app.current_map_path`.

## Side Effects

- `[persistence_service.py:PersistenceService.load_map]`: Reads SVG files via `SVGLoader`, reads session files via `SessionManager.load_for_map`, saves `MapConfigManager`, mutates `WorldState` (`map_render_state`, `fow_disabled`, `visibility_mask`, `fow_mask`, `discovered_ids`, `tokens`) and `InteractiveApp` (`current_map_path`, `map_system`, `visibility_engine`, `switch_to_viewing`).
- `[persistence_service.py:PersistenceService.save_session]`: Writes session JSON via `SessionManager.save_for_map`.
- `[persistence_service.py:PersistenceService.update_token]`, `[persistence_service.py:PersistenceService.update_grid]`, `[persistence_service.py:PersistenceService.toggle_grid]`, `[persistence_service.py:PersistenceService.set_grid_color]`, `[persistence_service.py:PersistenceService.delete_token_override]`, `[persistence_service.py:PersistenceService.delete_token]`, `[persistence_service.py:PersistenceService.update_token_profile]`, `[persistence_service.py:PersistenceService.delete_token_profile]`, `[persistence_service.py:PersistenceService.update_system_config]`, `[persistence_service.py:PersistenceService.toggle_hand_masking]`, `[persistence_service.py:PersistenceService.toggle_stereo_vision]`, `[persistence_service.py:PersistenceService.set_gm_position]`: Persists changes to disk via `MapConfigManager.save()` and mutates `WorldState` / `AppConfig`.
- `[persistence_service.py:PersistenceService.save_stereo_calibration]`: Creates parent directories and writes `stereo_calibration.json` to the storage data directory (and attempts a local `./stereo_calibration.json` copy).

## Verification

```bash
pytest
```
