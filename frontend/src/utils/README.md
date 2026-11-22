# utils

Pure geometric utility functions for frontend coordinate transformations.

## Interface

- `rotatePoint(x, y, cx, cy, angleDeg)` (`[geometry.ts:rotatePoint]`): Rotates a 2D point `(x, y)` around center `(cx, cy)` by `angleDeg` degrees, returning `{ x, y }`.

## Invariants

- Returns `{ x, y }` directly without trigonometric computation when `angleDeg === 0` (`[geometry.ts:rotatePoint]`).

## Side Effects

- None

## Verification

```bash
cd frontend && npm test && npm run build
```
