"""CLI entry points for camera intrinsics and projector-camera calibration."""

import logging
import os

import numpy as np

from light_map.calibration.calibration import (
    calibrate_camera_from_images,
    load_calibration_images,
    save_camera_calibration,
)
from light_map.calibration.calibration_logic import (
    calculate_ppi_from_frame,
    calibrate_extrinsics,
    run_calibration_sequence,
)
from light_map.core.display_utils import get_screen_resolution, setup_logging
from light_map.core.storage import StorageManager
from light_map.map.map_config import MapConfigManager
from light_map.vision.infrastructure.camera import Camera


def run_calibrate(args):
    storage = StorageManager(base_dir=args.base_dir)
    storage.ensure_dirs()

    setup_logging()
    logger = logging.getLogger(__name__)
    image_dir = args.image_dir
    logger.info("Looking for images in %s...", image_dir)

    images = load_calibration_images(image_dir)

    if not images:
        logger.error(
            "No images found. Please ensure .jpg or .jpeg files are in the 'images' directory."
        )
        return

    logger.info("Found %d images. Starting calibration...", len(images))

    try:
        camera_matrix, distortion_coefficients = calibrate_camera_from_images(images)

        logger.info("Camera matrix:\n%s", camera_matrix)
        logger.info("Distortion coefficients:\n%s", distortion_coefficients)

        camera_side = getattr(args, "camera", "default") or "default"
        if camera_side == "left":
            filename = "camera_left_calibration.npz"
        elif camera_side == "right":
            filename = "camera_right_calibration.npz"
        else:
            filename = "camera_calibration.npz"

        output_file = storage.get_data_path(filename)
        save_camera_calibration(camera_matrix, distortion_coefficients, output_file=output_file)
        logger.info("Calibration saved to %s", output_file)

    except RuntimeError as e:
        logger.error("Calibration failed: %s", e)


def run_projector_calibrate(args):
    storage = StorageManager(base_dir=args.base_dir)
    storage.ensure_dirs()

    setup_logging()
    logger = logging.getLogger(__name__)

    projector_width, projector_height = get_screen_resolution()
    logger.info("Detected Screen Resolution: %dx%d", projector_width, projector_height)

    map_config = MapConfigManager(storage=storage)

    projector_matrix = None
    ppi = map_config.get_ppi()
    ground_points_camera = None
    ground_points_projector = None

    calibration_file = storage.get_data_path("projector_calibration.npz")
    if os.path.exists(calibration_file):
        try:
            data = np.load(calibration_file)
            projector_matrix = data["projector_matrix"]
            ground_points_camera = data.get("camera_points")
            ground_points_projector = data.get("projector_points")
            logger.info("Loaded existing projector calibration.")
        except Exception as e:
            logger.warning("Failed to load existing projector calibration: %s", e)

    logger.info("Initializing Camera...")
    with Camera() as camera:
        for step in args.steps:
            if step == "projector":
                logger.info("--- Step 1: Projector Calibration (Homography) ---")
                result = run_calibration_sequence(
                    camera,
                    projector_width=projector_width,
                    projector_height=projector_height,
                )

                if result is not None:
                    projector_matrix, ground_points_camera, ground_points_projector = result
                    logger.info("Saving projector calibration...")
                    np.savez(
                        calibration_file,
                        projector_matrix=projector_matrix,
                        camera_points=ground_points_camera,
                        projector_points=ground_points_projector,
                        resolution=np.array([camera.width, camera.height]),
                        camera_resolution=np.array([camera.width, camera.height]),
                        projector_resolution=np.array([projector_width, projector_height]),
                    )
                    logger.info("Projector calibration saved to %s", calibration_file)
                else:
                    logger.error("Projector calibration failed!")
                    return

            elif step == "ppi":
                logger.info("--- Step 2: PPI Calibration ---")
                if projector_matrix is None:
                    logger.error("Cannot run PPI calibration without projector matrix!")
                    continue

                frame = camera.read()
                if frame is None:
                    logger.error("Failed to capture frame for PPI calibration.")
                    continue

                new_ppi = calculate_ppi_from_frame(frame, projector_matrix)
                if new_ppi:
                    ppi = new_ppi
                    map_config.data.global_settings.projector_ppi = ppi
                    map_config.save()
                    logger.info("PPI updated to %.2f and saved.", ppi)
                else:
                    logger.warning("PPI calibration failed or cancelled.")

            elif step == "extrinsics":
                logger.info("--- Step 3: Extrinsics (Camera-to-World) ---")
                if projector_matrix is None:
                    logger.error("Cannot run extrinsics calibration without projector matrix!")
                    continue

                intrinsics_file = storage.get_data_path("camera_calibration.npz")
                if not os.path.exists(intrinsics_file):
                    logger.error("Camera intrinsics missing! Run 'light-map calibrate' first.")
                    continue

                with np.load(intrinsics_file) as data:
                    camera_matrix = data["camera_matrix"]
                    distortion_coefficients = data["distortion_coefficients"]

                if ground_points_camera is None or ground_points_projector is None:
                    logger.error("Ground points missing! Run 'projector' step first.")
                    continue

                frame = camera.read()
                if frame is None:
                    logger.error("Failed to capture frame for extrinsics calibration.")
                    continue

                ext_result = calibrate_extrinsics(
                    frame,
                    projector_matrix,
                    camera_matrix,
                    distortion_coefficients,
                    token_heights={},
                    ppi=ppi,
                    ground_points_camera=ground_points_camera,
                    ground_points_projector=ground_points_projector,
                    token_sizes={},
                )

                if ext_result is not None:
                    rotation_vector, translation_vector, _, _ = ext_result
                    extrinsics_file = storage.get_data_path("camera_extrinsics.npz")
                    np.savez(
                        extrinsics_file,
                        rotation_vector=rotation_vector,
                        translation_vector=translation_vector,
                    )
                    logger.info("Extrinsics saved to %s", extrinsics_file)
                else:
                    logger.error("Extrinsics calibration failed!")

    logger.info("All selected calibration steps finished.")
