"""Pydantic request schemas for the Light Map Remote Driver HTTP API."""

from __future__ import annotations

from pydantic import BaseModel

from light_map.core.common_types import GestureType, GridType
from light_map.core.config_schema import StereoVisionConfigSchema


class RemoteHandInput(BaseModel):
    x: int
    y: int
    gesture: GestureType = GestureType.NONE


class RemoteWorldHandInput(BaseModel):
    world_x: float
    world_y: float
    gesture: GestureType = GestureType.NONE


class RemoteToken(BaseModel):
    id: int
    x: float
    y: float
    z: float = 0.0
    angle: float = 0.0


class TokenUpdate(BaseModel):
    name: str | None = None
    color: str | None = None
    type: str | None = None
    profile: str | None = None
    size: int | None = None
    height_mm: float | None = None
    is_map_override: bool | None = None


class ProfileUpdate(BaseModel):
    name: str
    size: int
    height_mm: float


class ViewportConfig(BaseModel):
    zoom: float | None = None
    x: float | None = None
    y: float | None = None
    rotation: float | None = None


class GridConfig(BaseModel):
    offset_x: float
    offset_y: float
    spacing: float | None = None
    grid_type: GridType | None = None
    visible: bool | None = None
    color: str | None = None


class PingRequest(BaseModel):
    token_id: str


class VisionRequest(BaseModel):
    token_id: str | None
    visible: bool | None = None
    color: str | None = None


class SystemConfigUpdate(BaseModel):
    model_config = {"extra": "allow"}

    projector_ppi: float | None = None
    flash_intensity: int | None = None
    pointer_offset_mm: float | None = None
    enable_hand_masking: bool | None = None
    enable_aruco_masking: bool | None = None
    aruco_mask_intensity: int | None = None
    aruco_mask_persistence_s: float | None = None
    aruco_mask_padding: int | None = None
    gm_position: str | None = None
    use_projector_3d_model: bool | None = None
    inspection_linger_duration: float | None = None
    door_thickness_multiplier: float | None = None
    detection_algorithm: str | None = None
    naming_style: str | None = None
    projector_pos_x_override: float | None = None
    projector_pos_y_override: float | None = None
    projector_pos_z_override: float | None = None
    stereo_vision: StereoVisionConfigSchema | None = None
