from __future__ import annotations

import math
from collections import deque
from typing import TYPE_CHECKING

import cv2
import numpy as np

from light_map.core.common_types import CoverResult, GridType, Token, WedgeSegment
from light_map.visibility.cover_kernels import (
    HAS_NUMBA as HAS_NUMBA,
    MASK_VALUE_DOOR_CLOSED as MASK_VALUE_DOOR_CLOSED,
    MASK_VALUE_DOOR_OPEN as MASK_VALUE_DOOR_OPEN,
    MASK_VALUE_LOW as MASK_VALUE_LOW,
    MASK_VALUE_NONE as MASK_VALUE_NONE,
    MASK_VALUE_SOFT_COVER as MASK_VALUE_SOFT_COVER,
    MASK_VALUE_TALL as MASK_VALUE_TALL,
    MASK_VALUE_WALL as MASK_VALUE_WALL,
)
from light_map.visibility.visibility_types import VisibilityBlocker, VisibilityType


if HAS_NUMBA:
    from light_map.visibility.cover_kernels import (
        _numba_bfs_flood_fill as _numba_bfs_flood_fill,
        _numba_calculate_cover_grade as _numba_calculate_cover_grade,
        _numba_is_line_obstructed as _numba_is_line_obstructed,
        _numba_trace_path as _numba_trace_path,
    )

if TYPE_CHECKING:
    from light_map.core.common_types import Token
    from light_map.map.map_config import MapConfigManager


class VisibilityEngine:
    """
    Calculates visibility masks based on high-resolution blocker grids.
    Ensures watertight walls and supports object-based discovery.
    """

    def __init__(self, grid_spacing_svg: float, grid_origin: tuple[float, float] = (0.0, 0.0)):
        self.grid_spacing_svg = grid_spacing_svg
        self.grid_origin = grid_origin
        self.blockers: list[VisibilityBlocker] = []

        # Mask Cache: (token_id, grid_x, grid_y, size) -> (vis_mask, discovered_ids)
        self.mask_cache: dict[tuple[int, int, int, int], tuple[np.ndarray, set[str]]] = {}

        self._footprint_cache: dict[tuple[int, GridType], np.ndarray] = {}

        self.blocker_mask: np.ndarray | None = None
        self.blocker_id_map: np.ndarray | None = None
        self.svg_to_mask_scale = 16.0 / grid_spacing_svg

    @property
    def width(self) -> int:
        return self.blocker_mask.shape[1] if self.blocker_mask is not None else 0

    @property
    def height(self) -> int:
        return self.blocker_mask.shape[0] if self.blocker_mask is not None else 0

    def calculate_mask_dimensions(self, svg_w: float, svg_h: float) -> tuple[int, int]:
        return int(svg_w * self.svg_to_mask_scale), int(svg_h * self.svg_to_mask_scale)

    def update_blockers(
        self,
        blockers: list[VisibilityBlocker],
        mask_width: int = 0,
        mask_height: int = 0,
    ):
        """
        Renders a high-resolution blocker mask and an ID map for discovery.
        """
        self.blockers = blockers
        self.mask_cache = {}

        if mask_width > 0 and mask_height > 0:
            self.blocker_mask = np.zeros((mask_height, mask_width), dtype=np.uint8)
            self.blocker_id_map = np.full((mask_height, mask_width), -1, dtype=np.int32)

        # Priority sorting: LOW_OBJECT (0) -> TALL_OBJECT (1) -> DOOR (2) -> WALL (3)
        # Opaque walls MUST be rendered last to ensure they aren't overwritten by tall object surfaces.
        priority = {
            VisibilityType.LOW_OBJECT: 0,
            VisibilityType.TALL_OBJECT: 1,
            VisibilityType.DOOR: 2,
            VisibilityType.WALL: 3,
        }

        # Sort indices of blockers based on their priority
        sorted_indices = sorted(
            range(len(blockers)), key=lambda i: priority.get(blockers[i].type, 3)
        )

        for idx in sorted_indices:
            blocker = blockers[idx]
            points = blocker.points
            if len(points) < 2:
                continue

            if self.blocker_mask is not None:
                # Windows are transparent to vision
                if blocker.type != VisibilityType.WINDOW:
                    mask_points = []
                    for px, py in points:
                        mx = int(px * self.svg_to_mask_scale)
                        my = int(py * self.svg_to_mask_scale)
                        mask_points.append((mx, my))

                    if blocker.type in (
                        VisibilityType.TALL_OBJECT,
                        VisibilityType.LOW_OBJECT,
                    ):
                        # Render filled polygon for tall and low objects
                        pts = np.array(mask_points, dtype=np.int32).reshape((-1, 1, 2))
                        val = (
                            MASK_VALUE_TALL
                            if blocker.type == VisibilityType.TALL_OBJECT
                            else MASK_VALUE_LOW
                        )
                        cv2.fillPoly(self.blocker_mask, [pts], val)
                        cv2.fillPoly(self.blocker_id_map, [pts], idx)
                    else:
                        for i in range(len(mask_points) - 1):
                            p1 = mask_points[i]
                            p2 = mask_points[i + 1]

                            # Choose pixel value based on blocker type and state
                            if blocker.type == VisibilityType.DOOR:
                                px_val = (
                                    MASK_VALUE_DOOR_OPEN
                                    if blocker.is_open
                                    else MASK_VALUE_DOOR_CLOSED
                                )
                            else:
                                px_val = MASK_VALUE_WALL

                            # Render collision grid
                            cv2.line(self.blocker_mask, p1, p2, px_val, thickness=2)
                            cv2.circle(self.blocker_mask, p1, 1, px_val, -1)
                            cv2.circle(self.blocker_mask, p2, 1, px_val, -1)

                            # Render ID map
                            cv2.line(self.blocker_id_map, p1, p2, idx, thickness=2)
                            cv2.circle(self.blocker_id_map, p1, 1, idx, -1)
                            cv2.circle(self.blocker_id_map, p2, 1, idx, -1)

    def get_token_footprint(self, size: int, grid_type: GridType = GridType.SQUARE) -> np.ndarray:
        """
        Returns a binary footprint mask for a given token size, cached for efficiency.
        The footprint is a square numpy array centered on its own coordinates.
        """
        key = (size, grid_type)
        if key in self._footprint_cache:
            return self._footprint_cache[key]

        # 16 pixels per grid unit.
        r = (size * 16) // 2
        dim = size * 16
        cx_mask, cy_mask = r, r

        temp_footprint = np.zeros((dim, dim), dtype=np.uint8)

        # 1. Determine cell boundaries (Planes ax + by + c <= 0)
        cell_planes_list = []
        if grid_type == GridType.SQUARE:
            cell_planes_list = [
                [1.0, 0.0, -(cx_mask + r)],
                [-1.0, 0.0, (cx_mask - r)],
                [0.0, 1.0, -(cy_mask + r)],
                [0.0, -1.0, (cy_mask - r)],
            ]
        else:
            spacing = 16.0 * size
            apothem = spacing / 2.0
            if grid_type == GridType.HEX_POINTY:
                s32 = math.sqrt(3) / 2.0
                normals = [
                    (1.0, 0.0),
                    (-1.0, 0.0),
                    (0.5, s32),
                    (0.5, -s32),
                    (-0.5, s32),
                    (-0.5, -s32),
                ]
            else:
                s32 = math.sqrt(3) / 2.0
                normals = [
                    (0.0, 1.0),
                    (0.0, -1.0),
                    (s32, 0.5),
                    (s32, -0.5),
                    (-s32, 0.5),
                    (-s32, -0.5),
                ]
            for nx, ny in normals:
                c = -(nx * cx_mask + ny * cy_mask) - apothem
                cell_planes_list.append([nx, ny, c])

        cell_planes = np.array(cell_planes_list, dtype=np.float32)

        # 2. BFS Flood Fill within boundaries
        queue = deque([(cy_mask, cx_mask)])
        visited = np.zeros((dim, dim), dtype=bool)
        if 0 <= cx_mask < dim and 0 <= cy_mask < dim:
            visited[cy_mask, cx_mask] = True
            temp_footprint[cy_mask, cx_mask] = 255

        while queue:
            y, x = queue.popleft()
            for dy, dx in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
                ny, nx = y + dy, x + dx
                if 0 <= nx < dim and 0 <= ny < dim and not visited[ny, nx]:
                    visited[ny, nx] = True
                    is_inside = True
                    for i in range(cell_planes.shape[0]):
                        if (
                            cell_planes[i, 0] * nx + cell_planes[i, 1] * ny + cell_planes[i, 2]
                            > 0.1
                        ):
                            is_inside = False
                            break
                    if is_inside:
                        temp_footprint[ny, nx] = 255
                        queue.append((ny, nx))

        self._footprint_cache[key] = temp_footprint
        return temp_footprint

    def stamp_token_footprint(
        self, mask: np.ndarray, token: Token, value: int = MASK_VALUE_SOFT_COVER
    ):
        """Stamps a token's footprint onto the provided mask."""
        size = token.size if token.size is not None else 1
        # Use SQUARE for cover logic footprint
        footprint = self.get_token_footprint(size, GridType.SQUARE)

        h, w = mask.shape
        fh, fw = footprint.shape

        # Center of the footprint on the mask
        cx = int(token.world_x * self.svg_to_mask_scale)
        cy = int(token.world_y * self.svg_to_mask_scale)

        # Top-left corner on the mask
        tx = cx - fw // 2
        ty = cy - fh // 2

        m_y1, m_y2 = max(0, ty), min(h, ty + fh)
        m_x1, m_x2 = max(0, tx), min(w, tx + fw)

        f_y1, f_y2 = m_y1 - ty, m_y2 - ty
        f_x1, f_x2 = m_x1 - tx, m_x2 - tx

        if m_y2 > m_y1 and m_x2 > m_x1:
            sub_mask = mask[m_y1:m_y2, m_x1:m_x2]
            sub_foot = footprint[f_y1:f_y2, f_x1:f_x2]
            mask[m_y1:m_y2, m_x1:m_x2] = np.where(sub_foot > 0, value, sub_mask)

    def _calculate_token_footprint_with_planes(
        self,
        cx_mask: int,
        cy_mask: int,
        size: int,
        grid_type: GridType = GridType.SQUARE,
        ignore_blockers: bool = False,
    ) -> tuple[np.ndarray, np.ndarray]:
        """
        Calculates the token's 'light source' footprint.
        Uses BFS constrained by grid cell boundaries (square or hex).
        Returns (footprint_mask, cell_planes).
        """
        if self.blocker_mask is None:
            return np.zeros((1, 1), dtype=np.uint8), np.empty((0, 3), dtype=np.float32)

        h, w = self.blocker_mask.shape
        footprint = np.zeros((h, w), dtype=np.uint8)

        if not (0 <= cx_mask < w and 0 <= cy_mask < h):
            return footprint, np.empty((0, 3), dtype=np.float32)

        # 1. Determine cell boundaries (Planes ax + by + c <= 0)
        cell_planes_list = []
        if grid_type == GridType.SQUARE:
            # Radius in mask space (16 units per grid cell)
            r = (size * 16) // 2
            # 4 Planes: x <= cx+r, x >= cx-r, y <= cy+r, y >= cy-r
            cell_planes_list = [
                [1.0, 0.0, -(cx_mask + r)],
                [-1.0, 0.0, (cx_mask - r)],
                [0.0, 1.0, -(cy_mask + r)],
                [0.0, -1.0, (cy_mask - r)],
            ]
        else:
            # Hex Geometry (Radius in mask space is 16 / sqrt(3) * size)
            spacing = 16.0 * size
            apothem = spacing / 2.0

            if grid_type == GridType.HEX_POINTY:
                # Normals for Pointy Top: (±1, 0), (±0.5, ±sqrt(3)/2)
                s32 = math.sqrt(3) / 2.0
                normals = [
                    (1.0, 0.0),
                    (-1.0, 0.0),
                    (0.5, s32),
                    (0.5, -s32),
                    (-0.5, s32),
                    (-0.5, -s32),
                ]
            else:
                # Normals for Flat Top: (0, ±1), (±sqrt(3)/2, ±0.5)
                s32 = math.sqrt(3) / 2.0
                normals = [
                    (0.0, 1.0),
                    (0.0, -1.0),
                    (s32, 0.5),
                    (s32, -0.5),
                    (-s32, 0.5),
                    (-s32, -0.5),
                ]

            for nx, ny in normals:
                # c = -(nx*cx + ny*cy) - apothem
                c = -(nx * cx_mask + ny * cy_mask) - apothem
                cell_planes_list.append([nx, ny, c])

        cell_planes = np.array(cell_planes_list, dtype=np.float32)

        # 2. BFS Flood Fill within boundaries
        queue = deque([(cy_mask, cx_mask)])
        visited = np.zeros((h, w), dtype=bool)
        visited[cy_mask, cx_mask] = True
        footprint[cy_mask, cx_mask] = 255

        while queue:
            y, x = queue.popleft()

            for dy, dx in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
                ny, nx = y + dy, x + dx

                if 0 <= nx < w and 0 <= ny < h and not visited[ny, nx]:
                    visited[ny, nx] = True

                    # Check Plane boundaries
                    is_inside = True
                    for i in range(cell_planes.shape[0]):
                        if cell_planes[i, 0] * nx + cell_planes[i, 1] * ny + cell_planes[i, 2] > 0:
                            is_inside = False
                            break

                    if is_inside:
                        if ignore_blockers:
                            footprint[ny, nx] = 255
                            queue.append((ny, nx))
                        else:
                            # Standard blocker check for abutting walls
                            # Tokens can stand on empty space or tall objects
                            val = self.blocker_mask[ny, nx]
                            if val == 0 or val == 100:
                                footprint[ny, nx] = 255
                                queue.append((ny, nx))

        return footprint, cell_planes

    def _get_footprint_border_points(self, footprint: np.ndarray) -> list[tuple[int, int]]:
        """
        Extracts the (x, y) coordinates of all pixels on the perimeter of the footprint.
        Uses cv2.findContours to ensure they are returned in a spatially ordered path.
        """
        if footprint is None or not np.any(footprint > 0):
            return []

        # Find external contour
        contours, _ = cv2.findContours(footprint, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        if not contours:
            return []

        # Pick the largest contour (the token itself)
        main_contour = max(contours, key=cv2.contourArea)

        # Reshape (N, 1, 2) to (N, 2)
        points = main_contour.reshape((-1, 2))
        return [(int(p[0]), int(p[1])) for p in points]

    def _get_token_boundary_pixels(self, token: Token) -> np.ndarray:
        """
        Helper to get boundary pixels of a token in mask space.
        Returns Nx2 int32 array for Numba.
        """
        cx_mask = int(token.world_x * self.svg_to_mask_scale)
        cy_mask = int(token.world_y * self.svg_to_mask_scale)
        # Use token's profile size if available, default to 1 (Medium)
        size = token.size if token.size is not None else 1

        # Grid type default to SQUARE for cover logic
        # ignore_blockers=True ensures we get the FULL footprint even if part is behind a wall
        footprint, _ = self._calculate_token_footprint_with_planes(
            cx_mask, cy_mask, size, GridType.SQUARE, ignore_blockers=True
        )
        border_points = self._get_footprint_border_points(footprint)

        if not border_points:
            return np.empty((0, 2), dtype=np.int32)

        return np.array(border_points, dtype=np.int32)

    def calculate_token_cover_bonuses(
        self,
        source_token: Token,
        target_token: Token,
        blocker_mask_override: np.ndarray | None = None,
    ) -> CoverResult:
        """
        Calculates AC and Reflex save bonuses for a target token viewed from a source token.
        Returns CoverResult containing bonuses, best apex, and visual segments.
        """
        mask = blocker_mask_override if blocker_mask_override is not None else self.blocker_mask

        if mask is None:
            return CoverResult(0, 0, (0, 0), [], np.empty((0, 2), dtype=np.int32))

        # 1. Get boundary pixels
        npc_pixels = self._get_token_boundary_pixels(target_token)
        pc_pixels = self._get_token_boundary_pixels(source_token)

        if len(npc_pixels) == 0 or len(pc_pixels) == 0:
            return CoverResult(0, 0, (0, 0), [], np.empty((0, 2), dtype=np.int32))

        # 2. Use Numba-optimized cover grade calculation
        if HAS_NUMBA:
            target_center = (
                int(target_token.world_x * self.svg_to_mask_scale),
                int(target_token.world_y * self.svg_to_mask_scale),
            )
            total_ratio, wall_ratio, soft_ratio, best_apex_idx = _numba_calculate_cover_grade(
                npc_pixels, pc_pixels, mask, target_center
            )
        else:
            # Python fallback (not implemented for N^2, returns no cover)
            return CoverResult(0, 0, (0, 0), [], np.empty((0, 2), dtype=np.int32))

        # 3. Map cover grade to Starfinder 1e bonuses
        # Ratio -1.0 means Total Cover (No Line of Effect)
        ac_bonus, reflex_bonus = 0, 0
        explanation = "Clear Line of Sight"
        if total_ratio < 0:
            ac_bonus, reflex_bonus = -1, -1
            explanation = "Total Cover: No line of effect found."
        else:
            # Hard Cover calculation (Wall + Low)
            hard_ratio = total_ratio - soft_ratio
            if total_ratio >= 0.90 and wall_ratio >= 0.50:
                ac_bonus, reflex_bonus = 8, 4
                explanation = f"Improved Cover (+8 AC, +4 Reflex): {total_ratio * 100:.1f}% obscured by walls/obstacles."
            elif hard_ratio >= 0.50:
                ac_bonus, reflex_bonus = 4, 2
                explanation = f"Standard Cover (+4 AC, +2 Reflex): {hard_ratio * 100:.1f}% obscured by obstacles."
            elif hard_ratio > 0.0:
                ac_bonus, reflex_bonus = 2, 1
                explanation = f"Partial Cover (+2 AC, +1 Reflex): {hard_ratio * 100:.1f}% obscured by obstacles."

            # Soft Cover override: Creatures grant +4 AC but +0 Reflex.
            # We take the best bonus from either source.
            if soft_ratio > 0.0:
                if 4 > ac_bonus:
                    ac_bonus = 4
                    explanation = f"Soft Cover (+4 AC, +0 Reflex): {soft_ratio * 100:.1f}% obscured by creatures."
                elif soft_ratio > 0.1:
                    explanation += f" (includes {soft_ratio * 100:.1f}% soft cover)"

        best_apex = (int(pc_pixels[best_apex_idx, 0]), int(pc_pixels[best_apex_idx, 1]))

        # --- NEW SEGMENT EXTRACTION (Angular Sampling) ---
        segments = []
        if ac_bonus != -1:
            # 1. First, identify only the NEAR-SIDE pixels
            target_center = (
                int(target_token.world_x * self.svg_to_mask_scale),
                int(target_token.world_y * self.svg_to_mask_scale),
            )
            near_side_pts = []
            for i in range(len(npc_pixels)):
                nx, ny = npc_pixels[i, 0], npc_pixels[i, 1]
                # Near-Side Filter: (P-C)·(P-A) <= 1.0 (strict)
                if (nx - target_center[0]) * (nx - best_apex[0]) + (ny - target_center[1]) * (
                    ny - best_apex[1]
                ) <= 1.0:
                    near_side_pts.append([nx, ny])

            if not near_side_pts:
                return CoverResult(
                    ac_bonus,
                    reflex_bonus,
                    best_apex,
                    [],
                    npc_pixels,
                    total_ratio,
                    wall_ratio,
                    soft_ratio,
                    explanation=explanation,
                )
            near_side_pixels = np.array(near_side_pts, dtype=np.int32)

            # 2. Calculate angles relative to apex for near-side points ONLY
            angles = np.arctan2(
                near_side_pixels[:, 1] - best_apex[1],
                near_side_pixels[:, 0] - best_apex[0],
            )

            # 3. Sort by angle to enable monotonic sweep across the silhouette
            sort_idx = np.argsort(angles)
            sorted_angles = angles[sort_idx]
            sorted_pixels = near_side_pixels[sort_idx]

            # 4. Handle wrap-around for the subset if needed (to keep it contiguous)
            gaps = np.diff(sorted_angles)
            last_gap = (sorted_angles[0] + 2 * np.pi) - sorted_angles[-1]
            all_gaps = np.concatenate([gaps, [last_gap]])
            max_gap_idx = np.argmax(all_gaps)
            shift = (max_gap_idx + 1) % len(sort_idx)

            sorted_pixels = np.roll(sorted_pixels, -shift, axis=0)

            # 5. Sample statuses for these points
            statuses = np.zeros(len(sorted_pixels), dtype=np.int32)
            for i in range(len(sorted_pixels)):
                nx, ny = sorted_pixels[i, 0], sorted_pixels[i, 1]
                statuses[i] = _numba_trace_path(nx, ny, best_apex[0], best_apex[1], mask)

            # 6. Extract segments by looking at transitions
            if len(statuses) > 1:
                current_start = 0
                for i in range(1, len(statuses)):
                    if statuses[i] != statuses[current_start]:
                        if statuses[current_start] in (0, 2, 3):
                            segments.append(
                                WedgeSegment(current_start, i - 1, int(statuses[current_start]))
                            )
                        current_start = i

                if statuses[current_start] in (0, 2, 3):
                    segments.append(
                        WedgeSegment(current_start, len(statuses) - 1, int(statuses[current_start]))
                    )

            return CoverResult(
                ac_bonus=ac_bonus,
                reflex_bonus=reflex_bonus,
                best_apex=best_apex,
                segments=segments,
                npc_pixels=sorted_pixels,
                total_ratio=total_ratio,
                wall_ratio=wall_ratio,
                soft_ratio=soft_ratio,
                explanation=explanation,
            )

        return CoverResult(
            ac_bonus=ac_bonus,
            reflex_bonus=reflex_bonus,
            best_apex=best_apex,
            segments=[],
            npc_pixels=npc_pixels,
            total_ratio=total_ratio,
            wall_ratio=wall_ratio,
            soft_ratio=soft_ratio,
            explanation=explanation,
        )

    def _is_line_obstructed(self, p1: tuple[int, int], p2: tuple[int, int]) -> bool:
        """
        Checks if any pixel on the line between p1 and p2 is a blocker.
        Returns True if a blocker is found at p1 or any point in between EXCEPT p2.
        """
        if self.blocker_mask is None:
            return False

        x1, y1 = p1
        x2, y2 = p2

        if HAS_NUMBA:
            return _numba_is_line_obstructed(x1, y1, x2, y2, self.blocker_mask)

        h, w = self.blocker_mask.shape
        dx = abs(x2 - x1)
        dy = abs(y2 - y1)
        num_steps = dx if dx > dy else dy

        if num_steps == 0:
            return False

        for i in range(num_steps):
            t = i / num_steps
            px = int(round(x1 + t * (x2 - x1)))
            py = int(round(y1 + t * (y2 - y1)))

            px = max(0, min(px, w - 1))
            py = max(0, min(py, h - 1))

            val = self.blocker_mask[py, px]
            if val == MASK_VALUE_WALL or val == MASK_VALUE_DOOR_CLOSED:
                return True
        return False

    def _find_visible_source(
        self,
        target_p: tuple[int, int],
        border_points: list[tuple[int, int]],
        hint_source: tuple[int, int] | None = None,
    ) -> tuple[int, int] | None:
        """
        Finds a point in border_points that has LOS to target_p.
        Checks the hint_source first for optimization.
        """
        if hint_source is not None:
            if not self._is_line_obstructed(hint_source, target_p):
                return hint_source

        for source_p in border_points:
            if source_p == hint_source:
                continue
            if not self._is_line_obstructed(source_p, target_p):
                return source_p

        return None

    def _calculate_visibility(
        self,
        footprint: np.ndarray,
        vision_range_px: int,
        mask_w: int,
        mask_h: int,
    ) -> tuple[np.ndarray, set[str]]:
        """
        Calculates visibility using a BFS constrained by Line-of-Sight.
        Returns (vision_mask, discovered_ids).
        """
        if self.blocker_mask is None:
            return np.zeros((mask_h, mask_w), dtype=np.uint8), set()

        vis_mask = footprint.copy()
        visited = footprint > 0

        border_points = self._get_footprint_border_points(footprint)
        if not border_points:
            return vis_mask, set()

        coords = np.where(footprint > 0)
        cx = np.mean(coords[1])
        cy = np.mean(coords[0])

        # Determine if the viewer is currently in a TALL zone
        viewer_starts_in_tall = False
        if 0 <= int(cx) < mask_w and 0 <= int(cy) < mask_h:
            if self.blocker_mask[int(cy), int(cx)] == 100:
                viewer_starts_in_tall = True

        if HAS_NUMBA:
            border_xs = np.array([p[0] for p in border_points], dtype=np.int32)
            border_ys = np.array([p[1] for p in border_points], dtype=np.int32)
            v_mask, disc_indices = _numba_bfs_flood_fill(
                self.blocker_mask,
                self.blocker_id_map,
                vis_mask,
                visited,
                border_xs,
                border_ys,
                vision_range_px,
                cx,
                cy,
                len(self.blockers),
                viewer_starts_in_tall,
            )
            # Map indices back to IDs for doors/tall objects
            discovered_ids = {
                self.blockers[i].id
                for i in np.where(disc_indices > 0)[0]
                if self.blockers[i].type in (VisibilityType.DOOR, VisibilityType.TALL_OBJECT)
            }
            return v_mask, discovered_ids

        # Python Fallback (Simplified propagation for brevity)
        discovered_ids = set()
        queue = deque(border_points)
        hint_xs = np.full((mask_h, mask_w), -1, dtype=np.int16)
        hint_ys = np.full((mask_h, mask_w), -1, dtype=np.int16)
        for x, y in border_points:
            hint_xs[y, x], hint_ys[y, x] = x, y

        range_sq = vision_range_px**2

        while queue:
            x, y = queue.popleft()
            hx, hy = hint_xs[y, x], hint_ys[y, x]
            hint = (int(hx), int(hy)) if hx != -1 else None

            for nx, ny in [(x, y + 1), (x, y - 1), (x + 1, y), (x - 1, y)]:
                if 0 <= nx < mask_w and 0 <= ny < mask_h and not visited[ny, nx]:
                    if (nx - cx) ** 2 + (ny - cy) ** 2 <= range_sq:
                        found_source = self._find_visible_source((nx, ny), border_points, hint)
                        if found_source:
                            visited[ny, nx] = True
                            vis_mask[ny, nx] = 255
                            val = self.blocker_mask[ny, nx]
                            if val > 0:  # Blocker
                                bid = self.blocker_id_map[ny, nx]
                                if bid >= 0:
                                    bt = self.blockers[bid].type
                                    if bt in (
                                        VisibilityType.DOOR,
                                        VisibilityType.TALL_OBJECT,
                                    ):
                                        discovered_ids.add(self.blockers[bid].id)

                                    if val == 255 or val == 200:  # STOP for wall/door
                                        continue

                            # Continue flooding for floor or tall object tops
                            hint_xs[ny, nx], hint_ys[ny, nx] = found_source
                            queue.append((nx, ny))

        return vis_mask, discovered_ids

    def get_token_vision_mask(
        self,
        token_id: int,
        origin_x: float,
        origin_y: float,
        size: int,
        vision_range_grid: float,
        mask_width: int,
        mask_height: int,
        grid_type: GridType = GridType.SQUARE,
    ) -> tuple[np.ndarray, set[str]]:
        """
        Calculates a unioned LOS mask and discovered door IDs.
        """
        gx = int((origin_x - self.grid_origin[0]) // self.grid_spacing_svg)
        gy = int((origin_y - self.grid_origin[1]) // self.grid_spacing_svg)
        mask_cache_key = (token_id, gx, gy, size, grid_type)

        if mask_cache_key in self.mask_cache:
            return self.mask_cache[mask_cache_key]

        cx_mask = int(origin_x * self.svg_to_mask_scale)
        cy_mask = int(origin_y * self.svg_to_mask_scale)
        vision_range_px = int(vision_range_grid * 16)

        footprint, cell_planes = self._calculate_token_footprint_with_planes(
            cx_mask, cy_mask, size, grid_type
        )
        result = self._calculate_visibility(footprint, vision_range_px, mask_width, mask_height)

        self.mask_cache[mask_cache_key] = result
        return result

    def get_aggregate_vision_mask(
        self,
        tokens: list[Token],
        map_config: MapConfigManager,
        mask_width: int,
        mask_height: int,
        vision_range_grid: float = 25.0,
        grid_type: GridType = GridType.SQUARE,
    ) -> tuple[np.ndarray | None, set[str]]:
        """
        Calculates combined vision mask and set of discovered door IDs for all PC tokens.
        """
        combined_pc_mask = None
        all_discovered_ids = set()

        pc_tokens = [t for t in tokens if map_config.resolve_token_profile(t.id).type == "PC"]

        for token in pc_tokens:
            token_mask, discovered_ids = self.get_token_vision_mask(
                token.id,
                token.world_x,
                token.world_y,
                size=map_config.resolve_token_profile(token.id).size,
                vision_range_grid=vision_range_grid,
                mask_width=mask_width,
                mask_height=mask_height,
                grid_type=grid_type,
            )
            if combined_pc_mask is None:
                combined_pc_mask = token_mask.copy()
            else:
                cv2.bitwise_or(combined_pc_mask, token_mask, combined_pc_mask)

            all_discovered_ids.update(discovered_ids)

        return combined_pc_mask, all_discovered_ids

    def calculate_tactical_bonuses(
        self,
        attacker: Token,
        all_tokens: list[Token],
        map_config: MapConfigManager,
        map_file: str | None = None,
        enemies_only: bool = False,
        max_range_grid: float = 20.0,
    ) -> dict[int, CoverResult]:
        """Calculates tactical cover bonuses from `attacker` to nearby tokens."""
        return calculate_tactical_bonuses(
            engine=self,
            attacker=attacker,
            all_tokens=all_tokens,
            map_config=map_config,
            map_file=map_file,
            enemies_only=enemies_only,
            max_range_grid=max_range_grid,
        )


def calculate_tactical_bonuses(
    engine: VisibilityEngine,
    attacker: Token,
    all_tokens: list[Token],
    map_config: MapConfigManager,
    map_file: str | None = None,
    enemies_only: bool = False,
    max_range_grid: float = 20.0,
) -> dict[int, CoverResult]:
    """Calculates tactical cover bonuses from `attacker` to nearby tokens using `engine`."""
    import logging

    attacker_profile = map_config.resolve_token_profile(attacker.id, map_file)
    is_attacker_pc = attacker_profile.type == "PC"
    limit_sq = (max_range_grid * engine.grid_spacing_svg) ** 2
    bonuses: dict[int, CoverResult] = {}

    for target in all_tokens:
        if target.id == attacker.id:
            continue

        target_profile = map_config.resolve_token_profile(target.id, map_file)
        if enemies_only:
            is_target_pc = target_profile.type == "PC"
            if is_attacker_pc == is_target_pc:
                continue

        dist_sq = (target.world_x - attacker.world_x) ** 2 + (
            target.world_y - attacker.world_y
        ) ** 2
        if dist_sq > limit_sq:
            continue

        attacker_copy = attacker.copy()
        attacker_copy.size = attacker_profile.size
        target_copy = target.copy()
        target_copy.size = target_profile.size

        augmented_mask = engine.blocker_mask.copy()
        for blocker in all_tokens:
            if blocker.id not in (attacker.id, target.id):
                engine.stamp_token_footprint(augmented_mask, blocker)

        try:
            bonuses[target.id] = engine.calculate_token_cover_bonuses(
                attacker_copy, target_copy, augmented_mask
            )
        except Exception as e:
            logging.getLogger(__name__).error(
                "Error calculating tactical cover for target %d: %s",
                target.id,
                e,
                exc_info=True,
            )

    return bonuses
