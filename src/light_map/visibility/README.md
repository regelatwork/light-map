# `light_map.visibility`

Grid-resolution line-of-sight (LOS) engine, tactical Starfinder 1e cover calculation, in-memory Fog of War mask manager, visibility blocker types, and single-token exclusive vision scene.

## Interface

- `[visibility_types.py:VisibilityType]`, `[visibility_types.py:VisibilityBlocker]`: `StrEnum` (`WALL`, `DOOR`, `WINDOW`, `TALL_OBJECT`, `LOW_OBJECT`) and obstacle geometry dataclass (`points`, `type`, `layer_name`, `id`, `is_open`, `is_unbreakable`).
- `[fow_manager.py:FogOfWarManager]`: In-memory manager for `explored_mask`, `visible_mask`, `discovered_ids`, and `is_disabled` (`sync_resolution`, `reveal_area`, `set_visible_mask`, `reset`).
- `[cover_kernels.py:HAS_NUMBA]`, `[cover_kernels.py:MASK_VALUE_WALL]`, `[cover_kernels.py:_numba_trace_path]`, `[cover_kernels.py:_numba_calculate_cover_grade]`, `[cover_kernels.py:_numba_is_line_obstructed]`, `[cover_kernels.py:_numba_bfs_flood_fill]`: Blocker mask constants and optional Numba `@njit` raycast, BFS flood-fill, and cover-grading kernels (re-exported by `visibility_engine.py`).
- `[visibility_engine.py:VisibilityEngine]`: High-resolution (16 px per grid unit) blocker rasterizer (`update_blockers`, `calculate_mask_dimensions`), token footprint generator/stamper (`get_token_footprint`, `stamp_token_footprint`), BFS LOS solver (`get_token_vision_mask`, `get_aggregate_vision_mask`), and Starfinder 1e tactical cover calculator (`calculate_token_cover_bonuses`, `calculate_tactical_bonuses`).
- `[exclusive_vision_scene.py:ExclusiveVisionScene]`: `BaseMapScene` subclass displaying a single inspected token's exclusive LOS mask and calculating tactical cover bonuses against opposing tokens (`PC` vs non-`PC`) within 20 grid squares.

## Invariants

- `[visibility_types.py:VisibilityType]`: Enum values must remain synchronized with `frontend/src/types/system.ts` (enforced by `tests/test_enum_sync.py`).
- `[visibility_engine.py:VisibilityEngine.update_blockers]`: Rasterizes blockers in strict priority order (`LOW_OBJECT` -> `TALL_OBJECT` -> `DOOR` -> `WALL`) so opaque walls are never overwritten by tall/low objects, skips `WINDOW` blockers as transparent, and clears `mask_cache` on every update.
- `[visibility_engine.py:VisibilityEngine]`: Mask resolution is fixed at `16.0 / grid_spacing_svg` pixels per SVG unit; `get_token_vision_mask` caches results by `(token_id, gx, gy, size, grid_type)`.
- `[visibility_engine.py:_numba_is_line_obstructed]`: Tall objects permit the viewer's initial `TALL -> OPEN` exit ("First Exit" rule) and block any subsequent `TALL -> OPEN` transition; walls (`255`) and closed doors (`200`) always block.
- `[visibility_engine.py:VisibilityEngine.calculate_token_cover_bonuses]`: Requires `HAS_NUMBA` for cover grading (returns zero bonuses when Numba is unavailable); grades near-side target boundary pixels (`(P - C) · (P - A) <= 1`) into Total (`-1/-1`), Improved (`+8/+4`), Standard (`+4/+2`), Partial (`+2/+1`), or Soft (`+4/+0`) cover.
- `[exclusive_vision_scene.py:ExclusiveVisionScene._update_inspection_mask]`: Computes tactical cover only between opposing factions (`PC` vs non-`PC`) within 20 grid squares, stamping other tokens onto a temporary copy of `blocker_mask` as soft cover while excluding attacker and target.

## Side Effects

- `[exclusive_vision_scene.py:ExclusiveVisionScene]`: Mutates `AppContext` (`inspected_token_id`, `inspected_token_mask`, `layer_manager.map_layer.opacity`), `WorldState` (`inspected_token_id`, `inspected_token_mask`, `tactical_bonuses`, `map_render_state`), and schedules/cancels `TimerKey.INSPECTION_LINGER` on `TemporalEventManager`.
- `[fow_manager.py:FogOfWarManager]`: Mutates `explored_mask`, `visible_mask`, and `discovered_ids` in place via OpenCV (`cv2.resize`, `cv2.bitwise_or`).

## Verification

```bash
pytest
```
