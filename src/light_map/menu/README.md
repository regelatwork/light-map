# `light_map.menu`

Dynamic menu tree builder, menu timing/gesture/color configuration, hierarchical menu state machine, and interactive menu scene.

## Interface

- `[menu_builder.py:build_map_actions_submenu]`, `[menu_builder.py:build_root_menu]`: Constructs the `MenuItem` hierarchy from `MapConfigManager`, including sorted map entries with `(!)` / `(*)` status prefixes, conditional door toggle, map settings, calibration, session, and options submenus.
- `[menu_config.py:MenuColors]`: BGR color palette dataclass (`NORMAL`, `HOVER`, `SELECTED`, `CONFIRM`, `BACKGROUND`, `TEXT`, `BORDER`) plus timing (`LOCK_DELAY`, `GRACE_PERIOD`, `PRIMING_TIME`, `SUMMON_TIME`, `SUMMON_STEP_1_TIME`, `SUMMON_STEP_2_TIME`, `ZOOM_DELAY`, `MODE_TRANSITION_DELAY`), layout (`ITEM_WIDTH_PCT`, `MAX_VISIBLE_ITEMS`, `FONT_SCALE_BASE`, `PADDING`), and gesture constants.
- `[menu_system.py:MenuSystemState]`, `[menu_system.py:MenuState]`, `[menu_system.py:MenuSystem]`: State machine (`HIDDEN`, `SUMMONING`, `WAITING_FOR_NEUTRAL`, `ACTIVE`) with gesture summoning, lookback cursor pinning (`LOCK_DELAY`), priming (`PRIMING_TIME`), sticky hover selection, pagination (`MAX_VISIBLE_ITEMS`), external index triggering (`trigger_index`), and path-preserving root replacement (`set_root_menu`).
- `[menu_scene.py:MenuScene]`: Blocking `Scene` (`blocking=True`, `show_tokens=False`) wrapping `MenuSystem` and `InputManager`, translating triggered `MenuActions` and pipe-delimited payloads into `SceneTransition`s or config/map mutations.

## Invariants

- `[menu_system.py:MenuSystem.set_root_menu]`: When active, attempts to preserve the current navigation path by matching node titles from root to leaf; falls back to root if any title along the path no longer exists.
- `[menu_system.py:MenuSystem.update]`: Cursor coordinates are clamped to `[0, width] x [0, height]`; once a selection triggers, `awaiting_release` blocks re-triggering until `gesture != SELECT_GESTURE`.
- `[menu_system.py:MenuSystem._calculate_layout]`: Lists exceeding `MAX_VISIBLE_ITEMS` (8) paginate in chunks of `MAX_VISIBLE_ITEMS - 2` with `< Prev Page` and `Next Page >` navigation items; non-root menus prepend `< Back`.
- `[menu_scene.py:MenuScene.get_active_layers]`: Renders only `[menu_layer, notification_layer, debug_layer, cursor_layer]` (no map, masks, or tokens).

## Side Effects

- `[menu_scene.py:MenuScene.update]`: Calls `sys.exit(0)` on `Action.QUIT` or `MenuActions.EXIT`, logs selections via `AnalyticsManager.log_menu_selection`, mutates and saves `MapConfigManager` (`forget_map`, `scan_for_maps`, `set_detection_algorithm`, hand/ArUco/stereo masking, GM position, grid overlay), mutates `MapSystem` (rotate/reset/undo/redo) and invokes `context.save_session()`, mutates `WorldState.grid_overlay_visible` and `AppContext` (`debug_mode`, `show_tokens`, `app_config`), and pushes notifications.

## Verification

```bash
pytest
```
