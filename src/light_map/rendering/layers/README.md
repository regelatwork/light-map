# Rendering Layers (`light_map.rendering.layers`)

Composable `Layer` implementations that read `WorldState` and emit BGRA `ImagePatch` lists for the layered projector renderer. Each layer tracks freshness via monotonic version timestamps and declares its compositing mode (`BLOCKING`, `NORMAL`, or `MASKED`).

## Interface

- `[aruco_mask_layer.py:ArucoMaskLayer]` — `Layer` (`LayerMode.MASKED`) that renders solid grey patches over detected ArUco markers with 3D parallax correction (`stereo_triangulator` or `ProjectionService`) and configurable persistence.
- `[calibration_layer.py:CalibrationLayer]` — `Layer` (`LayerMode.BLOCKING`) that renders full-screen calibration patterns, extrinsic target markers (ring, square, or rect), lock animations, reprojection error readouts, and stage/instruction overlays.
- `[cursor_layer.py:CursorLayer]` — `Layer` that draws crosshair reticles at each `HandInput.cursor_pos`.
- `[door_layer.py:DoorLayer]` — Static `Layer` (`LayerMode.NORMAL`) that renders discovered `VisibilityType.DOOR` blockers as open-endpoint circles or closed yellow/black polylines.
- `[flash_layer.py:FlashLayer]` — Static `Layer` (`LayerMode.BLOCKING`) that fills the screen with uniform grayscale intensity from `state.calibration.flash_intensity`.
- `[fow_layer.py:FogOfWarLayer]` — Static `Layer` (`LayerMode.MASKED`) that transforms `state.fow_mask` from mask space to screen space, rendering unexplored regions as opaque black and explored regions as transparent.
- `[hand_mask_layer.py:HandMaskLayer]` — `Layer` (`LayerMode.MASKED`) that projects padded black convex hulls over detected hands using `HandMasker` and 3D/homography transforms.
- `[instruction_layer.py:InstructionLayer]` — `Layer` (`LayerMode.NORMAL`) that renders stage banners and HUD instruction text onto a transparent canvas.
- `[map_grid_layer.py:MapGridLayer]` — `Layer` (`LayerMode.NORMAL`) that renders rotated/zoomed square cross grids or pointy/flat-top hex grids and highlights the grid origin.
- `[map_layer.py:MapLayer]` — Static `Layer` (`LayerMode.BLOCKING`) that renders the background SVG map via `MapSystem`, exposing `opacity` and `quality` properties backed by `VersionedAtom`.
- `[menu_layer.py:MenuLayer]` — `Layer` (`LayerMode.MASKED`) that renders per-item patches for visible `MenuState` items with default, hover, and confirmation feedback styles.
- `[overlay_layer.py:TokenLayer]` — `Layer` (`LayerMode.NORMAL`) that delegates ghost-token rendering to `OverlayRenderer.draw_ghost_tokens` with pulsing version updates.
- `[overlay_layer.py:NotificationLayer]` — `Layer` (`LayerMode.NORMAL`) that delegates system notification rendering to `OverlayRenderer.draw_notifications`.
- `[overlay_layer.py:DebugLayer]` — `Layer` (`LayerMode.NORMAL`) that renders diagnostic overlays (FPS, scene name, hand inputs, tokens) when `context.debug_mode` is enabled.
- `[ping_layer.py:PingLayer]` — `Layer` that projects active token pings into screen space and draws expanding, fading concentric rings.
- `[projector_3d_layer.py:Projector3DPatternLayer]` — Static `Layer` (`LayerMode.BLOCKING`) that renders warped `DICT_4X4_50` ArUco calibration markers and an optional box outline on a white background.
- `[projector_3d_layer.py:Projector3DFeedbackLayer]` — `Layer` (`LayerMode.NORMAL`) that renders real-time green detection indicators and instruction text for 3D projector calibration.
- `[selection_progress_layer.py:SelectionProgressLayer]` — `Layer` that renders dwell-selection and menu-summon progress arcs around active hand cursors.
- `[tactical_overlay_layer.py:TacticalOverlayLayer]` — `Layer` (`LayerMode.NORMAL`) that renders cover/LOS circular-sector wedges (clear and stippled obscured) and floating AC/Reflex bonus labels during exclusive vision inspection.
- `[visibility_base_layer.py:VisibilityBaseLayer]` — Abstract base `Layer` providing `_render_mask_to_patches` to warp 1-channel visibility masks from mask space to screen space using an alpha LUT.
- `[visibility_layer.py:VisibilityLayer]` — `VisibilityBaseLayer` subclass that renders aggregated PC line-of-sight from `state.visibility_mask`.
- `[visibility_layer.py:ExclusiveVisionLayer]` — `VisibilityBaseLayer` subclass (`LayerMode.MASKED`) that renders a single inspected token's line-of-sight (`state.inspected_token_mask`) with opaque darkness outside the mask.

## Invariants

- Every layer reads `WorldState` without mutating it; freshness is computed from monotonic `WorldState` timestamps (or internal `VersionedAtom` timestamps in `[map_layer.py:MapLayer.get_current_version]`).
- Boolean feature toggles are packed into the least-significant bit of the version integer (`(v << 1) | bit`) so toggling visibility immediately invalidates caches (`[aruco_mask_layer.py:ArucoMaskLayer.get_current_version]`, `[hand_mask_layer.py:HandMaskLayer.get_current_version]`, `[overlay_layer.py:TokenLayer.get_current_version]`, `[overlay_layer.py:DebugLayer.get_current_version]`).
- `[fow_layer.py:FogOfWarLayer._generate_patches]` and `[visibility_base_layer.py:VisibilityBaseLayer._render_mask_to_patches]` warp masks using `cv2.INTER_NEAREST` to avoid interpolation artifacts across discrete alpha states.
- `[map_grid_layer.py:MapGridLayer._generate_patches]` returns an empty patch list if `spacing_svg <= 0`, `overlay_visible` is false, screen `spacing <= 1.0`, or the visible grid cell count exceeds `10000`.
- `[door_layer.py:DoorLayer._generate_patches]` only renders blockers with `type == VisibilityType.DOOR` whose `id` is present in `state.discovered_ids`.
- `[map_layer.py:MapLayer._generate_patches]` re-renders the SVG only when `map_system.get_render_params()` or `quality` changes, and copies `_cached_map_bgra` before applying `opacity < 1.0` dimming.
- `[projector_3d_layer.py:Projector3DPatternLayer._draw_marker]` skips markers with computed pixel edge length `< 10`.
- `[visibility_layer.py:ExclusiveVisionLayer._generate_patches]` uses `ALPHA_OPAQUE` for both `shroud_alpha` and `background_alpha` under `LayerMode.MASKED`.

## Side Effects

- `[aruco_mask_layer.py:ArucoMaskLayer._generate_patches]` mutates internal marker persistence caches (`last_corners`, `last_seen`) and prunes expired entries beyond `aruco_mask_persistence_s`.
- `[hand_mask_layer.py:HandMaskLayer._generate_patches]` mutates `self.hand_masker` persistence state via `get_mask_hulls`.
- `[map_layer.py:MapLayer.opacity]` and `[map_layer.py:MapLayer.quality]` setters update internal `VersionedAtom` values and timestamps; `[map_layer.py:MapLayer._generate_patches]` updates `_cached_map_bgra` and `_last_render_params`.
- `[cursor_layer.py:CursorLayer._generate_patches]`, `[menu_layer.py:MenuLayer._generate_patches]`, `[overlay_layer.py:TokenLayer._generate_patches]`, and `[overlay_layer.py:DebugLayer._generate_patches]` update internal last-seen tracking attributes (`_last_cursor_positions`, `_last_visible`, `_last_show_tokens`, `_last_debug_mode`).

## Verification

```bash
pytest
```
