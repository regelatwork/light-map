# PlayerDashboard

Player-facing tactical dashboard application for claiming a PC token, toggling exclusive vision, and viewing or pinging visible targets.

## Interface

- `PlayerApp` (`[PlayerApp.tsx:PlayerApp]`): Root React component for the `/player` route; manages selected token persistence, live tactical WebSocket updates, exclusive vision toggling, and target pings.
- `CharacterSelector` (`[CharacterSelector.tsx:CharacterSelector]`): Fetches configured tokens and displays PC tokens for selection, with a manual token ID fallback input when no PC tokens are returned.
- `TacticalList` (`[TacticalList.tsx:TacticalList]`): Renders visible tactical targets with AC/Reflex cover bonuses, cover source explanations, and tabletop ping triggers.

## Invariants

- PC tokens in `CharacterSelector` are filtered strictly to entries with `type === 'PC'` and sorted numerically/locale-aware by display name (`[CharacterSelector.tsx:CharacterSelector]`).
- `TacticalList` sorts targets with `type === 'NPC'` before non-NPC targets, then alphabetically by `name` (`[TacticalList.tsx:TacticalList]`).
- Exclusive vision is considered active only when both `tacticalState.is_exclusive_active` is true and `tacticalState.attacker_id === selectedTokenId` (`[PlayerApp.tsx:PlayerApp]`).

## Side Effects

- Reads, writes, and removes `player_selected_token_id` in `window.localStorage` (`[PlayerApp.tsx:PlayerApp]`, `[PlayerApp.tsx:handleSelectCharacter]`).
- Opens and closes a `WebSocket` connection to `WS_URL` on mount/unmount to receive `world.tactical` updates (`[PlayerApp.tsx:PlayerApp]`).
- Sends `POST` requests to `${API_BASE_URL}/actions/exclusive-vision` and `${API_BASE_URL}/actions/ping` (`[PlayerApp.tsx:toggleVision]`, `[PlayerApp.tsx:triggerPing]`).
- Sends a `GET` request to `${API_BASE_URL}/config` on mount to load `aruco_defaults` (`[CharacterSelector.tsx:CharacterSelector]`).

## Verification

```bash
cd frontend && npm test && npm run build
```
