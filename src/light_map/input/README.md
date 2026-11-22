# `light_map.input`

Hand gesture classification, dwell selection tracking, unified keyboard/vision input management, vision-input lifecycle coordination, and map pan/zoom gesture math.

## Interface

- `[dwell_tracker.py:DwellTracker]`: Tracks pointer dwell duration within `radius_pixels` using `TemporalEventManager`, triggering `on_trigger` and returning `Action.DWELL_TRIGGER` once `dwell_time_threshold` elapses.
- `[gestures.py:is_finger_extended]`, `[gestures.py:detect_gesture]`: Classifies 2D MediaPipe hand landmarks into `GestureType` (`OPEN_PALM`, `CLOSED_FIST`, `GUN`, `POINTING`, `VICTORY`, `ROCK`, `SHAKA`, or `UNKNOWN`) using wrist/joint distance heuristics.
- `[input_coordinator.py:InputCoordinator]`: Converts fresh physical MediaPipe landmarks into standardized `HandInput` via `InputProcessor`, expires stale hand/gesture state after `flicker_timeout`, and syncs vision fields to `AppContext` and `InteractiveApp`.
- `[input_manager.py:InputManager]`: Unifies vision gesture updates (`update`) and OpenCV key codes (`update_keyboard`) into a deduplicated set of semantic `Action` items (`get_actions`), with flicker-recovery grace via `TimerKey.GESTURE_TIMEOUT`.
- `[map_interaction.py:Transformable]`, `[map_interaction.py:MapInteractionController]`: Protocol (`pan`, `zoom_pinned`) and gesture controller (`process_gestures`) mapping two-handed `POINTING` to pinned zoom and single-handed `CLOSED_FIST` to continuous or grid-snapped panning.

## Invariants

- `[dwell_tracker.py:DwellTracker.update]`: Moving outside `radius_pixels` or changing `target_id` resets dwell state and reschedules `TimerKey.DWELL`.
- `[input_coordinator.py:InputCoordinator.update]`: Hand landmarks older than `flicker_timeout` (0.5 s) are expired and cleared from `WorldState` (`inputs`, `hands`, `handedness`, `gesture`).
- `[input_manager.py:InputManager.update]`: Maps gestures to semantic actions only on new hand presence or gesture transition (`VICTORY`/`OPEN_PALM` -> `SELECT`, `CLOSED_FIST` -> `BACK`, `POINTING` -> `MOVE`); `get_actions()` drains `_pending_actions`.
- `[map_interaction.py:MapInteractionController.process_gestures]`: When `grid_size > 0`, panning accumulates deltas in `pan_accumulator` and only emits integer multiples of `grid_size`.

## Side Effects

- `[dwell_tracker.py:DwellTracker]`: Schedules and cancels `TimerKey.DWELL` timers on `TemporalEventManager` and invokes the optional `on_trigger` callback.
- `[input_coordinator.py:InputCoordinator.update]`: Mutates `WorldState` (`update_inputs`, `hands`, `handedness`, `gesture`), `app.app_context` (`last_camera_frame`, `raw_aruco`, `raw_tokens`), and `app.inspected_token_id`.
- `[input_manager.py:InputManager]`: Schedules and cancels `TimerKey.GESTURE_TIMEOUT` timers on `TemporalEventManager`.
- `[map_interaction.py:MapInteractionController.process_gestures]`: Calls `target.pan()` and `target.zoom_pinned()` on the `Transformable` target.

## Verification

```bash
pytest
```
