# Vision Remote Driver (`light_map.vision.remote`)

FastAPI and WebSocket server process that exposes live `WorldState` snapshots, MJPEG camera video streams, map/FoW assets, and remote input/action injection endpoints for the web dashboard and player view.

## Interface

- `[remote_driver.py:remote_driver_worker]` — Multiprocessing worker entry point that builds the FastAPI application via `create_app` and runs `uvicorn.Server`.
- `[remote_driver.py:create_app]` — Constructs the `FastAPI` app with CORS middleware, background SHM JPEG capture thread, ~30 Hz WebSocket broadcast loop, static frontend mount (`/`), and HTTP/WebSocket endpoints:
  - `GET /health`, `GET /video_feed`, `WS /ws/state`
  - `POST /input/hands`, `POST /input/hands/world`, `POST /input/tokens`, `POST /input/aruco_corners`, `POST /input/action`
  - `PUT /state/tokens/{token_id}`, `DELETE /state/tokens/{token_id}`, `DELETE /state/tokens/{token_id}/override`
  - `PUT /state/profiles`, `DELETE /state/profiles/{name}`
  - `POST /actions/exclusive-vision`, `POST /actions/ping`, `POST /map/zoom`, `POST /map/load`, `POST /menu/interact`
  - `POST /config/viewport`, `POST /config/grid`, `POST /config/system`
  - `GET /config`, `GET /state/menu`, `GET /state/world`, `GET /state/tokens`, `GET /state/blockers`, `GET /state/dwell`, `GET /tactical/cover`, `GET /state/logs`, `GET /state/clock`, `GET /maps`, `GET /map/svg`, `GET /map/fow`, `GET /player`
- `[remote_driver.py:ConnectionManager]` — Tracks active WebSocket clients (`connect`, `disconnect`, `broadcast`).
- `[remote_driver.py:custom_jsonable_encoder]`, `[remote_driver.py:numpy_to_python]` — Convert NumPy arrays and scalars to native Python types for JSON responses.
- `[remote_driver.py:RemoteHandInput]`, `[remote_driver.py:RemoteWorldHandInput]`, `[remote_driver.py:RemoteToken]`, `[remote_driver.py:TokenUpdate]`, `[remote_driver.py:ProfileUpdate]`, `[remote_driver.py:ViewportConfig]`, `[remote_driver.py:GridConfig]`, `[remote_driver.py:PingRequest]`, `[remote_driver.py:VisionRequest]`, `[remote_driver.py:SystemConfigUpdate]` — Pydantic request schemas.

## Invariants

- `[remote_driver.py:create_app]` never mutates `WorldState` directly; all state-changing HTTP endpoints enqueue `DetectionResult` messages onto `results_queue`, while read endpoints read exclusively from `state_mirror` or persisted files.
- `[remote_driver.py:create_app]` mounts `StaticFiles` at `/` last so static asset serving does not shadow API routes, and returns HTTP `304` on matching `If-None-Match` ETags for `GET /map/svg` and `GET /map/fow`.
- `[remote_driver.py:create_app]` releases the `FrameProducer` shared-memory lease in a `finally` block after resizing each frame to fit within `1280x720` before JPEG encoding at quality `60`.
- `[remote_driver.py:ConnectionManager.broadcast]` iterates over a shallow copy of `active_connections` and disconnects clients that raise send errors.

## Side Effects

- `[remote_driver.py:custom_jsonable_encoder]` monkeypatches `fastapi.encoders.jsonable_encoder` and `fastapi.routing.jsonable_encoder` at module import time.
- `[remote_driver.py:create_app]` configures `logging.basicConfig`, starts a daemon thread (`frame_capture_loop`) attaching to POSIX shared memory via `FrameProducer`, starts an asyncio WebSocket broadcast task, and sets `stop_event` on FastAPI shutdown.
- `[remote_driver.py:remote_driver_worker]` binds and serves HTTP/WebSocket traffic via `uvicorn.Server` on `(host, port)`.
- `[remote_driver.py:create_app]` endpoints enqueue `DetectionResult` objects onto `results_queue` and read log/SVG/FoW/HTML files from disk (`StorageManager`, `frontend/dist`).

## Verification

```bash
pytest
```
