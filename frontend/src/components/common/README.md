# common

Generic metadata-driven configuration input components backed by generated backend schema definitions.

## Interface

- `ConfigNumberInput<T>` (`[ConfigInputs.tsx:ConfigNumberInput]`): Generic numeric input bound to a `FieldMetadata` entry (`title`, `description`, `min`, `max`, `step`, `default`).
- `ConfigCheckbox<T>` (`[ConfigInputs.tsx:ConfigCheckbox]`): Generic boolean toggle switch bound to a `FieldMetadata` entry.
- `ConfigSelect<T>` (`[ConfigInputs.tsx:ConfigSelect]`): Generic dropdown select bound to `FieldMetadata.options`.
- `GlobalConfigNumber` (`[ConfigInputs.tsx:GlobalConfigNumber]`): `ConfigNumberInput` pre-bound to `GLOBALCONFIG_METADATA`.
- `GlobalConfigCheckbox` (`[ConfigInputs.tsx:GlobalConfigCheckbox]`): `ConfigCheckbox` pre-bound to `GLOBALCONFIG_METADATA`.
- `GlobalConfigSelect` (`[ConfigInputs.tsx:GlobalConfigSelect]`): `ConfigSelect` pre-bound to `GLOBALCONFIG_METADATA`.

## Invariants

- All inputs resolve display labels, constraints, and fallback values from the `metadata` map (`GLOBALCONFIG_METADATA` for `GlobalConfig*` wrappers) (`[ConfigInputs.tsx:ConfigNumberInput]`, `[ConfigInputs.tsx:ConfigCheckbox]`, `[ConfigInputs.tsx:ConfigSelect]`).
- `ConfigNumberInput` parses changes via `parseFloat` and infers step `'0.1'` when `meta.step` is omitted and `meta.min` is non-integer, otherwise `'1'` (`[ConfigInputs.tsx:ConfigNumberInput]`).

## Side Effects

- None

## Verification

```bash
cd frontend && npm test && npm run build
```
