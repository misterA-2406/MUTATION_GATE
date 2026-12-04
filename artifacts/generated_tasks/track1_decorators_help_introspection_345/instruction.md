# Feature Request: Structured JSON Help Decorator (`click.help_json_option`)

## Problem
Click provides `ctx.to_info_dict()` programmatically, but lacks a built-in eager CLI option decorator (analogous to `click.help_option`) to emit a command's structured JSON schema directly to stdout and exit.

## Requirements
1. Implement `help_json_option(*param_decls, **kwargs)` in `click.decorators` and re-export it in `click.__init__`.
2. Default `param_decls` to `("--help-json",)` with `is_flag=True`, `expose_value=False`, `is_eager=True`.
3. When triggered (and `not ctx.resilient_parsing`), serialize `ctx.to_info_dict()` to JSON (`json.dumps(..., default=str, indent=2)`), echo it to stdout, and call `ctx.exit()` without running the command callback.
4. Preserve Click's lightweight top-level import constraints (`json` must be imported lazily inside the option callback, not at module top-level).
