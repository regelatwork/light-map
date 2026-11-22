# components

GM dashboard UI, interactive SVG schematic canvas layers, calibration controls, configuration editors, and React state contexts.

## Interface

- Contexts & Providers:
  - `CalibrationMode`, `CalibrationProvider`, `useCalibration` (`[CalibrationContext.tsx:CalibrationMode]`, `[CalibrationContext.tsx:CalibrationProvider]`, `[CalibrationContext.tsx:useCalibration]`): Tracks active on-canvas calibration mode (`NONE`, `GRID`, `VIEWPORT`).
  - `CanvasProvider`, `CanvasProviderProps`, `useCanvas` (`[CanvasContext.tsx:CanvasProvider]`, `[CanvasContext.tsx:CanvasProviderProps]`, `[CanvasContext.tsx:useCanvas]`): Provides `screenToWorld`, `worldToSVG`, and `svgToWorld` coordinate transforms for the SVG canvas.
  - `SelectionProvider`, `useSelection` (`[SelectionContext.tsx:SelectionProvider]`, `[SelectionContext.tsx:useSelection]`): Tracks selected entity (`NONE`, `DOOR`, `TOKEN`) and syncs selection changes to the backend.
- Dashboard & Control Views:
  - `Dashboard` (`[Dashboard.tsx:Dashboard]`): Main GM control layout switching between `SchematicCanvas`, `CalibrationWizard`, and `TokenLibrary`, alongside system status, `MapLibrary`, menu controls, `SettingsModal`, and `ConfigurationSidebar`.
  - `ConfigurationSidebar` (`[ConfigurationSidebar.tsx:ConfigurationSidebar]`): Right-hand sidebar for toggling grid/viewport edit modes, grid overlay visibility/color, manual ArUco ID selection, door toggles, and `TokenPropertiesEditor`.
  - `CalibrationWizard` (`[CalibrationWizard.tsx:CalibrationWizard]`): Displays mono or stereo `/video_feed` streams and triggers backend calibration routines with per-scene instructions.
  - `SettingsModal` (`[SettingsModal.tsx:SettingsModal]`): Tabbed modal (`grid`, `vision`, `hardware`, `system`) hosting grid/view controls, `VisionControl`, `HardwareAlignment`, debug toggle, and GM position buttons.
  - `MapLibrary` (`[MapLibrary.tsx:MapLibrary]`): Collapsible list of registered maps with refresh and load actions.
  - `TokenLibrary` (`[TokenLibrary.tsx:TokenLibrary]`): CRUD UI for `token_profiles` and `aruco_defaults` registry table.
  - `TokenPropertiesEditor` (`[TokenPropertiesEditor.tsx:TokenPropertiesEditor]`): Editor for token global defaults or map-specific overrides (type, name, color, profile, size, height, vision inspection, reset/delete).
  - `HardwareAlignment` (`[HardwareAlignment.tsx:HardwareAlignment]`): Controls for projector 3D position overrides (`x`, `y`, `z`), 3D projective model toggle, and stereo vision parameters.
  - `VisionControl` (`[VisionControl.tsx:VisionControl]`): Hand/ArUco masking, pointer offset, Fog of War, view rotation/zoom, debug overlay, and GM position controls.
- Schematic Canvas & SVG Layers:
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

### Subpackages

| Subpackage | Interface Summary |
| --- | --- |
| [common](./common/README.md) | `ConfigNumberInput`, `ConfigCheckbox`, `ConfigSelect`, and `GlobalConfig*` metadata-driven inputs. |

## Invariants

- `useCalibration`, `useCanvas`, and `useSelection` throw an `Error` if called outside their respective providers (`[CalibrationContext.tsx:useCalibration]`, `[CanvasContext.tsx:useCanvas]`, `[SelectionContext.tsx:useSelection]`).
- `SchematicCanvas` renders world-space layers inside a rotated `<g transform="rotate(rotation centerX centerY)">` in fixed Z-order: `MapLayer`, `FowLayer`, `TacticalCoverLayer`, `DoorLayer`, `TokenLayer`, `GridLayer`, `ViewportEditLayer` (`[SchematicCanvas.tsx:SchematicCanvas]`).
- `TacticalCoverLayer` converts mask coordinates to SVG coordinates using `maskToSvgScale = (grid_spacing_svg || 10.0) / 16.0` (`[TacticalCoverLayer.tsx:TacticalCoverLayer]`).
- `ViewportEditLayer` clamps `safeZoom` to `Math.max(0.001, displayedVp.zoom || 1.0)` and snaps center-handle panning to multiples of `grid_spacing_svg || 1` (`[ViewportEditLayer.tsx:ViewportEditLayer]`).
- `FowLayer` renders nothing when disconnected, missing map path/dimensions, or `config.fow_disabled` is true; `TokenLayer` renders nothing when disconnected or `world.effective_show_tokens === false` (`[FowLayer.tsx:FowLayer]`, `[TokenLayer.tsx:TokenLayer]`).

## Side Effects

- `SelectionProvider.setSelection` dispatches `injectAction('SET_SELECTION', ...)` to sync selection to the backend (`[SelectionContext.tsx:SelectionProvider]`).
- `CalibrationWizard` sends `POST /input/action?action=...` and loads live MJPEG streams from `/video_feed` (`[CalibrationWizard.tsx:CalibrationWizard]`).
- `MapLayer` and `FowLayer` load image assets from `${host}/map/svg` and `${host}/map/fow` (where `host` is `http://localhost:8000` in dev or `window.location.origin` in production) (`[MapLayer.tsx:MapLayer]`, `[FowLayer.tsx:FowLayer]`).
- `GridLayer` and `ViewportEditLayer` attach/remove global `window` `mousemove` and `mouseup` listeners during drag interactions and persist changes via `saveGridConfig` / `setViewportConfig` on mouseup (`[GridLayer.tsx:GridLayer]`, `[ViewportEditLayer.tsx:ViewportEditLayer]`).
- `MapLibrary` fetches maps on mount via `getMaps`, calls `loadMap` on click, and invokes `window.alert` on load error (`[MapLibrary.tsx:MapLibrary]`).
- `TokenLibrary` and `TokenPropertiesEditor` invoke `window.confirm` before deleting profiles or global token definitions, and call `updateProfile`, `deleteProfile`, `updateToken`, `deleteToken`, `deleteTokenOverride`, and `injectAction` (`[TokenLibrary.tsx:TokenLibrary]`, `[TokenPropertiesEditor.tsx:TokenPropertiesEditor]`).
- `Dashboard`, `ConfigurationSidebar`, `SettingsModal`, `HardwareAlignment`, and `VisionControl` mutate backend state via `injectAction`, `interactMenu`, `saveGridConfig`, `setViewportConfig`, and `updateSystemConfig` (`[Dashboard.tsx:Dashboard]`, `[ConfigurationSidebar.tsx:ConfigurationSidebar]`, `[SettingsModal.tsx:SettingsModal]`, `[HardwareAlignment.tsx:HardwareAlignment]`, `[VisionControl.tsx:VisionControl]`).

## Verification

```bash
cd frontend && npm test && npm run build
```
