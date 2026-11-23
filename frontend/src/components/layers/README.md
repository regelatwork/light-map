# layers

Interactive SVG schematic canvas and world/screen-space map layers for the GM dashboard.

## Interface

- `SchematicCanvas` (`[SchematicCanvas.tsx:SchematicCanvas]`): Pan/zoom SVG viewport wrapping `CanvasProvider` and composing all map layers in Z-order.
- `MapLayer` (`[MapLayer.tsx:MapLayer]`): Renders the active map SVG asset from `/map/svg` with error placeholder fallback.
- `FowLayer` (`[FowLayer.tsx:FowLayer]`): Renders the Fog of War mask from `/map/fow` using an SVG `feColorMatrix` grayscale-to-alpha inversion filter.
- `TacticalCoverLayer` (`[TacticalCoverLayer.tsx:TacticalCoverLayer]`): Renders GM-only tactical cover radar wedges, AC bonus badges, and hover tooltips for the selected attacker token.
- `DoorLayer` (`[DoorLayer.tsx:DoorLayer]`): Renders door blockers as endpoint circles (open) or polylines (closed) with click-to-select highlighting.
- `TokenLayer` (`[TokenLayer.tsx:TokenLayer]`): Renders tokens (squares for `NPC`, circles for others) with occlusion coloring, labels, and click-to-select highlighting.
- `GridLayer` (`[GridLayer.tsx:GridLayer]`): Renders square or hex (`HEX_POINTY`, `HEX_FLAT`) grids and interactive drag handles for origin/spacing in `CalibrationMode.GRID`.
- `ViewportEditLayer` (`[ViewportEditLayer.tsx:ViewportEditLayer]`): Renders the projector viewport boundary polygon and pan/zoom drag handles in `CalibrationMode.VIEWPORT`.
- `HandMaskLayer` (`[HandMaskLayer.tsx:HandMaskLayer]`): Placeholder layer component returning `null`.
- `CursorLayer` (`[CursorLayer.tsx:CursorLayer]`): Placeholder layer component returning `null`.

## Invariants

- `SchematicCanvas` renders world-space layers inside a rotated `<g transform="rotate(rotation centerX centerY)">` in fixed Z-order: `MapLayer`, `FowLayer`, `TacticalCoverLayer`, `DoorLayer`, `TokenLayer`, `GridLayer`, `ViewportEditLayer` (`[SchematicCanvas.tsx:SchematicCanvas]`).
- `TacticalCoverLayer` converts mask coordinates to SVG coordinates using `maskToSvgScale = (grid_spacing_svg || 10.0) / 16.0` (`[TacticalCoverLayer.tsx:TacticalCoverLayer]`).
- `ViewportEditLayer` clamps `safeZoom` to `Math.max(0.001, displayedVp.zoom || 1.0)` and snaps center-handle panning to multiples of `grid_spacing_svg || 1` (`[ViewportEditLayer.tsx:ViewportEditLayer]`).
- `FowLayer` renders nothing when disconnected, missing map path/dimensions, or `config.fow_disabled` is true; `TokenLayer` renders nothing when disconnected or `world.effective_show_tokens === false` (`[FowLayer.tsx:FowLayer]`, `[TokenLayer.tsx:TokenLayer]`).

## Side Effects

- `MapLayer` and `FowLayer` load image assets from `${host}/map/svg` and `${host}/map/fow` (`[MapLayer.tsx:MapLayer]`, `[FowLayer.tsx:FowLayer]`).
- `GridLayer` and `ViewportEditLayer` attach/remove global `window` `mousemove` and `mouseup` listeners during drag interactions and persist changes via `saveGridConfig` / `setViewportConfig` on mouseup (`[GridLayer.tsx:GridLayer]`, `[ViewportEditLayer.tsx:ViewportEditLayer]`).

## Verification

```bash
cd frontend && npm test && npm run build
```
