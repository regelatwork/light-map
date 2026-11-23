"""Numba-accelerated raycast, BFS visibility flood-fill, and tactical cover kernels."""

from __future__ import annotations

import math

import numpy as np


HAS_NUMBA = False
try:
    from numba import njit

    HAS_NUMBA = True
except ImportError:
    HAS_NUMBA = False


# Blocker Mask Constants
MASK_VALUE_NONE = 0
MASK_VALUE_WALL = 255
MASK_VALUE_DOOR_CLOSED = 200
MASK_VALUE_DOOR_OPEN = 150
MASK_VALUE_TALL = 100
MASK_VALUE_SOFT_COVER = 75
MASK_VALUE_LOW = 50


if HAS_NUMBA:

    @njit(cache=True)
    def _numba_trace_path(x1: int, y1: int, x2: int, y2: int, blocker_mask: np.ndarray) -> int:
        """
        Traces a path from Target (x1, y1) to Attacker (x2, y2).
        Returns:
            0: Clear
            1: Blocked (Wall/Door/Tall)
            2: Obscured (Low Object meeting Starfinder 1e conditions)
            3: Soft Cover
        """
        h, w = blocker_mask.shape
        dx = abs(x2 - x1)
        dy = abs(y2 - y1)
        total_dist = math.sqrt(dx * dx + dy * dy)
        num_steps = int(max(dx, dy))

        if num_steps == 0:
            return 0

        result = 0
        for i in range(num_steps + 1):
            t = i / num_steps
            px = int(round(x1 + t * (x2 - x1)))
            py = int(round(y1 + t * (y2 - y1)))

            if px < 0 or px >= w or py < 0 or py >= h:
                continue

            val = blocker_mask[py, px]
            if val == 255 or val == 200 or val == 100:
                return 1
            if val == 50:
                dist_to_obj = math.sqrt((px - x1) ** 2 + (py - y1) ** 2)
                if dist_to_obj <= 96.0 and dist_to_obj < (total_dist / 2.0):
                    result = 2
            elif val == 75:
                if result == 0:
                    result = 3

        return result

    @njit(cache=True)
    def _numba_calculate_cover_grade(
        npc_pixels: np.ndarray,
        pc_pixels: np.ndarray,
        blocker_mask: np.ndarray,
        target_center: tuple[int, int],
    ) -> tuple[float, float, float, int]:
        """Numba-optimized check of visibility from PC boundary pixels to near-side NPC pixels."""
        num_npc_total = len(npc_pixels)
        num_pc = len(pc_pixels)
        if num_npc_total == 0 or num_pc == 0:
            return 0.0, 0.0, 0.0, 0

        min_total_ratio = 1.1
        min_wall_ratio = 1.1
        min_soft_ratio = 1.1
        min_dist_to_target = 1e9
        found_any_loe = False
        best_index = 0

        for j in range(num_pc):
            px, py = pc_pixels[j, 0], pc_pixels[j, 1]

            obscured_count = 0
            wall_count = 0
            soft_count = 0
            num_near_side = 0
            has_any_loe_from_this_corner = False

            for i in range(num_npc_total):
                nx, ny = npc_pixels[i, 0], npc_pixels[i, 1]

                dx_cp = nx - target_center[0]
                dy_cp = ny - target_center[1]
                dx_ap = nx - px
                dy_ap = ny - py
                if (dx_cp * dx_ap + dy_cp * dy_ap) <= 1:
                    num_near_side += 1
                    status = _numba_trace_path(nx, ny, px, py, blocker_mask)

                    if status != 0:
                        obscured_count += 1
                        if status == 1:
                            wall_count += 1
                        elif status == 3:
                            soft_count += 1

                    if status != 1:
                        has_any_loe_from_this_corner = True

            if num_near_side > 0 and has_any_loe_from_this_corner:
                found_any_loe = True
                total_ratio = obscured_count / num_near_side
                wall_ratio = wall_count / num_near_side
                soft_ratio = soft_count / num_near_side
                dist_to_target = math.sqrt(
                    (px - target_center[0]) ** 2 + (py - target_center[1]) ** 2
                )

                is_better = False
                if wall_ratio < min_wall_ratio:
                    is_better = True
                elif wall_ratio == min_wall_ratio:
                    if total_ratio < min_total_ratio:
                        is_better = True
                    elif total_ratio == min_total_ratio:
                        if dist_to_target < min_dist_to_target:
                            is_better = True

                if is_better:
                    min_wall_ratio = wall_ratio
                    min_total_ratio = total_ratio
                    min_soft_ratio = soft_ratio
                    min_dist_to_target = dist_to_target
                    best_index = j

        if not found_any_loe:
            return -1.0, -1.0, -1.0, 0

        return min_total_ratio, min_wall_ratio, min_soft_ratio, best_index

    @njit(cache=True)
    def _numba_is_line_obstructed(
        x1: int,
        y1: int,
        x2: int,
        y2: int,
        blocker_mask: np.ndarray,
        viewer_starts_in_tall: bool,
    ) -> bool:
        """Numba-optimized line obstruction check enforcing the tall-object First Exit rule."""
        h, w = blocker_mask.shape
        dx = abs(x2 - x1)
        dy = abs(y2 - y1)
        num_steps = dx if dx > dy else dy

        if num_steps == 0:
            return False

        has_exited_initial_tall_zone = not viewer_starts_in_tall
        in_tall_zone = viewer_starts_in_tall

        for i in range(num_steps):
            t = i / num_steps
            px = int(round(x1 + t * (x2 - x1)))
            py = int(round(y1 + t * (y2 - y1)))

            if px < 0:
                px = 0
            elif px >= w:
                px = w - 1
            if py < 0:
                py = 0
            elif py >= h:
                py = h - 1

            val = blocker_mask[py, px]

            if val == 255 or val == 200:
                return True

            is_currently_tall = val == 100

            if in_tall_zone and not is_currently_tall:
                if has_exited_initial_tall_zone:
                    return True
                has_exited_initial_tall_zone = True
                in_tall_zone = False
            elif not in_tall_zone and is_currently_tall:
                in_tall_zone = True

        return False

    @njit(cache=True)
    def _numba_bfs_flood_fill(
        blocker_mask: np.ndarray,
        blocker_id_map: np.ndarray,
        vis_mask: np.ndarray,
        visited: np.ndarray,
        border_xs: np.ndarray,
        border_ys: np.ndarray,
        vision_range_px: int,
        cx: float,
        cy: float,
        num_blockers: int,
        viewer_starts_in_tall: bool,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Numba-optimized BFS visibility propagation tracking discovered blocker indices."""
        h, w = blocker_mask.shape
        range_sq = vision_range_px**2

        discovered_indices = np.zeros(num_blockers, dtype=np.uint8)
        hint_indices = np.full((h, w), -1, dtype=np.int32)
        queue_x = np.empty(w * h, dtype=np.int32)
        queue_y = np.empty(w * h, dtype=np.int32)
        head = 0
        tail = 0

        for i in range(len(border_xs)):
            bx, by = border_xs[i], border_ys[i]
            queue_x[tail] = bx
            queue_y[tail] = by
            tail += 1
            hint_indices[by, bx] = i

        while head < tail:
            x = queue_x[head]
            y = queue_y[head]
            head += 1

            parent_hint_idx = hint_indices[y, x]

            for dx, dy in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
                nx, ny = x + dx, y + dy

                if nx < 0 or nx >= w or ny < 0 or ny >= h:
                    continue

                if visited[ny, nx]:
                    continue

                if (nx - cx) ** 2 + (ny - cy) ** 2 > range_sq:
                    continue

                val = blocker_mask[ny, nx]
                found_hint = -1

                if parent_hint_idx != -1:
                    sx = border_xs[parent_hint_idx]
                    sy = border_ys[parent_hint_idx]
                    if not _numba_is_line_obstructed(
                        sx, sy, nx, ny, blocker_mask, viewer_starts_in_tall
                    ):
                        found_hint = parent_hint_idx

                if found_hint == -1:
                    for i in range(len(border_xs)):
                        if i == parent_hint_idx:
                            continue
                        sx = border_xs[i]
                        sy = border_ys[i]
                        if not _numba_is_line_obstructed(
                            sx, sy, nx, ny, blocker_mask, viewer_starts_in_tall
                        ):
                            found_hint = i
                            break

                if found_hint != -1:
                    visited[ny, nx] = True
                    vis_mask[ny, nx] = 255

                    if val == 255 or val == 200:
                        bid = blocker_id_map[ny, nx]
                        if bid >= 0:
                            discovered_indices[bid] = 1
                    else:
                        if val == 100 or val == 150:
                            bid = blocker_id_map[ny, nx]
                            if bid >= 0:
                                discovered_indices[bid] = 1

                        hint_indices[ny, nx] = found_hint
                        queue_x[tail] = nx
                        queue_y[tail] = ny
                        tail += 1

        return vis_mask, discovered_indices
