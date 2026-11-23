# contexts

React state contexts shared across GM dashboard panels and interactive SVG schematic canvas layers.

## Interface

- `CalibrationMode`, `CalibrationProvider`, `useCalibration` (`[CalibrationContext.tsx:CalibrationMode]`, `[CalibrationContext.tsx:CalibrationProvider]`, `[CalibrationContext.tsx:useCalibration]`): Tracks active on-canvas calibration mode (`NONE`, `GRID`, `VIEWPORT`).
- `CanvasProvider`, `CanvasProviderProps`, `useCanvas` (`[CanvasContext.tsx:CanvasProvider]`, `[CanvasContext.tsx:CanvasProviderProps]`, `[CanvasContext.tsx:useCanvas]`): Provides `screenToWorld`, `worldToSVG`, and `svgToWorld` coordinate transforms for the SVG canvas.
- `SelectionProvider`, `useSelection` (`[SelectionContext.tsx:SelectionProvider]`, `[SelectionContext.tsx:useSelection]`): Tracks selected entity (`NONE`, `DOOR`, `TOKEN`) and syncs selection changes to the backend.

## Invariants

- `useCalibration`, `useCanvas`, and `useSelection` throw an `Error` if called outside their respective providers (`[CalibrationContext.tsx:useCalibration]`, `[CanvasContext.tsx:useCanvas]`, `[SelectionContext.tsx:useSelection]`).

## Side Effects

- `SelectionProvider.setSelection` dispatches `injectAction('SET_SELECTION', ...)` to sync selection to the backend (`[SelectionContext.tsx:SelectionProvider]`).

## Verification

```bash
cd frontend && npm test && npm run build
```
