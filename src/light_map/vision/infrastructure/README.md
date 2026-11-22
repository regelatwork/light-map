# Vision Infrastructure (`light_map.vision.infrastructure`)

Camera capture wrappers, shared-memory N+2 ring-buffer IPC, multiprocessing worker processes for ArUco/hand/remote pipelines, IPC data models, and tracking coordination.

## Interface

- `[camera.py:Camera]` — Context-managed `cv2.VideoCapture` wrapper supporting Raspberry Pi `libcamerasrc` GStreamer pipelines, standard V4L2 webcams, and `MOCK_CAMERA=1` headless mode (`read`, `release`).
- `[camera.py:MagicMockCamera]` — Headless stub implementing `isOpened`, `set`, `get`, `read` (black frames), and `release`.
- `[camera_operator.py:CameraOperator]` — Producer-side shared-memory manager allocating `num_consumers + 2` BGR frame slots plus a control block (`ref_counts`, `timestamps`, `shm_pushed_ts`, `latest_id`), exposing `_publish_frame` and `cleanup`.
- `[frame_producer.py:FrameProducer]` — Consumer-side shared-memory reader providing `get_latest_timestamp`, `get_shm_pushed_timestamp`, `get_latest_frame`, `release`, and `close`.
- `[process_manager.py:VisionProcessManager]` — Context-managed supervisor that allocates primary (and optional stereo right) `CameraOperator` shared-memory buffers and spawns daemon `ArucoWorker`, `HandWorker`, and `RemoteDriverWorker` processes (`start`, `stop`, `is_healthy`).
- `[workers.py:aruco_worker]` — Multiprocessing target that pulls frames from shared memory (plus optional right-camera stereo SHM), runs `ArucoTokenDetector.detect_raw`, and pushes `DetectionResult(ResultType.ARUCO)` onto `results_queue`.
- `[workers.py:hand_worker]` — Multiprocessing target that pulls frames from shared memory, runs MediaPipe `Hands`, maps ROI-cropped landmarks back to full-frame normalized coordinates, and pushes `DetectionResult(ResultType.HANDS)` onto `results_queue`.
- `[tracking_coordinator.py:TrackingCoordinator]` — Coordinates `TokenTracker` and `TokenFilter`, exposing `map_and_filter_aruco` (returns `{"tokens", "raw_tokens"}`) and `process_aruco_tracking`.
- `[debug_utils.py:DebugVisualizer]` — Static helpers `draw_grid`, `draw_tokens`, and `save_debug_image` for writing diagnostic overlays.
- `[ipc_models.py:FrameHeader]`, `[ipc_models.py:pack_frame_header]`, `[ipc_models.py:unpack_frame_header]` — Binary struct (`<qqiiiii` + 28 padding bytes) and helpers for shared-memory slot headers.
- `[ipc_models.py:SetRoiCommand]`, `[ipc_models.py:SetFullFrameCommand]`, `[ipc_models.py:ShutdownCommand]`, `[ipc_models.py:Token3DState]`, `[ipc_models.py:StereoDiagnostics]`, `[ipc_models.py:ArUcoMarker2D]`, `[ipc_models.py:ArucoDetectionResult]`, `[ipc_models.py:HandLandmark2D]`, `[ipc_models.py:HandDetectionResult]` — IPC command and detection result dataclasses.

## Invariants

- `[camera.py:Camera.__init__]` defaults to `4608x2592` at `8` fps and raises `RuntimeError` if `cap.isOpened()` is false or `read()` is called on a closed camera.
- `[camera_operator.py:CameraOperator]` and `[frame_producer.py:FrameProducer]` share an identical control-block layout (`n = num_consumers + 2` slots, `int32` ref counts, `int64` capture and push timestamps, `int32` latest slot ID).
- `[frame_producer.py:FrameProducer.get_latest_frame]` raises `RuntimeError` if called while a previous frame lease has not been released via `release()`.
- `[workers.py:aruco_worker]` and `[workers.py:hand_worker]` release their shared-memory frame lease in a `finally` block immediately after copying the frame/ROI, drop stale frames when `latest_timestamp <= last_processed_timestamp`, and use non-blocking `results_queue.put_nowait`.
- `[process_manager.py:VisionProcessManager.start]` omits `ArucoWorker` when `remote_mode_tokens == "exclusive"`, omits `HandWorker` when `remote_mode_hands == "exclusive"`, and spawns `RemoteDriverWorker` only when either remote mode is not `"ignore"`.

## Side Effects

- `[camera.py:Camera._initialize_camera]` reads `/sys/firmware/devicetree/base/model` and `MOCK_CAMERA` env var, opens hardware video/GStreamer devices, and logs via `logging`.
- `[camera_operator.py:CameraOperator]` creates, writes to, closes, and unlinks OS POSIX shared-memory segments (`SharedMemory(create=True)` / `shm.unlink()`); `[frame_producer.py:FrameProducer]` attaches to and closes existing shared-memory segments.
- `[process_manager.py:VisionProcessManager]` spawns daemon OS child processes via `multiprocessing.Process`, terminates/kills them on `stop()`, and manages `mp.Queue`, `mp.Event`, and `mp.Lock`.
- `[workers.py:aruco_worker]` and `[workers.py:hand_worker]` run infinite loops until `stop_event.is_set()`, enqueue results to `results_queue`, and log lifecycle/error events.
- `[tracking_coordinator.py:TrackingCoordinator.process_aruco_tracking]` mutates `map_system.ghost_tokens` and `self.token_tracker` calibration/debug state.
- `[debug_utils.py:DebugVisualizer.save_debug_image]` writes timestamped PNG files to the current working directory via `cv2.imwrite`.

## Verification

```bash
pytest
```
