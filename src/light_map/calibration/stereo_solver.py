"""Sequential solver for stereo calibration and auto-discovery."""

import logging

import cv2
import numpy as np

from light_map.calibration.models import CalibrationResult, LensIntrinsics, StereoExtrinsics
from light_map.calibration.utils import compute_roi_pass2_points, get_marker_partition


logger = logging.getLogger(__name__)


def compute_rotation_angle(R: np.ndarray) -> float:
    """
    Computes the rotation angle in radians from a 3x3 rotation matrix using Rodrigues' trace theorem:
    cos(theta) = (Tr(R) - 1) / 2
    """
    R_3x3 = np.asarray(R[:3, :3], dtype=np.float64)
    if np.linalg.det(R_3x3) < 0:
        raise ValueError("Improper rotation matrix (reflection detected, det < 0)")
    trace = float(np.trace(R_3x3))
    cos_theta = float(np.clip((trace - 1.0) / 2.0, -1.0, 1.0))
    return float(np.arccos(cos_theta))


class SequentialSolver:
    """Implements a multi-phase solver for stereo calibration."""

    def __init__(self, K_L: np.ndarray, dist_L: np.ndarray, K_R: np.ndarray, dist_R: np.ndarray):
        self.K_L = K_L
        self.dist_L = dist_L
        self.K_R = K_R
        self.dist_R = dist_R
        self.marker_partition = get_marker_partition()

    def solve(
        self,
        projected_grid_detections: list[dict],
        ppi_ruler_detections: list[dict],
        token_detections: list[dict],
        tokens_json: dict,
    ) -> CalibrationResult:
        """Executes the sequential solver."""
        projector_ppi, table_points_list, table_homography = self._solve_phase_1(
            projected_grid_detections, ppi_ruler_detections
        )

        pts_3d = {}
        for i, pt in enumerate(table_points_list):
            pts_3d[42 + i] = pt

        corner_ids = [42, 45, 46, 49]
        for i, tid in enumerate([0, 1, 2, 3]):
            corner_id = corner_ids[i]
            if corner_id in pts_3d:
                x, y, _ = pts_3d[corner_id]
                h = 50.0
                for d in token_detections:
                    if d.get("id") == tid:
                        h = d.get("height_mm", 50.0)
                        break
                pts_3d[tid] = np.array([x, y, h], dtype=np.float32)

        pts_2d_l = {}
        pts_2d_r = {}
        for d in list(token_detections) + list(projected_grid_detections):
            mid = d.get("id")
            if mid is not None and mid in pts_3d:
                side = d.get("side", "left")
                if side == "left":
                    pts_2d_l[mid] = np.array(d["points"], dtype=np.float32)
                else:
                    pts_2d_r[mid] = np.array(d["points"], dtype=np.float32)

        extrinsics = self._solve_phase_2(
            token_detections, projected_grid_detections, table_points_list, tokens_json
        )

        R_stereo_raw = extrinsics["R"]
        T_stereo_raw = extrinsics["t"]

        try:
            angle = compute_rotation_angle(R_stereo_raw)
            if angle > np.radians(10):
                logger.warning(
                    "Large rotation angle detected between cameras: %f degrees", np.degrees(angle)
                )
        except ValueError as e:
            logger.warning("Error checking rotation angle: %s", e)

        R_stereo = R_stereo_raw.copy()
        T_stereo = T_stereo_raw.copy()
        if T_stereo[0] < 0:
            logger.info("Negative Tx detected. Swapping camera roles.")
            R_stereo = R_stereo_raw.T
            T_stereo = -R_stereo @ T_stereo_raw

        roi_left, roi_right, R_world_to_l, t_world_to_l, R_world_to_r, t_world_to_r = (
            self._calculate_rois(pts_3d, pts_2d_l, pts_2d_r, R_stereo, T_stereo, projector_ppi)
        )

        return CalibrationResult(
            camera_left_intrinsics=LensIntrinsics(matrix=self.K_L, dist=self.dist_L),
            camera_right_intrinsics=LensIntrinsics(matrix=self.K_R, dist=self.dist_R),
            stereo_extrinsics=StereoExtrinsics(R=R_stereo, t=T_stereo),
            projector_ppi=projector_ppi,
            roi_left=roi_left,
            roi_right=roi_right,
            table_homography=table_homography,
            scale_factor=projector_ppi,
            r_world_to_l=R_world_to_l,
            t_world_to_l=t_world_to_l,
            r_world_to_r=R_world_to_r,
            t_world_to_r=t_world_to_r,
        )

    def _solve_phase_1(
        self,
        grid_dets: list[dict],
        ruler_dets: list[dict],
        projected_grid_detections: list[dict] | None = None,
    ) -> tuple[float, list[np.ndarray], np.ndarray]:
        """Phase 1: Calculate projector_ppi and Z=0 tabletop homography."""
        p40_l = None
        p41_l = None

        if projected_grid_detections is None:
            projected_grid_detections = grid_dets

        for det in ruler_dets:
            side = det.get("side", "left")
            mid = det.get("id")
            if mid is None or side != "left":
                continue
            if mid == 40:
                p40_l = np.array(det["points"], dtype=np.float32)
            elif mid == 41:
                p41_l = np.array(det["points"], dtype=np.float32)

        if p40_l is None or p41_l is None:
            logger.error("Could not find markers 40 and 41 in left camera detections")
            return 96.0, [], np.eye(3)

        p40_center = np.mean(p40_l, axis=0)
        p41_center = np.mean(p41_l, axis=0)
        dist_px = np.linalg.norm(p40_center - p41_center)
        ppi = dist_px / (100.0 / 25.4)

        table_points = []
        grid_pixel_points = []
        for det in projected_grid_detections:
            mid = det.get("id")
            if mid is None or mid < 42 or mid > 49:
                continue
            grid_idx = mid - 42
            ox = (grid_idx % 4 - 1.5) * 40
            oy = (grid_idx // 4 - 0.5) * 40
            table_points.append(np.array([ox, oy, 0.0], dtype=np.float32))
            grid_pixel_points.append(np.mean(det["points"], axis=0))

        table_points_arr = np.array(table_points, dtype=np.float32)
        grid_pixel_points_arr = np.array(grid_pixel_points, dtype=np.float32)

        homography, _ = cv2.findHomography(
            np.array(table_points_arr[:, :2], dtype=np.float32),
            np.array(grid_pixel_points_arr, dtype=np.float32),
        )
        return ppi, table_points_arr.tolist(), homography

    def _solve_phase_2(
        self,
        token_dets: list[dict],
        grid_dets: list[dict],
        table_pts_list: list[np.ndarray],
        tokens_json: dict,
    ) -> dict[str, np.ndarray]:
        """Phase 2: Solve for R and t using Z=0 and Z=h points."""
        table_pts = np.array(table_pts_list)

        pts_3d = {}
        for i, pt in enumerate(table_pts):
            pts_3d[42 + i] = pt

        corner_ids = [42, 45, 46, 49]
        for i, tid in enumerate([0, 1, 2, 3]):
            corner_id = corner_ids[i]
            if corner_id in pts_3d:
                x, y, _ = pts_3d[corner_id]
                h = 50.0
                for d in token_dets:
                    if d.get("id") == tid:
                        h = d.get("height_mm", 50.0)
                        break
                pts_3d[tid] = np.array([x, y, h], dtype=np.float32)

        pts_2d_l = {}
        pts_2d_r = {}
        for d in list(token_dets) + list(grid_dets):
            mid = d.get("id")
            if mid is not None and mid in pts_3d:
                side = d.get("side", "left")
                if side == "left":
                    pts_2d_l[mid] = np.array(d["points"], dtype=np.float32)
                else:
                    pts_2d_r[mid] = np.array(d["points"], dtype=np.float32)

        common_ids = sorted(mid for mid in pts_3d if mid in pts_2d_l and mid in pts_2d_r)
        pts_l = np.vstack([pts_2d_l[mid].reshape(-1, 2) for mid in common_ids]).astype(np.float32)
        pts_r = np.vstack([pts_2d_r[mid].reshape(-1, 2) for mid in common_ids]).astype(np.float32)
        pts_3d_common = np.vstack([pts_3d[mid] for mid in common_ids]).astype(np.float32)

        pts_l = pts_l.reshape(len(common_ids), 2)
        pts_r = pts_r.reshape(len(common_ids), 2)
        pts_3d_common = pts_3d_common.reshape(len(common_ids), 3)

        if len(pts_l) < 4:
            logger.warning("Not enough points for stereo calibration: %d points", len(pts_l))
            return {"R": np.eye(3), "t": np.array([0.128, 0, 0], dtype=np.float32)}

        ret = cv2.stereoCalibrate(
            [pts_3d_common],
            [pts_l],
            [pts_r],
            self.K_L,
            self.dist_L,
            self.K_R,
            self.dist_R,
            (1920, 1080),
            flags=cv2.CALIB_FIX_INTRINSIC,
        )
        r_stereo, t_stereo = ret[5], ret[6]
        return {"R": r_stereo, "t": t_stereo}

    def _calculate_rois(
        self,
        pts_3d: dict[int, np.ndarray],
        pts_2d_l: dict[int, np.ndarray],
        pts_2d_r: dict[int, np.ndarray],
        r_stereo: np.ndarray,
        t_stereo: np.ndarray,
        projector_ppi: float,
    ) -> tuple[
        tuple[int, int, int, int],
        tuple[int, int, int, int],
        np.ndarray,
        np.ndarray,
        np.ndarray,
        np.ndarray,
    ]:
        """Phase 3: Two-pass ROI calculation and table-relative extrinsics derivation."""
        obj_pts = []
        img_pts = []
        for mid in pts_2d_l:
            if mid in pts_3d:
                obj_pts.append(pts_3d[mid])
                img_pts.append(pts_2d_l[mid])

        obj_pts_arr = np.array(obj_pts, dtype=np.float32)
        img_pts_arr = np.array(img_pts, dtype=np.float32)

        success, rvec_world_to_l, t_world_to_l = cv2.solvePnP(
            obj_pts_arr, img_pts_arr, self.K_L, None
        )
        if not success:
            logger.error("Failed to solvePnP for camera L pose.")
            return (
                (0, 0, 1920, 1080),
                (0, 0, 1920, 1080),
                np.eye(3, dtype=np.float32),
                np.zeros((3, 1), dtype=np.float32),
                np.eye(3, dtype=np.float32),
                np.zeros((3, 1), dtype=np.float32),
            )

        R_world_to_l, _ = cv2.Rodrigues(rvec_world_to_l)
        t_world_to_l = t_world_to_l.reshape(3, 1).astype(np.float32)

        R_world_to_r = (r_stereo @ R_world_to_l).astype(np.float32)
        t_world_to_r = (r_stereo @ t_world_to_l + t_stereo.reshape(3, 1)).astype(np.float32)
        rvec_world_to_r, _ = cv2.Rodrigues(R_world_to_r)

        all_3d_pts = np.array(list(pts_3d.values())).reshape(-1, 3).astype(np.float32)
        roi_l, roi_r = compute_roi_pass2_points(
            sensor_res=(1920, 1080),
            r_l=rvec_world_to_l,
            t_l=t_world_to_l,
            r_r=rvec_world_to_r,
            t_r=t_world_to_r,
            projector_ppi=projector_ppi,
            pts_3d=all_3d_pts,
            k_l=self.K_L,
            dist_l=self.dist_L,
            k_r=self.K_R,
            dist_r=self.dist_R,
        )
        return roi_l, roi_r, R_world_to_l, t_world_to_l, R_world_to_r, t_world_to_r
