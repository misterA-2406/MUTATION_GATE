# Feature Request: `Group.pre_invoke()` Pre-Execution Lifecycle Hook

## Problem
`click.Group` provides `result_callback()` to run logic *after* a subcommand finishes, but has no built-in hook to intercept or validate subcommand execution *before* the subcommand callback runs.

## Requirements
1. Add `Group.pre_invoke()` as a decorator method on `click.Group` (registering one or more pre-invocation hooks).
2. Each registered hook receives `(ctx, cmd_name, params)` where `ctx` is the group's `Context`, `cmd_name` is the resolved subcommand name, and `params` is the subcommand's parsed `sub_ctx.params` mapping.
3. Execute registered `pre_invoke` hooks in registration order immediately before invoking the resolved subcommand (`sub_ctx.command.invoke(sub_ctx)`), for both standard and `chain=True` groups.
4. If a `pre_invoke` hook raises `click.Abort` or `click.ClickException`, the subcommand callback must not be executed.
