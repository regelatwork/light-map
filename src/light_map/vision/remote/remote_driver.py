"""FastAPI and WebSocket Remote Driver application factory and worker entry point."""

from __future__ import annotations

import asyncio
import logging
import os
import threading
import time
from contextlib import asynccontextmanager
from multiprocessing import Event, Queue
from typing import Any

import fastapi.encoders
import fastapi.routing
import numpy as np
import uvicorn
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from light_map.vision.remote.routers import build_input_router, build_read_router
from light_map.vision.remote.schemas import (
    GridConfig as GridConfig,
    PingRequest as PingRequest,
    ProfileUpdate as ProfileUpdate,
    RemoteHandInput as RemoteHandInput,
    RemoteToken as RemoteToken,
    RemoteWorldHandInput as RemoteWorldHandInput,
    SystemConfigUpdate as SystemConfigUpdate,
    TokenUpdate as TokenUpdate,
    ViewportConfig as ViewportConfig,
    VisionRequest as VisionRequest,
)
from light_map.vision.remote.video_stream import run_frame_capture_loop


# --- Global monkeypatch for FastAPI to handle NumPy types ---
_original_jsonable_encoder = fastapi.encoders.jsonable_encoder


def custom_jsonable_encoder(obj: Any, **kwargs: Any) -> Any:
    """Extension of jsonable_encoder that handles NumPy arrays and scalars."""
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, np.generic):
        return obj.item()
    return _original_jsonable_encoder(obj, **kwargs)


fastapi.encoders.jsonable_encoder = custom_jsonable_encoder
fastapi.routing.jsonable_encoder = custom_jsonable_encoder
# -----------------------------------------------------------


def numpy_to_python(obj: Any) -> Any:
    """Recursively convert NumPy types to native Python types for JSON serialization."""
    return fastapi.encoders.jsonable_encoder(obj)


class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logging.info("WebSocket client connected. Total: %d", len(self.active_connections))

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            logging.info("WebSocket client disconnected. Total: %d", len(self.active_connections))

    async def broadcast(self, message: dict):
        for connection in list(self.active_connections):
            try:
                await connection.send_json(message)
            except Exception:
                self.disconnect(connection)


def create_app(
    results_queue: Queue,
    stop_event: Event,
    state_mirror: dict[str, Any],
    shm_name: str | None = None,
    lock: Any = None,
    width: int = 1920,
    height: int = 1080,
    num_consumers: int = 2,
    allowed_origins: list[str] | None = None,
    host: str = "127.0.0.1",
    port: int = 8000,
):
    log_level_name = os.environ.get("LIGHT_MAP_LOG_LEVEL", "INFO")
    log_level = getattr(logging, log_level_name.upper(), logging.INFO)
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s",
    )

    logging.info("Remote Driver process started (PID: %d)", os.getpid())

    manager = ConnectionManager()

    def get_formatted_state(mirror):
        """Fetch and format state from mirror for WebSocket broadcast."""
        try:
            world = mirror.get("world", {})
            state = {
                "world": world,
                "tokens": mirror.get("tokens", []),
                "menu": mirror.get("menu", None),
                "config": mirror.get("config", {}),
                "maps": mirror.get("maps", {}),
                "timestamp": time.monotonic(),
            }
            state_mapping = {
                "grid_spacing_svg": "grid_spacing_svg",
                "grid_origin_svg_x": "grid_origin_svg_x",
                "grid_origin_svg_y": "grid_origin_svg_y",
                "grid_type": "grid_type",
                "map_version": "map_timestamp",
                "menu_version": "menu_timestamp",
                "tokens_version": "tokens_timestamp",
                "raw_aruco_version": "raw_aruco_timestamp",
                "hands_version": "hands_timestamp",
                "scene_version": "scene_timestamp",
                "notifications_version": "notifications_timestamp",
                "viewport_version": "viewport_timestamp",
                "visibility_version": "visibility_timestamp",
                "fow_version": "fow_timestamp",
                "tactical_bonuses_version": "tactical_timestamp",
            }
            for src_key, dest_key in state_mapping.items():
                if src_key in world:
                    state[dest_key] = world[src_key]
            return numpy_to_python(state)
        except Exception as e:
            if not stop_event.is_set():
                logging.error("Error fetching state from mirror: %s", e)
            return None

    video_state: dict[str, Any] = {"latest_jpeg": b"", "new_frame_event": None, "loop": None}

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        video_state["loop"] = asyncio.get_running_loop()
        video_state["new_frame_event"] = asyncio.Event()

        video_thread = threading.Thread(
            target=run_frame_capture_loop,
            args=(shm_name, lock, width, height, num_consumers, stop_event, video_state),
            daemon=True,
        )
        video_thread.start()

        async def broadcast_loop():
            logging.info("Starting WebSocket state broadcast loop.")
            while not stop_event.is_set():
                if manager.active_connections:
                    try:
                        state = await asyncio.to_thread(get_formatted_state, state_mirror)
                        if state:
                            await manager.broadcast(state)
                    except Exception as e:
                        if not stop_event.is_set():
                            logging.error("Broadcast loop error: %s", e)
                await asyncio.sleep(0.033)
            logging.info("WebSocket state broadcast loop stopped.")

        broadcast_task = asyncio.create_task(broadcast_loop())
        yield
        stop_event.set()
        try:
            await asyncio.wait_for(broadcast_task, timeout=1.0)
        except asyncio.TimeoutError:
            logging.warning("Broadcast task did not stop in time, cancelling.")
            broadcast_task.cancel()
            try:
                await broadcast_task
            except asyncio.CancelledError:
                pass

    app = FastAPI(title="Light Map Remote Driver", lifespan=lifespan)

    if not allowed_origins:
        allowed_origins = [
            "http://localhost:8000",
            "http://127.0.0.1:8000",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ]
        current_origin = f"http://{host}:{port}"
        if current_origin not in allowed_origins:
            allowed_origins.append(current_origin)
        if port != 8000:
            allowed_origins.extend([f"http://localhost:{port}", f"http://127.0.0.1:{port}"])

    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    logging.info(
        "Starting Remote Driver on %s:%d with allowed origins: %s", host, port, allowed_origins
    )

    @app.websocket("/ws/state")
    async def websocket_endpoint(websocket: WebSocket):
        await manager.connect(websocket)
        try:
            initial_state = await asyncio.to_thread(get_formatted_state, state_mirror)
            if initial_state:
                await websocket.send_json(initial_state)
        except Exception as e:
            logging.error("Error sending initial state: %s", e)

        try:
            while True:
                await websocket.receive_text()
        except Exception:
            manager.disconnect(websocket)

    frontend_dist = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "../../../../frontend/dist")
    )

    app.include_router(build_input_router(results_queue))
    app.include_router(
        build_read_router(
            state_mirror, stop_event, shm_name, video_state, frontend_dist, numpy_to_python
        )
    )

    # Mount static files LAST so it never overrides API routes
    if os.path.exists(frontend_dist):
        app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")
    else:
        logging.warning(
            "Frontend dist directory not found at %s. Dashboard UI will not be available.",
            frontend_dist,
        )

    return app


def remote_driver_worker(
    results_queue: Queue,
    stop_event: Event,
    state_mirror: dict[str, Any],
    shm_name: str | None = None,
    lock: Any = None,
    port: int = 8000,
    host: str = "127.0.0.1",
    width: int = 1920,
    height: int = 1080,
    num_consumers: int = 2,
    allowed_origins: list[str] | None = None,
):
    """Worker process entry point for the Remote Driver."""
    logging.info("Starting Remote Driver on %s:%d", host, port)
    app = create_app(
        results_queue,
        stop_event,
        state_mirror,
        shm_name,
        lock,
        width,
        height,
        num_consumers,
        allowed_origins,
        host=host,
        port=port,
    )
    config = uvicorn.Config(app, host=host, port=port, log_level="warning")
    server = uvicorn.Server(config)
    server.run()
