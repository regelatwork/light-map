# `light_map.state`

Central versioned application state repository (`WorldState`), monotonic-timestamp state atoms (`VersionedAtom`), and main-loop temporal event scheduler (`TemporalEventManager`).

## Interface

- `[versioned_atom.py:VersionedAtom]`: Generic container (`value`, `timestamp`, `would_change`, `update`) storing a value alongside its `time.monotonic_ns()` update timestamp and custom equality comparator.
- `[temporal_event_manager.py:TemporalEventManager]`: Heap-based future event scheduler (`schedule`, `schedule_mutation`, `cancel`, `has_event`, `get_remaining_time`, `check`, `advance`, `clear`) supporting key-based replacement and cancellation.
- `[world_state.py:Transaction]`: Scoped atomic update helper (`update`) stamping multiple `VersionedAtom` updates with a shared `time.monotonic_ns()` timestamp.
- `[world_state.py:WorldState]`: Central state repository exposing versioned properties and `*_version` timestamps (`viewport`, `menu_state`, `tokens`, `raw_tokens`, `blockers`, `raw_aruco`, `inputs`, `hands`, `handedness`, `gesture`, `current_scene_name`, `scene_data`, `map_render_state`, `fow_mask`, `discovered_ids`, `fow_disabled`, `visibility_mask`, `inspected_token_mask`, `effective_show_tokens`, `dwell_state`, `summon_progress`, `selection`, `inspected_token_id`, `tactical_bonuses`, `grid_metadata`, `projector_pose`, `active_pings`, `fps`, `system_time`, `calibration`, `config_version`), plus `transaction`, `update_from_frame`, `apply`, `invalidate_config`, `to_dict`, and `clear_raw_aruco`.
- `[state_mirror.py:StateMirrorSynchronizer]`: Synchronizes `WorldState`, tokens, menu, tactical bonuses, config, and map lists to the multiprocessing `state_mirror` (`initialize`, `sync`) using monotonic timestamp diffing.

## Invariants

- `[versioned_atom.py:VersionedAtom.update]`: Updates `_timestamp` using `time.monotonic_ns()` (or `force_timestamp`) only when `force_timestamp is not None` or `not _equality_fn(_value, new_value)`.
- `[temporal_event_manager.py:TemporalEventManager.schedule]`, `[temporal_event_manager.py:TemporalEventManager.check]`: Re-scheduling with an existing `key` supersedes prior heap entries via `_keys[key] != target_time` staleness checks; callback exceptions are logged without aborting `check()`.
- `[world_state.py:WorldState.update_from_frame]`: Drops out-of-order frames with `timestamp <= last_frame_timestamp` and copies the processed/raw frame immediately so shared-memory leases can be released.
- `[world_state.py:WorldState.invalidate_config]`: Records a fresh `time.monotonic_ns()` timestamp on `_config_version_atom` (never integer counter increments).
- `[world_state.py:WorldState._tokens_equal]`, `[world_state.py:WorldState._blockers_equal]`, `[world_state.py:WorldState._inputs_equal]`, `[world_state.py:WorldState._calibration_equal]`, `[world_state.py:WorldState._raw_aruco_equal]`: Custom semantic equality prevents spurious atom timestamp updates from sub-pixel noise or unchanged NumPy arrays; `_blockers_equal` returns `False` when `b1 is b2` to ensure in-place list mutations propagate.

## Side Effects

- `[temporal_event_manager.py:TemporalEventManager.advance]`: Mutates `state._system_time_atom`.
- `[temporal_event_manager.py:TemporalEventManager.check]`: Executes due callbacks and scheduled `VersionedAtom.update()` mutations.
- `[world_state.py:WorldState.apply]`: Mutates internal `VersionedAtom` instances, delegates token merging to `TokenMergeManager.update_source`, updates `last_hand_timestamp`, and appends `ResultType.ACTION` payloads to `pending_actions`.

## Verification

```bash
pytest
```
