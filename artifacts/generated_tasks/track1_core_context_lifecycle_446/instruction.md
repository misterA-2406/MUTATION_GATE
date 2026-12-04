# Feature Request: Config File Loading via `Context(default_map_file=...)`

## Problem
`click.Context` supports an in-memory `default_map` dictionary, but users must manually read and parse JSON or TOML config files before invoking Click.

## Requirements
1. Add `default_map_file: str | os.PathLike[str] | None = None` to `Context.__init__`.
2. When `default_map_file` is provided (and `default_map` is `None`), load the file lazily using `json` (for `.json`) or `tomllib` (for `.toml`).
3. Raise `ClickException` if the file does not exist, has an unsupported extension, fails to parse, or does not decode to a JSON/TOML mapping (`dict`).
4. Preserve Click's standard parameter precedence (`CLI flag > envvar > default_map_file > param default`) and nested subcommand lookup.
5. Lazy-import `json` and `tomllib` inside the loader so `test_light_imports` continues to pass.
