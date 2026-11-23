"""FastAPI route builders for the Light Map Remote Driver."""

from __future__ import annotations

import hashlib
import logging
import os
import time
from collections.abc import Callable
from multiprocessing import Event, Queue
from typing import Any

import numpy as np
from fastapi import APIRouter, Header, Query, Response
from fastapi.responses import FileResponse, StreamingResponse

from light_map.core.common_types import Action, DetectionResult, ResultType, Token
from light_map.core.config_schema import CoverResultSchema
from light_map.core.scene import HandInput
from light_map.vision.remote.schemas import (
    GridConfig,
    PingRequest,
    ProfileUpdate,
    RemoteHandInput,
    RemoteToken,
    RemoteWorldHandInput,
    SystemConfigUpdate,
    TokenUpdate,
    ViewportConfig,
    VisionRequest,
)
from light_map.vision.remote.video_stream import mjpeg_frame_generator


def build_input_router(results_queue: Queue) -> APIRouter:
    """Builds HTTP routes that inject inputs, actions, and config mutations onto results_queue."""
    router = APIRouter()

    @router.post("/input/hands")
    def inject_hands(hands: list[RemoteHandInput]):
        processed_hands = [
            HandInput(
                gesture=hand.gesture,
                proj_pos=(hand.x, hand.y),
                unit_direction=(0.0, 0.0),
                raw_landmarks=None,
            )
            for hand in hands
        ]
        res = DetectionResult(
            timestamp=time.monotonic_ns(),
            type=ResultType.HANDS,
            data=processed_hands,
        )
        results_queue.put(res)
        return {"status": "injected", "count": len(processed_hands)}

    @router.post("/input/hands/world")
    def inject_hands_world(hands: list[RemoteWorldHandInput]):
        hands_data = [
            hand.model_dump() if hasattr(hand, "model_dump") else hand.dict() for hand in hands
        ]
        res = DetectionResult(
            timestamp=time.monotonic_ns(),
            type=ResultType.ACTION,
            data={"action": "INJECT_HANDS_WORLD", "hands": hands_data},
        )
        results_queue.put(res)
        return {"status": "injected", "count": len(hands)}

    @router.post("/input/tokens")
    def inject_tokens(tokens: list[RemoteToken]):
        processed_tokens = [
            Token(
                id=token.id,
                world_x=token.x,
                world_y=token.y,
                world_z=token.z,
                confidence=1.0,
            )
            for token in tokens
        ]
        res = DetectionResult(
            timestamp=time.monotonic_ns(),
            type=ResultType.ARUCO,
            data={"tokens": processed_tokens, "raw_tokens": processed_tokens},
        )
        res.metadata["source"] = "remote"
        results_queue.put(res)
        return {"status": "injected", "count": len(processed_tokens)}

    @router.post("/input/aruco_corners")
    def inject_aruco_corners(corners: list[list[list[float]]], ids: list[int]):
        try:
            marker_corners = [np.array(c, dtype=np.float32) for c in corners]
            res = DetectionResult(
                timestamp=time.perf_counter_ns(),
                type=ResultType.ARUCO,
                data={"corners": marker_corners, "ids": ids},
            )
            results_queue.put(res)
            return {"status": "injected", "count": len(ids)}
        except Exception as e:
            logging.error("Error in inject_aruco_corners: %s", e, exc_info=True)
            raise

    @router.put("/state/tokens/{token_id}")
    def update_token(token_id: int, update: TokenUpdate):
        res = DetectionResult(
            timestamp=time.monotonic_ns(),
            type=ResultType.ACTION,
            data={
                "action": "UPDATE_TOKEN",
                "id": token_id,
                "name": update.name,
                "color": update.color,
                "type": update.type,
                "profile": update.profile,
                "size": update.size,
                "height_mm": update.height_mm,
                "is_map_override": update.is_map_override,
            },
        )
        results_queue.put(res)
        return {"status": "update_queued", "id": token_id}

    @router.delete("/state/tokens/{token_id}")
    def delete_token(token_id: int):
        res = DetectionResult(
            timestamp=time.monotonic_ns(),
            type=ResultType.ACTION,
            data={"action": "DELETE_TOKEN", "id": token_id},
        )
        results_queue.put(res)
        return {"status": "delete_queued", "id": token_id}

    @router.delete("/state/tokens/{token_id}/override")
    def delete_token_override(token_id: int):
        res = DetectionResult(
            timestamp=time.monotonic_ns(),
            type=ResultType.ACTION,
            data={"action": "DELETE_TOKEN_OVERRIDE", "id": token_id},
        )
        results_queue.put(res)
        return {"status": "delete_queued", "id": token_id}

    @router.put("/state/profiles")
    def update_profile(update: ProfileUpdate):
        res = DetectionResult(
            timestamp=time.monotonic_ns(),
            type=ResultType.ACTION,
            data={
                "action": "UPDATE_TOKEN_PROFILE",
                "name": update.name,
                "size": update.size,
                "height_mm": update.height_mm,
            },
        )
        results_queue.put(res)
        return {"status": "update_queued", "name": update.name}

    @router.delete("/state/profiles/{name}")
    def delete_profile(name: str):
        res = DetectionResult(
            timestamp=time.monotonic_ns(),
            type=ResultType.ACTION,
            data={"action": "DELETE_TOKEN_PROFILE", "name": name},
        )
        results_queue.put(res)
        return {"status": "delete_queued", "name": name}

    @router.post("/input/action")
    def inject_action(action: str, payload: str | None = None):
        res = DetectionResult(
            timestamp=time.monotonic_ns(),
            type=ResultType.ACTION,
            data={"action": action, "payload": payload},
        )
        results_queue.put(res)
        return {"status": "injected", "action": action}

    @router.post("/actions/exclusive-vision")
    def toggle_exclusive_vision(request: VisionRequest):
        res = DetectionResult(
            timestamp=time.monotonic_ns(),
            type=ResultType.ACTION,
            data={"action": Action.TOGGLE_EXCLUSIVE_VISION, "token_id": request.token_id},
        )
        results_queue.put(res)
        return {"status": "injected", "action": Action.TOGGLE_EXCLUSIVE_VISION}

    @router.post("/actions/ping")
    def trigger_ping(request: PingRequest):
        res = DetectionResult(
            timestamp=time.monotonic_ns(),
            type=ResultType.ACTION,
            data={"action": Action.TRIGGER_PING, "token_id": request.token_id},
        )
        results_queue.put(res)
        return {"status": "injected", "action": Action.TRIGGER_PING}

    @router.post("/map/zoom")
    def zoom_map(delta: float):
        res = DetectionResult(
            timestamp=time.monotonic_ns(),
            type=ResultType.ACTION,
            data={"action": "ZOOM", "delta": delta},
        )
        results_queue.put(res)
        return {"status": "injected", "delta": delta}

    @router.post("/config/viewport")
    def set_viewport(config: ViewportConfig):
        data: dict[str, Any] = {"action": "SET_VIEWPORT"}
        if config.zoom is not None:
            data["zoom"] = config.zoom
        if config.x is not None:
            data["x"] = config.x
        if config.y is not None:
            data["y"] = config.y
        if config.rotation is not None:
            data["rotation"] = config.rotation
        res = DetectionResult(
            timestamp=time.monotonic_ns(),
            type=ResultType.ACTION,
            data=data,
        )
        results_queue.put(res)
        return {"status": "injected"}

    @router.post("/config/grid")
    def set_grid_config(config: GridConfig):
        res = DetectionResult(
            timestamp=time.monotonic_ns(),
            type=ResultType.ACTION,
            data={
                "action": "UPDATE_GRID",
                "offset_x": config.offset_x,
                "offset_y": config.offset_y,
                "spacing": config.spacing,
                "grid_type": config.grid_type,
                "visible": config.visible,
                "color": config.color,
            },
        )
        results_queue.put(res)
        return {"status": "injected"}

    @router.post("/config/system")
    def update_system_config(config: SystemConfigUpdate):
        data: dict[str, Any] = {"action": "UPDATE_SYSTEM_CONFIG"}
        data.update(config.model_dump(exclude_unset=True))
        res = DetectionResult(
            timestamp=time.monotonic_ns(),
            type=ResultType.ACTION,
            data=data,
        )
        results_queue.put(res)
        return {"status": "injected"}

    @router.post("/menu/interact")
    def interact_menu(index: int = Query(...)):
        logging.debug("RemoteDriver: Received /menu/interact?index=%s", index)
        res = DetectionResult(
            timestamp=time.monotonic_ns(),
            type=ResultType.ACTION,
            data={"action": "MENU_INTERACT", "index": index},
        )
        results_queue.put(res)
        return {"status": "injected", "index": index}

    @router.post("/map/load")
    def load_map(path: str, load_session: bool = True):
        res = DetectionResult(
            timestamp=time.monotonic_ns(),
            type=ResultType.ACTION,
            data={"action": "LOAD_MAP", "map_file": path, "load_session": load_session},
        )
        results_queue.put(res)
        return {"status": "injected", "map": path}

    return router


def build_read_router(
    state_mirror: dict[str, Any],
    stop_event: Event,
    shm_name: str | None,
    video_state: dict[str, Any],
    frontend_dist: str,
    numpy_to_python: Callable[[Any], Any],
) -> APIRouter:
    """Builds read-only HTTP routes for state snapshots, assets, logs, and video stream."""
    router = APIRouter()

    @router.get("/video_feed")
    async def video_feed():
        if not shm_name:
            return {"error": "Video feed not available"}
        return StreamingResponse(
            mjpeg_frame_generator(stop_event, video_state),
            media_type="multipart/x-mixed-replace; boundary=frame",
        )

    @router.get("/health")
    def health():
        return {"status": "ok", "stop_event": stop_event.is_set()}

    @router.get("/config")
    def get_config(response: Response):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
        return numpy_to_python(state_mirror.get("config", {}))

    @router.get("/state/menu")
    def get_menu_state():
        return numpy_to_python(state_mirror.get("menu", {}))

    @router.get("/state/world")
    def get_world_state():
        return numpy_to_python(state_mirror.get("world", {}))

    @router.get("/state/tokens")
    def get_tokens():
        return numpy_to_python(state_mirror.get("tokens", []))

    @router.get("/state/blockers")
    def get_blockers():
        return numpy_to_python(state_mirror.get("world", {}).get("blockers", []))

    @router.get("/state/dwell")
    async def get_dwell_state():
        return numpy_to_python(state_mirror.get("world", {}).get("dwell_state", {}))

    @router.get("/tactical/cover", response_model=dict[int, CoverResultSchema])
    async def get_tactical_cover(attacker_id: int | None = Query(None)):
        bonuses = state_mirror.get("tactical_bonuses", {})
        return numpy_to_python(bonuses)

    @router.get("/state/logs")
    def get_logs(lines: int = 100):
        try:
            from light_map.core.storage import StorageManager

            log_path = StorageManager().get_state_path("light_map.log")
            if not os.path.exists(log_path):
                return {"logs": []}
            with open(log_path) as f:
                all_lines = f.readlines()
                return {"logs": [line.strip() for line in all_lines[-lines:]]}
        except Exception as e:
            return {"error": str(e)}

    @router.get("/map/svg")
    def get_map_svg(if_none_match: str = Header(None)):
        current_map = state_mirror.get("config", {}).get("current_map_path")
        if current_map and os.path.exists(current_map):
            stat = os.stat(current_map)
            etag = f'"{int(stat.st_mtime)}-{stat.st_size}"'
            if if_none_match == etag:
                return Response(status_code=304)
            return FileResponse(
                current_map,
                media_type="image/svg+xml",
                headers={"ETag": etag, "Cache-Control": "no-cache"},
            )
        return {"error": "No map loaded"}

    @router.get("/map/fow")
    def get_map_fow(if_none_match: str = Header(None)):
        current_map = state_mirror.get("config", {}).get("current_map_path")
        if current_map:
            from light_map.core.storage import StorageManager

            stem = os.path.splitext(os.path.basename(current_map))[0]
            path_hash = hashlib.md5(current_map.encode()).hexdigest()[:8]
            fow_path = os.path.join(
                StorageManager().get_data_dir(), "fow", f"{stem}_{path_hash}", "fow.png"
            )
            if os.path.exists(fow_path):
                stat = os.stat(fow_path)
                etag = f'"{int(stat.st_mtime)}-{stat.st_size}"'
                if if_none_match == etag:
                    return Response(status_code=304)
                return FileResponse(
                    fow_path,
                    media_type="image/png",
                    headers={"ETag": etag, "Cache-Control": "no-cache"},
                )
        return {"error": "No FOW available"}

    @router.get("/maps")
    def get_maps():
        maps_dict = numpy_to_python(state_mirror.get("maps", {}))
        return [
            {"path": path, "name": info.get("name", os.path.basename(path))}
            for path in maps_dict.keys()
            for info in [maps_dict[path]]
        ]

    @router.get("/state/clock")
    def get_clock():
        return {"time_monotonic": time.monotonic()}

    @router.get("/player")
    def serve_player():
        index_path = os.path.join(frontend_dist, "index.html")
        if os.path.exists(index_path):
            return FileResponse(index_path, media_type="text/html")
        return {"error": "Frontend build not found"}

    return router
