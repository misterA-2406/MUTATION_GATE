# Feature Request: Mutually Exclusive CLI Options (`conflicts_with`)

## Problem
Click options currently have no built-in declarative mechanism to mark two or more options as mutually exclusive. Developers must write manual validation inside command callbacks.

## Requirements
1. Add an optional `conflicts_with: Sequence[str] | None = None` parameter to `click.Option` (and `@click.option(..., conflicts_with=...)` via `**attrs`).
2. Store normalized conflicting option parameter names on `Option.conflicts_with` (a tuple of strings, empty tuple by default).
3. During `Command.parse_args(ctx, args)`, after all parameters have been processed:
   - Check each `Option` that declares `conflicts_with`.
   - Consider an option active if its `ParameterSource` in `ctx` is neither `None` nor `ParameterSource.DEFAULT`.
   - If both an option and any option named in its `conflicts_with` are active, raise `UsageError` (via `ctx.fail(...)` or `raise UsageError(..., ctx=ctx)`) naming both conflicting options.
4. Default values (`ParameterSource.DEFAULT`) must not trigger false conflicts when only one option is explicitly supplied.
