# hooks

React state hooks and context provider for synchronizing backend WebSocket state and on-demand tactical cover queries.

## Interface

- `SystemStateProvider` (`[useSystemState.tsx:SystemStateProvider]`): Context provider that maintains the live `SystemState` via `useReducer` and manages a reconnecting WebSocket connection to `WS_URL`.
- `useSystemState` (`[useSystemState.tsx:useSystemState]`): Consumer hook returning the current `SystemState` from `SystemStateContext`.
- `INITIAL_STATE` (`[useSystemState.tsx:INITIAL_STATE]`): Re-exported default `SystemState` from `../types/system`.
- `useTacticalCover` (`[useTacticalCover.ts:useTacticalCover]`): Hook returning `{ bonuses, isLoading, attackerId }` for the currently selected token, fetching tactical cover data when selection or `tactical_timestamp` changes.

## Invariants

- `systemReducer` shallow-merges `world` and `config` sub-objects on `UPDATE_STATE` rather than overwriting missing keys, and sets `isConnected: true` and `error: null` (`[useSystemState.tsx:systemReducer]`).
- `useTacticalCover` only triggers `getTacticalCover` when `attackerId` is non-null and either `attackerId` or `tactical_timestamp` differs from the last fetched values; clearing token selection resets `bonuses` to `{}` (`[useTacticalCover.ts:useTacticalCover]`).

## Side Effects

- Opens a `WebSocket` connection to `WS_URL`, logs connection/error events, and schedules a 3000 ms `window.setTimeout` reconnect loop on close; closes the socket and clears timers on unmount (`[useSystemState.tsx:SystemStateProvider]`).
- Issues HTTP `GET` requests via `getTacticalCover` when selected token or `tactical_timestamp` updates (`[useTacticalCover.ts:useTacticalCover]`).

## Verification

```bash
cd frontend && npm test && npm run build
```
