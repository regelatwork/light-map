# components

Frontend UI components organized by role into generic schema-driven inputs, interactive SVG canvas layers, and GM dashboard panels/modals.

## Subpackages

| Subpackage | Interface Summary |
| --- | --- |
| [common](./common/README.md) | `ConfigNumberInput`, `ConfigCheckbox`, `ConfigSelect`, and `GlobalConfig*` metadata-driven inputs. |
| [layers](./layers/README.md) | `SchematicCanvas` and all world/screen-space SVG layers (`MapLayer`, `FowLayer`, `TacticalCoverLayer`, `DoorLayer`, `TokenLayer`, `GridLayer`, `ViewportEditLayer`, `HandMaskLayer`, `CursorLayer`). |
| [panels](./panels/README.md) | GM `Dashboard`, `ConfigurationSidebar`, `CalibrationWizard`, `SettingsModal`, `MapLibrary`, `TokenLibrary`, `TokenPropertiesEditor`, `HardwareAlignment`, and `VisionControl`. |

## Verification

```bash
cd frontend && npm test && npm run build
```
