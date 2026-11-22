# types

TypeScript domain types, backend-synchronized enums, generated Pydantic schema interfaces, and field metadata constants.

## Interface

- Generated enums (`[schema.generated.ts:GmPosition]`, `[schema.generated.ts:TokenDetectionAlgorithm]`, `[schema.generated.ts:NamingStyle]`, `[schema.generated.ts:GridType]`): Configuration enums generated from backend Pydantic models.
- Generated interfaces (`[schema.generated.ts:SizeProfile]`, `[schema.generated.ts:ArucoDefinition]`, `[schema.generated.ts:TokenConfig]`, `[schema.generated.ts:ViewportState]`, `[schema.generated.ts:Token]`, `[schema.generated.ts:SessionData]`, `[schema.generated.ts:MapEntry]`, `[schema.generated.ts:CameraDevice]`, `[schema.generated.ts:StereoVisionConfig]`, `[schema.generated.ts:GlobalConfig]`, `[schema.generated.ts:WedgeSegment]`, `[schema.generated.ts:CoverResult]`, `[schema.generated.ts:FieldMetadata]`): Typed backend schema contracts.
- Generated metadata maps (`[schema.generated.ts:SIZEPROFILE_METADATA]`, `[schema.generated.ts:ARUCODEFINITION_METADATA]`, `[schema.generated.ts:TOKENCONFIG_METADATA]`, `[schema.generated.ts:VIEWPORTSTATE_METADATA]`, `[schema.generated.ts:TOKEN_METADATA]`, `[schema.generated.ts:SESSIONDATA_METADATA]`, `[schema.generated.ts:MAPENTRY_METADATA]`, `[schema.generated.ts:CAMERADEVICE_METADATA]`, `[schema.generated.ts:STEREOVISIONCONFIG_METADATA]`, `[schema.generated.ts:GLOBALCONFIG_METADATA]`, `[schema.generated.ts:WEDGESEGMENT_METADATA]`, `[schema.generated.ts:COVERRESULT_METADATA]`): UI titles, descriptions, bounds, defaults, and select options for each model field.
- Mirrored system enums (`[system.ts:VisibilityType]`, `[system.ts:ResultType]`, `[system.ts:GestureType]`, `[system.ts:SceneId]`, `[system.ts:SelectionType]`, `[system.ts:MenuActions]`): Enums mirrored from Python `common_types.py` and `visibility_types.py`.
- System state contracts (`[system.ts:VisibilityBlocker]`, `[system.ts:WorldState]`, `[system.ts:SystemConfig]`, `[system.ts:MenuState]`, `[system.ts:MapInfo]`, `[system.ts:SystemState]`, `[system.ts:INITIAL_STATE]`): Runtime WebSocket state interfaces, re-exported schema types (`TokenProfile`, `ArucoDefault`), and default initial state.

## Invariants

- `schema.generated.ts` is auto-generated from backend Pydantic models via `python3 scripts/generate_ts_schema.py` and must not be edited manually (`[schema.generated.ts:GmPosition]`).
- Enums in `system.ts` must stay synchronized with Python backend enums (`src/light_map/core/common_types.py` and `src/light_map/visibility/visibility_types.py`), enforced by `tests/test_enum_sync.py` (`[system.ts:VisibilityType]`).

## Side Effects

- None

## Verification

```bash
cd frontend && npm test && npm run build
```
