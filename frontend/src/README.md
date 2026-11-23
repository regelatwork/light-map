# src

Root React application entrypoint and client-side route dispatcher for the Light Map web interface.

## Interface

- `App` (`[App.tsx:App]`): Default-exported root component that renders `PlayerApp` when `window.location.pathname === '/player'`, or wraps `Dashboard` in `CalibrationProvider` and `SelectionProvider` for all other paths.
- Entrypoint (`[main.tsx:createRoot]`): Mounts `App` inside `React.StrictMode` and `SystemStateProvider` onto DOM element `#root`.

### Subpackages

| Subpackage | Interface Summary |
| --- | --- |
| [apps](./apps/README.md) | Standalone sub-applications (`PlayerDashboard`). |
| [components](./components/README.md) | Reusable UI inputs (`common`), SVG schematic canvas layers (`layers`), and GM dashboard panels/modals (`panels`). |
| [contexts](./contexts/README.md) | React contexts (`CalibrationContext`, `CanvasContext`, `SelectionContext`). |
| [hooks](./hooks/README.md) | `SystemStateProvider`, `useSystemState`, and `useTacticalCover` state hooks. |
| [services](./services/README.md) | Backend REST API client (`api.ts`) and endpoint URL resolution (`config.ts`). |
| [types](./types/README.md) | Generated Pydantic schema types/metadata and backend-mirrored system enums/state interfaces. |
| [utils](./utils/README.md) | Pure 2D geometry helpers (`rotatePoint`). |

## Invariants

- Route dispatch is determined strictly by `window.location.pathname === '/player'` (`[App.tsx:App]`).
- The root mount assumes an element with `id="root"` exists in `index.html` (`[main.tsx:createRoot]`).

## Side Effects

- Queries `document.getElementById('root')` and mounts the React root tree on module execution (`[main.tsx:createRoot]`).
- Reads `window.location.pathname` during `App` render (`[App.tsx:App]`).

## Verification

```bash
cd frontend && npm test && npm run build
```
