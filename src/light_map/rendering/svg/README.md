# SVG Loader Library (`light_map.rendering.svg`)

Modular SVG parsing, OpenCV rasterization, grid detection, and visibility-blocker extraction for Inkscape-authored map files.

## Interface

- `[__init__.py:SVGLoader]` / `[loader.py:SVGLoader]` — Facade that parses an SVG file, exposes `width` / `height`, caches BGR renders via `render(...)`, detects grid spacing/origin via `detect_grid_spacing()`, and extracts `VisibilityBlocker` geometry via `get_visibility_blockers()`.
- `[blockers.py:get_visibility_blockers]` — Traverses an `svgelements.SVG` tree (skipping `symbol` and `defs`) and extracts `VisibilityBlocker` instances from shapes inside recognized visibility layers.
- `[blockers.py:extract_visibility_blocker]` — Converts a single `svgelements.Shape` into a `VisibilityBlocker`, sampling curves at `points_per_unit=0.5` and closing `TALL_OBJECT` / `LOW_OBJECT` polygons.
- `[geometry.py:sample_segment]` — Adaptively samples a curve segment into `(x, y)` points clamped to `[4, 100]` steps.
- `[geometry.py:process_segment]` — Appends integer points for a path segment into `current_points` and returns whether the segment is a `Close`.
- `[geometry.py:convert_path_to_points]` — Splits a transformed `svgelements.Path` into `(closed_subpaths, open_subpaths)` OpenCV point arrays.
- `[geometry.py:collect_path_grid_coords]`, `[geometry.py:collect_line_grid_coords]`, `[geometry.py:collect_grid_coordinates]` — Collect axis-aligned candidate grid coordinates from `Path`, `Rect`, `Line`, and `SimpleLine` elements.
- `[geometry.py:analyze_spacing_and_origin]` — Computes the most common gap (`> 1.0`) and minimum coordinate origin from candidate coordinates.
- `[renderer.py:blend_bgra]` — Alpha-blends a BGRA source array in-place onto a BGR or BGRA destination buffer.
- `[renderer.py:render_image_element]` — Warps and composites `svgelements.Image` (including base64 `data:image/` URIs) onto a BGR/BGRA buffer.
- `[renderer.py:render_text_element]` — Renders `svgelements.Text` onto a BGR/BGRA buffer using OpenCV `FONT_HERSHEY_SIMPLEX`.
- `[renderer.py:render_shape_element]` — Transforms a shape without mutating its segments in place, then applies fill and stroke.
- `[renderer.py:apply_fill]`, `[renderer.py:apply_stroke]`, `[renderer.py:draw_dashed_polyline]` — Render solid fills, linear/radial gradients, and solid or dashed strokes with opacity blending.
- `[renderer.py:resolve_gradient_coord]`, `[renderer.py:get_gradient_stops]`, `[renderer.py:render_linear_gradient]`, `[renderer.py:render_radial_gradient]` — Resolve SVG gradient coordinates, `xlink:href` stop chains, and rasterize linear/radial gradients.
- `[renderer.py:detect_grid_spacing_raster]` — Rasterizes the SVG at width `2048` and runs Canny-edge autocorrelation along X and Y axes as a grid-spacing fallback.
- `[utils.py:get_element_label]` — Resolves an element's `inkscape:label` or `id`.
- `[utils.py:get_element_opacity]` — Parses numeric `opacity` from `element.values`, defaulting to `1.0`.
- `[utils.py:get_viewport_matrix]` — Builds the combined viewport (`scale`, `rotate`, `translate`) and `quality` scaling matrix.
- `[utils.py:get_visibility_type]` — Maps lowercase label substrings (`wall`, `door`, `window`, `unbreakable`, `tall`+`object`, `low`+`object`) to `(VisibilityType | None, is_unbreakable)`.

## Invariants

- `[loader.py:SVGLoader.render]` clamps `quality` to `[0.1, 1.0]` and rounds `scale_factor` (4 decimals), `rotation` (2 decimals), `quality` (2 decimals), and integer offsets before delegating to the `@functools.lru_cache(maxsize=32)` `_render_internal` method.
- `[loader.py:SVGLoader._render_internal]` skips `symbol`, `defs`, `mask`, `radialGradient`, `linearGradient` tags and all elements belonging to door groups (`_find_door_ids`) so doors are rendered dynamically by `DoorLayer`.
- `[renderer.py:render_shape_element]` composes `path.transform * current_matrix` onto copied segments rather than mutating SVG element geometry in place.
- `[renderer.py:apply_stroke]` replaces very dark strokes (`sum(color) < 30`) with white `(255, 255, 255)` for visibility on dark projection surfaces, and repeats odd-length `stroke-dasharray` lists per SVG spec.
- `[geometry.py:sample_segment]` bounds curve tessellation to `max(4, min(100, int(length * points_per_unit)))` steps.
- `[blockers.py:extract_visibility_blocker]` closes open polylines when `v_type` is `VisibilityType.TALL_OBJECT` or `VisibilityType.LOW_OBJECT`.

## Side Effects

- `[loader.py:SVGLoader.__init__]` reads the SVG file from disk via `svgelements.SVG.parse` and logs errors via `logging.error` if parsing fails.
- `[loader.py:SVGLoader._render_internal]` temporarily mutates and restores `elem.values["mask"]` when rendering masked elements to avoid infinite recursion, and caches up to 32 rendered numpy arrays in `_render_internal`'s `lru_cache`.
- `[renderer.py:blend_bgra]`, `[renderer.py:render_image_element]`, `[renderer.py:render_text_element]`, `[renderer.py:render_shape_element]`, `[renderer.py:apply_fill]`, `[renderer.py:apply_stroke]`, `[renderer.py:draw_dashed_polyline]`, `[renderer.py:render_linear_gradient]`, and `[renderer.py:render_radial_gradient]` mutate the caller-supplied `image` / `dst` numpy buffer in place.

## Developer Notes

### Usage

```python
from light_map.rendering.svg import SVGLoader

# Initialize with an SVG file
loader = SVGLoader("maps/dungeon.svg")

# Render to an OpenCV BGR buffer
# Parameters: width, height, scale_factor, offset_x, offset_y, rotation, quality
image = loader.render(1920, 1080, scale_factor=1.5, quality=0.5)

# Extract geometric blockers for the Visibility Engine
# Returns a list of VisibilityBlocker objects
blockers = loader.get_visibility_blockers()

# Detect grid spacing and origin from SVG geometry
spacing, origin_x, origin_y = loader.detect_grid_spacing()
```

### Features & Maintenance

- **Adaptive Curve Sampling**: Bezier curves and Arcs are sampled dynamically based on their length and the current zoom level, ensuring smooth shadows and rendering.
- **Opacity & Transparency**: Full support for `opacity`, `fill-opacity`, and `stroke-opacity` using OpenCV alpha blending.
- **Dashed Lines**: Support for `stroke-dasharray` with automatic scaling.
- **Symbols & Clones**: Support for `<symbol>` and `<use>` elements, enabling efficient reuse of map assets.
- **Layer-based Extraction**: Automatically identifies Walls, Doors, and Windows based on Inkscape layer labels or element IDs.
- **Complexity Guideline**: Methods in this library are intended to maintain low cyclomatic complexity (**Cyclomatic Complexity < 10**); decompose new features (e.g., filters) into helper functions or modules rather than expanding existing functions.

## Verification

```bash
pytest
```
