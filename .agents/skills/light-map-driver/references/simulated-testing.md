# Simulated & Headless Testing

Use this guide for verifying logic without a physical table or for regression testing.

## Mock Token Injection

Use `POST /input/tokens` to place tokens at specific world coordinates.
**Rule:** Use coordinates that cross known map geometry (walls/low objects) to test tactical logic.

## Dwell Simulation

The `DwellTracker` requires a gesture (e.g., `Pointing`) to stay on a target for at least 2 seconds.
**Script Pattern:**

```python
for _ in range(10):  # 5 seconds at 0.5s intervals
    httpx.post(
        f"{base_url}/input/hands/world",
        json=[
            {
                "world_x": wx,
                "world_y": wy,
                "gesture": "Pointing",
            }
        ],
    )
    time.sleep(0.5)
```

Alternatively, to toggle exclusive vision directly without simulating dwell, use `POST /actions/exclusive-vision` with `{"token_id": "<id>"}` (or `{"token_id": null}` to exit).

## Logic Verification

1. **Log Level:** Start the app with `--log-level DEBUG`.
1. **API Logs:** Fetch `GET /state/logs` and check for `ExclusiveVisionScene` entries.
1. **State Check:** Query `GET /tactical/cover` to verify the calculated `ac_bonus` and `reflex_bonus` values.
1. **Shutdown:** Gracefully stop the app with `POST /input/action?action=QUIT`.
