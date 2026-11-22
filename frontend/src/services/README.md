# services

HTTP API client functions and runtime endpoint configuration for communicating with the Light Map backend.

## Interface

- `API_HOST`, `API_BASE_URL`, `WS_PROTOCOL`, `WS_URL` (`[config.ts:API_HOST]`, `[config.ts:API_BASE_URL]`, `[config.ts:WS_PROTOCOL]`, `[config.ts:WS_URL]`): Resolved backend host, HTTP base URL, WebSocket protocol, and state WebSocket URL (`/ws/state`).
- `injectAction` (`[api.ts:injectAction]`): Sends `POST /input/action` with `action` and optional `payload` query parameters.
- `getMaps` (`[api.ts:getMaps]`): Sends `GET /maps` to list registered maps.
- `loadMap` (`[api.ts:loadMap]`): Sends `POST /map/load` with `path` and `load_session` query parameters.
- `saveGridConfig` (`[api.ts:saveGridConfig]`): Sends `POST /config/grid` with grid offset, spacing, type, visibility, and color.
- `setViewportConfig` (`[api.ts:setViewportConfig]`): Sends `POST /config/viewport` with `x`, `y`, `zoom`, and `rotation`.
- `interactMenu` (`[api.ts:interactMenu]`): Sends `POST /menu/interact` with `index`.
- `updateToken`, `deleteToken`, `deleteTokenOverride` (`[api.ts:updateToken]`, `[api.ts:deleteToken]`, `[api.ts:deleteTokenOverride]`): `PUT /state/tokens/{id}`, `DELETE /state/tokens/{id}`, and `DELETE /state/tokens/{id}/override`.
- `updateProfile`, `deleteProfile` (`[api.ts:updateProfile]`, `[api.ts:deleteProfile]`): `PUT /state/profiles` and `DELETE /state/profiles/{name}`.
- `updateSystemConfig` (`[api.ts:updateSystemConfig]`): Sends `POST /config/system` with a partial `GlobalConfig`.
- `getTacticalCover` (`[api.ts:getTacticalCover]`): Sends `GET /tactical/cover` with optional `attacker_id` query parameter, returning `Promise<Record<number, CoverResult>>`.

## Invariants

- Endpoint host resolution follows strict precedence: `window.VITE_API_HOST` -> `import.meta.env.VITE_API_HOST` -> `'localhost:8000'` (when `import.meta.env.DEV`) -> `window.location.host` (`[config.ts:getApiHost]`).
- `WS_PROTOCOL` is `'wss:'` when `window.location.protocol === 'https:'`, otherwise `'ws:'` (`[config.ts:WS_PROTOCOL]`).
- Every API helper throws an `Error` if `response.ok` is false (`[api.ts:injectAction]`, `[api.ts:getMaps]`, `[api.ts:loadMap]`, `[api.ts:saveGridConfig]`, `[api.ts:setViewportConfig]`, `[api.ts:interactMenu]`, `[api.ts:updateToken]`, `[api.ts:deleteToken]`, `[api.ts:deleteTokenOverride]`, `[api.ts:updateProfile]`, `[api.ts:deleteProfile]`, `[api.ts:updateSystemConfig]`, `[api.ts:getTacticalCover]`).

## Side Effects

- Reads `window.VITE_API_HOST`, `window.location.protocol`, and `window.location.host` at module evaluation time (`[config.ts:getApiHost]`, `[config.ts:API_BASE_URL]`, `[config.ts:WS_PROTOCOL]`).
- Performs `fetch` HTTP network requests against `API_BASE_URL` and logs errors to `console.error` on `getTacticalCover` failure (`[api.ts:getTacticalCover]`).

## Verification

```bash
cd frontend && npm test && npm run build
```
