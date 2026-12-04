# Feature Request: Add `click.ByteSize` Parameter Type

## Problem
Click provides built-in `ParamType` classes for integers, floats, ranges, dates, UUIDs, and paths, but lacks a built-in parameter type for parsing human-readable byte sizes (such as `"10MB"`, `"1.5GiB"`, or `"512B"`).

## Requirements
1. Implement `ByteSize(ParamType)` in `click.types` with `name = "bytesize"` and re-export `ByteSize` in `click.__init__`.
2. `ByteSize` must support instantiation as `click.ByteSize()` (matching `click.IntRange()` / `click.DateTime()` style).
3. `ByteSize.convert(value, param, ctx)` must:
   - Accept non-negative `int` values (excluding `bool`) and return them unchanged.
   - Reject `bool` values and negative numbers with `self.fail(...)`.
   - Parse string values (case-insensitive, allowing optional whitespace between the number and unit) supporting:
     - Plain byte integers or `"B"` (e.g., `"512"`, `"512B"`).
     - SI decimal units (`KB` = 1000, `MB` = 1000**2, `GB` = 1000**3, `TB` = 1000**4, `PB` = 1000**5).
     - IEC binary units (`KiB` = 1024, `MiB` = 1024**2, `GiB` = 1024**3, `TiB` = 1024**4, `PiB` = 1024**5).
   - Support decimal numbers with units (e.g., `"1.5KiB"` -> `1536`, `"2.5KB"` -> `2500`), returning an `int`.
   - Raise `BadParameter` via `self.fail(...)` on empty strings, unknown units, negative values, or malformed inputs.
