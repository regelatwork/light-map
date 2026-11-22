# Source Root (`src`)

Python source root for the `light_map` distribution (`[tool.setuptools.packages.find] where = ["src"]`) and standalone PyInstaller entry wrapper.

## Interface

- `[light_map_entry.py]`: Top-level script entry point that imports and invokes `light_map.__main__:main` when executed as `__main__` (used for standalone executable builds).
- `[__init__.py]`: Empty package marker.

### Subpackages

| Subpackage | Contract | Summary |
| --- | --- | --- |
| `light_map` | [./light_map/README.md](./light_map/README.md) | Core Light Map AR tabletop application package and all domain subpackages. |

## Invariants

- None.

## Side Effects

- `[light_map_entry.py]`: Invokes `light_map.__main__:main` when run as a script.

## Verification

```bash
pytest
```
