"""Synchronizes WorldState and AppConfig changes to the multiprocessing state_mirror."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING, Any


if TYPE_CHECKING:
    from light_map.interactive_app import InteractiveApp
    from light_map.state.world_state import WorldState


class StateMirrorSynchronizer:
    """Tracks monotonic timestamps and config fields to mirror changes to IPC state_mirror."""

    def __init__(
        self,
        state_mirror: dict[str, Any] | None,
        cam_res: tuple[int, int],
        proj_res: tuple[int, int],
        remote_hands: str,
        remote_tokens: str,
        remote_host: str,
        remote_port: int,
    ):
        self.state_mirror = state_mirror
        self.cam_res = cam_res
        self.proj_res = proj_res
        self.remote_hands = remote_hands
        self.remote_tokens = remote_tokens
        self.remote_host = remote_host
        self.remote_port = remote_port

        self._last_map_config_version = -1
        self._last_debug_mode: bool | None = None
        self._last_map_path: str | None = None
        self._last_fow_disabled: bool | None = None
        self._last_gm_position: str | None = None
        self._last_hand_masking: bool | None = None
        self._last_aruco_masking: bool | None = None
        self._last_world_ts = -1
        self._last_tokens_ts = -1
        self._last_menu_ts = -1
        self._last_projector_pose_ts = -1
        self._last_config_ts = -1
        self._last_aruco_intensity = -1
        self._last_aruco_persistence = -1.0
        self._last_pointer_offset = -1.0
        self._last_tactical_ts = -1

    @staticmethod
    def _serialize_aruco_map(entries: dict[Any, Any]) -> dict[str, dict[str, Any]]:
        return {
            str(k): {
                "name": v.name,
                "type": v.type,
                "profile": v.profile,
                "size": v.size,
                "height_mm": v.height_mm,
                "color": v.color,
            }
            for k, v in entries.items()
        }

    @classmethod
    def _serialize_maps(cls, app: InteractiveApp) -> dict[str, dict[str, Any]]:
        return {
            path: {
                "name": os.path.basename(path),
                "aruco_overrides": cls._serialize_aruco_map(entry.aruco_overrides),
            }
            for path, entry in app.map_config.data.maps.items()
        }

    @staticmethod
    def _serialize_menu(state: WorldState) -> dict[str, Any] | None:
        if not state.menu_state:
            return None
        return {
            "title": state.menu_state.current_menu_title,
            "depth": len(getattr(state.menu_state, "node_stack_titles", [])),
            "items": [item.title for item in state.menu_state.active_items],
        }

    def _build_config_snapshot(
        self, app: InteractiveApp, state: WorldState, include_pose: bool = True
    ) -> dict[str, Any]:
        gs = app.map_config.data.global_settings
        fow_disabled = app.fow_manager.is_disabled if app.fow_manager else True
        snapshot: dict[str, Any] = {
            "cam_res": self.cam_res,
            "proj_res": self.proj_res,
            "remote_hands": self.remote_hands,
            "remote_tokens": self.remote_tokens,
            "remote_host": self.remote_host,
            "remote_port": self.remote_port,
            "enable_hand_masking": app.config.enable_hand_masking,
            "enable_aruco_masking": app.config.enable_aruco_masking,
            "aruco_mask_intensity": app.config.aruco_mask_intensity,
            "aruco_mask_persistence_s": app.config.aruco_mask_persistence_s,
            "aruco_mask_padding": gs.aruco_mask_padding,
            "pointer_offset_mm": app.config.pointer_offset_mm,
            "gm_position": str(app.config.gm_position),
            "debug_mode": app.debug_mode,
            "fow_disabled": fow_disabled,
            "projector_ppi": app.config.projector_ppi,
            "use_projector_3d_model": gs.use_projector_3d_model,
            "projector_pos_x_override": gs.projector_pos_x_override,
            "projector_pos_y_override": gs.projector_pos_y_override,
            "projector_pos_z_override": gs.projector_pos_z_override,
            "door_thickness_multiplier": gs.door_thickness_multiplier,
            "inspection_linger_duration": gs.inspection_linger_duration,
            "detection_algorithm": str(gs.detection_algorithm),
            "naming_style": str(gs.naming_style),
            "current_map_path": app.current_map_path,
            "map_width": app.map_system.svg_loader.width if app.map_system.svg_loader else 0.0,
            "map_height": app.map_system.svg_loader.height if app.map_system.svg_loader else 0.0,
            "token_profiles": {
                k: {"size": v.size, "height_mm": v.height_mm} for k, v in gs.token_profiles.items()
            },
            "aruco_defaults": self._serialize_aruco_map(gs.aruco_defaults),
            "stereo_vision": {
                "enable_stereo": app.config.stereo_vision.enable_stereo,
                "baseline_separation_mm": app.config.stereo_vision.baseline_separation_mm,
                "camera_left_device": app.config.stereo_vision.camera_left_device,
                "camera_right_device": app.config.stereo_vision.camera_right_device,
            },
        }
        if include_pose:
            calibrated_pos = (
                app.config.projector_3d_model.calibrated_projector_center
                if app.config.projector_3d_model
                else None
            )
            snapshot["calibrated_projector_pos"] = (
                calibrated_pos.tolist() if calibrated_pos is not None else None
            )
            snapshot["current_projector_pos"] = state.projector_pose.to_list()
        return snapshot

    def initialize(self, app: InteractiveApp) -> None:
        """Populates initial state_mirror keys before starting workers."""
        if self.state_mirror is None:
            return
        self.state_mirror["config"] = self._build_config_snapshot(
            app, app.state, include_pose=False
        )
        self.state_mirror["world"] = app.state.to_dict()
        self.state_mirror["tokens"] = [t.to_dict() for t in app.state.tokens]
        self.state_mirror["menu"] = self._serialize_menu(app.state)
        self.state_mirror["maps"] = self._serialize_maps(app)

    def sync(self, app: InteractiveApp, state: WorldState) -> None:
        """Pushes changed WorldState, tokens, menu, tactical bonuses, config, and maps."""
        if self.state_mirror is None:
            return

        current_world_ts = max(
            state.scene_version,
            state.viewport_version,
            state.hands_version,
            state.fow_version,
            state.visibility_version,
            state.tactical_bonuses_version,
            state.map_version,
            state.menu_version,
            state.tokens_version,
            state.notifications_version,
            state.projector_pose_version,
            state.config_version,
        )

        if current_world_ts != self._last_world_ts:
            self.state_mirror["world"] = state.to_dict()
            self._last_world_ts = current_world_ts

        if state.tokens_version != self._last_tokens_ts:
            self.state_mirror["tokens"] = [t.to_dict() for t in state.tokens]
            self._last_tokens_ts = state.tokens_version

        if state.menu_version != self._last_menu_ts:
            self.state_mirror["menu"] = self._serialize_menu(state)
            self._last_menu_ts = state.menu_version

        if state.tactical_bonuses_version != self._last_tactical_ts:
            self.state_mirror["tactical_bonuses"] = {
                str(tid): res.to_dict() for tid, res in state.tactical_bonuses.items()
            }
            self._last_tactical_ts = state.tactical_bonuses_version

        current_map_config_version = getattr(app.map_config, "version", 0)
        fow_disabled = app.fow_manager.is_disabled if app.fow_manager else True

        config_changed = (
            current_map_config_version != self._last_map_config_version
            or state.projector_pose_version != self._last_projector_pose_ts
            or state.config_version != self._last_config_ts
            or app.debug_mode != self._last_debug_mode
            or app.current_map_path != self._last_map_path
            or fow_disabled != self._last_fow_disabled
            or str(app.config.gm_position) != self._last_gm_position
            or app.config.enable_hand_masking != self._last_hand_masking
            or app.config.enable_aruco_masking != self._last_aruco_masking
            or app.config.aruco_mask_intensity != self._last_aruco_intensity
            or app.config.aruco_mask_persistence_s != self._last_aruco_persistence
            or app.config.pointer_offset_mm != self._last_pointer_offset
        )

        if config_changed:
            self._last_projector_pose_ts = state.projector_pose_version
            self._last_config_ts = state.config_version
            self._last_debug_mode = app.debug_mode
            self._last_map_path = app.current_map_path
            self._last_fow_disabled = fow_disabled
            self._last_gm_position = str(app.config.gm_position)
            self._last_hand_masking = app.config.enable_hand_masking
            self._last_aruco_masking = app.config.enable_aruco_masking
            self._last_aruco_intensity = app.config.aruco_mask_intensity
            self._last_aruco_persistence = app.config.aruco_mask_persistence_s
            self._last_pointer_offset = app.config.pointer_offset_mm

            self.state_mirror["config"] = self._build_config_snapshot(app, state, include_pose=True)

            if current_map_config_version != self._last_map_config_version:
                self.state_mirror["maps"] = self._serialize_maps(app)
                self._last_map_config_version = current_map_config_version
