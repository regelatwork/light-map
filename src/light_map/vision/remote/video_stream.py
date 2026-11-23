"""Shared-memory MJPEG video streaming loop and async generator for the Remote Driver."""

from __future__ import annotations

import asyncio
import logging
import time
from multiprocessing import Event
from typing import Any

import cv2

from light_map.vision.infrastructure.frame_producer import FrameProducer


def run_frame_capture_loop(
    shm_name: str | None,
    lock: Any,
    width: int,
    height: int,
    num_consumers: int,
    stop_event: Event,
    video_state: dict[str, Any],
) -> None:
    """Reads frames from shared memory, resizes to <=1280x720, and encodes JPEG bytes."""
    if not shm_name or not lock:
        logging.info("Video feed disabled (no SHM provided).")
        return

    producer: FrameProducer | None = None
    try:
        producer = FrameProducer(
            shm_name=shm_name,
            width=width,
            height=height,
            num_consumers=num_consumers,
        )
        producer.lock = lock
        last_processed_timestamp = -1

        logging.info("Video stream capture loop started (SHM: %s)", shm_name)
        while not stop_event.is_set():
            latest_timestamp = producer.get_latest_timestamp()
            if latest_timestamp is None or latest_timestamp <= last_processed_timestamp:
                time.sleep(0.01)
                continue

            try:
                frame_view = producer.get_latest_frame()
                if frame_view is None:
                    time.sleep(0.01)
                    continue

                frame_height, frame_width = frame_view.shape[:2]
                scale = min(1280 / frame_width, 720 / frame_height)
                new_width, new_height = (
                    int(frame_width * scale),
                    int(frame_height * scale),
                )
                frame_copy = cv2.resize(frame_view, (new_width, new_height))
            finally:
                producer.release()
                frame_view = None

            ret, jpeg = cv2.imencode(".jpg", frame_copy, [int(cv2.IMWRITE_JPEG_QUALITY), 60])
            if ret:
                video_state["latest_jpeg"] = jpeg.tobytes()
                if video_state["loop"] and not video_state["loop"].is_closed():
                    video_state["loop"].call_soon_threadsafe(video_state["new_frame_event"].set)

            last_processed_timestamp = latest_timestamp
    except Exception as e:
        logging.error("Video capture loop error: %s", e, exc_info=True)
    finally:
        if producer is not None:
            producer.close()
        logging.info("Video stream capture loop stopped.")


async def mjpeg_frame_generator(stop_event: Event, video_state: dict[str, Any]):
    """Async generator yielding multipart MJPEG chunks whenever a new frame arrives."""
    while not stop_event.is_set():
        if not video_state["new_frame_event"]:
            await asyncio.sleep(0.1)
            continue

        await video_state["new_frame_event"].wait()
        video_state["new_frame_event"].clear()

        jpeg_bytes = video_state["latest_jpeg"]
        if jpeg_bytes:
            yield (b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpeg_bytes + b"\r\n")
