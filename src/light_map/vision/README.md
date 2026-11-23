# Vision (`light_map.vision`)

Top-level vision orchestration: environment visibility/fog-of-war state management (`EnvironmentManager`) and the interactive token-scanning scene state machine (`ScanningScene`), backed by detector, infrastructure, processing, and remote-driver subpackages.

## Interface

- `[environment_manager.py:EnvironmentManager]` — Manages `VisibilityEngine` and `FogOfWarManager` lifecycle and `WorldState` synchronization via `sync_vision`, `rebuild_visibility_stack`, `sync_blockers_to_state`, `toggle_door`, `reset_fow`, `toggle_fow`, `set_selection`, and `update_tactical_bonuses`.
- `[scanning_scene.py:ScanStage]` — Enum defining token-scanning state-machine stages (`START`, flash sequence, structured-light dark/pattern sequence, `PROCESS`, `SHOW_RESULT`, `DONE`).
- `[scanning_scene.py:ScanningScene]` — `Scene` subclass orchestrating flash, structured-light, and ArUco token scans (`on_enter`, `on_exit`, `update`, `render`, `get_active_layers`, `blocking`, `show_tokens`, `should_hide_overlays`).

### Subpackages

- [detectors](./detectors/README.md) — ArUco, white-flash, and structured-light token detectors.
- [infrastructure](./infrastructure/README.md) — Camera capture, shared-memory ring-buffer IPC, multiprocessing workers, and `TrackingCoordinator`.
- [processing](./processing/README.md) — Hand masking, MediaPipe-to-`HandInput` conversion, temporal token filtering/snapping, multi-source merging, and `TokenTracker`.
- [remote](./remote/README.md) — FastAPI/WebSocket remote driver worker for web dashboard state streaming and input injection.

## Invariants

- `[environment_manager.py:EnvironmentManager.sync_blockers_to_state]` assigns a new `list(...)` copy to `state.blockers` and copies `state.visibility_mask` so `VersionedAtom` detects updates.
- `[environment_manager.py:EnvironmentManager.rebuild_visibility_stack]` defaults `grid_spacing_svg` to `10.0` when `entry.grid_spacing_svg <= 0` and only recreates `FogOfWarManager` when missing or when mask dimensions change.
- `[scanning_scene.py:ScanningScene]` hides global overlays (`should_hide_overlays`) and sets `blocking=True` during capture stages, shows tokens only in `SHOW_RESULT`/`DONE`, and transitions back to `SceneId.MAP` upon reaching `ScanStage.DONE`.
- `[scanning_scene.py:ScanningScene.on_enter]` and `[scanning_scene.py:ScanningScene.on_exit]` cancel any pending `TimerKey.SCANNING_STAGE` event.

## Side Effects

- `[environment_manager.py:EnvironmentManager]` mutates `WorldState` fields (`visibility_mask`, `fow_mask`, `discovered_ids`, `grid_metadata`, `blockers`, `selection`, `fow_disabled`), updates `context.visibility_engine` and `context.layer_manager` layer references, pushes notifications, and persists FoW masks/config/sessions to disk via `map_config_manager` and `context.save_session`.
- `[scanning_scene.py:ScanningScene]` mutates `context.state.calibration` and `context.map_system.ghost_tokens`, schedules/cancels timers on `context.events`, emits notifications, logs via `logging`, and persists scan sessions to disk via `SessionManager.save_for_map`.

## Verification

```bash
pytest
```
