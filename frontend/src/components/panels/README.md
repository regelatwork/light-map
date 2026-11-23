# panels

GM dashboard views, sidebars, calibration wizards, settings modals, and token/map editors.

## Interface

- `Dashboard` (`[Dashboard.tsx:Dashboard]`): Main GM control layout switching between `SchematicCanvas`, `CalibrationWizard`, and `TokenLibrary`, alongside system status, `MapLibrary`, menu controls, `SettingsModal`, and `ConfigurationSidebar`.
- `ConfigurationSidebar` (`[ConfigurationSidebar.tsx:ConfigurationSidebar]`): Right-hand sidebar for toggling grid/viewport edit modes, grid overlay visibility/color, manual ArUco ID selection, door toggles, and `TokenPropertiesEditor`.
- `CalibrationWizard` (`[CalibrationWizard.tsx:CalibrationWizard]`): Displays mono or stereo `/video_feed` streams and triggers backend calibration routines with per-scene instructions.
- `SettingsModal` (`[SettingsModal.tsx:SettingsModal]`): Tabbed modal (`grid`, `vision`, `hardware`, `system`) hosting grid/view controls, `VisionControl`, `HardwareAlignment`, debug toggle, and GM position buttons.
- `MapLibrary` (`[MapLibrary.tsx:MapLibrary]`): Collapsible list of registered maps with refresh and load actions.
- `TokenLibrary` (`[TokenLibrary.tsx:TokenLibrary]`): CRUD UI for `token_profiles` and `aruco_defaults` registry table.
- `TokenPropertiesEditor` (`[TokenPropertiesEditor.tsx:TokenPropertiesEditor]`): Editor for token global defaults or map-specific overrides (type, name, color, profile, size, height, vision inspection, reset/delete).
- `HardwareAlignment` (`[HardwareAlignment.tsx:HardwareAlignment]`): Controls for projector 3D position overrides (`x`, `y`, `z`), 3D projective model toggle, and stereo vision parameters.
- `VisionControl` (`[VisionControl.tsx:VisionControl]`): Hand/ArUco masking, pointer offset, Fog of War, view rotation/zoom, debug overlay, and GM position controls.

## Invariants

- None.

## Side Effects

- `CalibrationWizard` sends `POST /input/action?action=...` and loads live MJPEG streams from `/video_feed` (`[CalibrationWizard.tsx:CalibrationWizard]`).
- `MapLibrary` fetches maps on mount via `getMaps`, calls `loadMap` on click, and invokes `window.alert` on load error (`[MapLibrary.tsx:MapLibrary]`).
- `TokenLibrary` and `TokenPropertiesEditor` invoke `window.confirm` before deleting profiles or global token definitions, and call `updateProfile`, `deleteProfile`, `updateToken`, `deleteToken`, `deleteTokenOverride`, and `injectAction` (`[TokenLibrary.tsx:TokenLibrary]`, `[TokenPropertiesEditor.tsx:TokenPropertiesEditor]`).
- `Dashboard`, `ConfigurationSidebar`, `SettingsModal`, `HardwareAlignment`, and `VisionControl` mutate backend state via `injectAction`, `interactMenu`, `saveGridConfig`, `setViewportConfig`, and `updateSystemConfig` (`[Dashboard.tsx:Dashboard]`, `[ConfigurationSidebar.tsx:ConfigurationSidebar]`, `[SettingsModal.tsx:SettingsModal]`, `[HardwareAlignment.tsx:HardwareAlignment]`, `[VisionControl.tsx:VisionControl]`).

## Verification

```bash
cd frontend && npm test && npm run build
```
