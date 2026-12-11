import numpy as np

from light_map.core.common_types import GridType, ViewportState
from light_map.rendering.layers.map_grid_layer import MapGridLayer
from light_map.state.world_state import WorldState


def test_map_grid_layer_basic_rendering():
    """Verifies that MapGridLayer produces a full-screen patch with grid crosses."""
    state = WorldState()
    width, height = 1000, 750
    layer = MapGridLayer(state, width, height)

    # Set grid metadata
    state.grid_spacing_svg = 100.0
    state.grid_overlay_visible = True
    state.grid_origin_svg_x = 500.0
    state.grid_origin_svg_y = 375.0
    state.viewport = ViewportState(x=0, y=0, zoom=1.0)

    # Render
    patches, version = layer.render(current_time=1.0)

    assert len(patches) == 1
    patch = patches[0]
    assert patch.width == width
    assert patch.height == height
    assert patch.data.shape == (height, width, 4)

    # Check that it's not empty (should have green pixels)
    # Green is (0, 255, 0) in BGR, so index 1 in BGRA
    assert np.any(patch.data[:, :, 1] == 255)


def test_map_grid_layer_versioning():
    """Verifies that MapGridLayer updates its version when grid metadata or viewport changes."""
    state = WorldState()
    layer = MapGridLayer(state, 1000, 750)

    v1 = layer.get_current_version()

    # Change grid metadata
    state.grid_spacing_svg = 150.0
    v2 = layer.get_current_version()
    assert v2 > v1

    # Change viewport
    state.viewport = ViewportState(x=10, y=10)
    v3 = layer.get_current_version()
    assert v3 > v2


def test_map_grid_layer_rotation():
    """Verifies that MapGridLayer can render with rotation without crashing."""
    state = WorldState()
    width, height = 1000, 750
    layer = MapGridLayer(state, width, height)

    state.grid_spacing_svg = 100.0
    state.grid_overlay_visible = True
    state.viewport = ViewportState(x=0, y=0, zoom=1.0, rotation=45.0)

    patches, _ = layer.render()
    assert len(patches) == 1


def test_map_grid_layer_hex_pointy_far_origin():
    """Hex pointy grid must cover the full viewport even when origin is far away."""
    state = WorldState()
    width, height = 1000, 750
    layer = MapGridLayer(state, width, height)

    state.grid_type = GridType.HEX_POINTY
    state.grid_spacing_svg = 100.0
    state.grid_overlay_visible = True
    state.grid_origin_svg_x = -5000.0
    state.grid_origin_svg_y = -5000.0
    state.viewport = ViewportState(x=0, y=0, zoom=1.0, rotation=0.0)

    patches, _ = layer.render(current_time=1.0)
    data = patches[0].data

    # Every quadrant of the viewport must contain rendered green grid pixels
    assert np.any(data[0:250, 0:250, 1] == 255), "Top-left corner missing hex grid"
    assert np.any(data[0:250, 750:1000, 1] == 255), "Top-right corner missing hex grid"
    assert np.any(data[500:750, 0:250, 1] == 255), "Bottom-left corner missing hex grid"
    assert np.any(data[500:750, 750:1000, 1] == 255), "Bottom-right corner missing hex grid"


def test_map_grid_layer_hex_flat_far_origin():
    """Hex flat grid must cover the full viewport even when origin is far away."""
    state = WorldState()
    width, height = 1000, 750
    layer = MapGridLayer(state, width, height)

    state.grid_type = GridType.HEX_FLAT
    state.grid_spacing_svg = 100.0
    state.grid_overlay_visible = True
    state.grid_origin_svg_x = -5000.0
    state.grid_origin_svg_y = -5000.0
    state.viewport = ViewportState(x=0, y=0, zoom=1.0, rotation=0.0)

    patches, _ = layer.render(current_time=1.0)
    data = patches[0].data

    assert np.any(data[0:250, 0:250, 1] == 255), "Top-left corner missing hex grid"
    assert np.any(data[0:250, 750:1000, 1] == 255), "Top-right corner missing hex grid"
    assert np.any(data[500:750, 0:250, 1] == 255), "Bottom-left corner missing hex grid"
    assert np.any(data[500:750, 750:1000, 1] == 255), "Bottom-right corner missing hex grid"


def test_map_grid_layer_hex_far_origin_rotated():
    """Hex grid must cover the full viewport when origin is far away and rotated."""
    state = WorldState()
    width, height = 1000, 750
    layer = MapGridLayer(state, width, height)

    state.grid_type = GridType.HEX_POINTY
    state.grid_spacing_svg = 100.0
    state.grid_overlay_visible = True
    state.grid_origin_svg_x = 4000.0
    state.grid_origin_svg_y = -4000.0
    state.viewport = ViewportState(x=0, y=0, zoom=1.0, rotation=37.0)

    patches, _ = layer.render(current_time=1.0)
    data = patches[0].data

    assert np.any(data[0:250, 0:250, 1] == 255), "Top-left corner missing hex grid"
    assert np.any(data[0:250, 750:1000, 1] == 255), "Top-right corner missing hex grid"
    assert np.any(data[500:750, 0:250, 1] == 255), "Bottom-left corner missing hex grid"
    assert np.any(data[500:750, 750:1000, 1] == 255), "Bottom-right corner missing hex grid"
