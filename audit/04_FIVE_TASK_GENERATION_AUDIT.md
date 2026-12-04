# 04 — Five-Task Generation Audit

## 1. Can the Current System Generate 5 Valid Track 1 Tasks?

**Verdict: NO.**

Under the official Track 1 rules (`Innodata AI Hackathon - Participant Submission Process and Guidelines.pdf`, pp. 1–2):
1. The factory must run on a local clone of **one** of the three approved repositories (`pallets/click`, `colinhacks/zod`, `open-source-parsers/jsoncpp`) at a real, recent, stable commit (`base_commit`).
2. It must produce **5 distinct, substantively different feature-development tasks** (or changes to existing behaviour) from that **same repository and same base commit**.
3. Bug-fix tasks are **out of scope**.
4. Simple rewording or renaming does not count as meaningful variation.

### Why the Current System Fails This Requirement
1. **No Approved Repository Integration**: `scripts/fetch_sample_repos.py` materializes 3 toy Python repos (`string_toolkit`, `math_stats_lib`, `config_validator`) with `0000...` placeholder SHAs.
2. **Toy Template Output**: `TemplateGenerator` (`mutationgate/generators/base.py`) ignores the repository's actual source code and emits 6 hardcoded toy functions (`add_validation`, `fix_bug`, `edge_case`, `refactor`, `write_tests`, `add_feature`) importing `from solution import <fn>`.
3. **Out-of-Scope Task Types**: `TaskPlanner.plan()` (`mutationgate/planner.py`) schedules `fix_bug`, `refactor`, and `write_tests` tasks alongside `add_feature`.
4. **No Multi-File Patch / Repo Test Integration**: Generated tasks do not produce `git diff` patches against real repo modules or integrate with the repo's existing `pytest` suite (`pass_to_pass.json`).

---

## 2. Recommended Target Repository: `pallets/click`

**Justification:**
- MutationGate's entire codebase, AST/regex tooling, `pytest` runner, and `Python 3.12` environment align natively with `pallets/click` (Python, `pip install -e .`, `pytest`).
- Choosing `colinhacks/zod` (TypeScript/pnpm/vitest) or `open-source-parsers/jsoncpp` (C++/CMake/ctest) would require rewriting the pipeline's parser, mutator, and test runner from scratch.

**Base Commit Requirement (Pending Local Clone & Verification):**
- Clone `https://github.com/pallets/click.git` locally, checkout a recent stable release tag (e.g., `8.1.7` or `8.1.8` — must verify exact tag and 40-char SHA via `git rev-parse HEAD`), run `pip install -e . && pytest`, and confirm 100% pass before generating any tasks.

---

## 3. Five Candidate Feature-Development Tasks for `pallets/click`

> **Important Audit Note:** These 5 candidate concepts are designed to target distinct `pallets/click` subsystems and behaviours. **Their novelty against upstream `pallets/click` at the chosen `base_commit` is UNVERIFIED until `pallets/click` is cloned and inspected at that exact commit.**

### Candidate 1: Mutually Exclusive Option Groups (`mutually_exclusive` / `OptionGroup` constraint)
- **Proposed Feature:** Add declarative support for mutually exclusive CLI options (e.g., `mutually_exclusive_group` or `conflicts_with=[...]` parameter on `click.Option` / `@click.option`), raising `click.UsageError` when conflicting options are both provided on the command line.
- **User Problem:** Click users currently must write manual validation callbacks or `ctx.fail()` logic inside command bodies to prevent two incompatible flags (e.g., `--json` and `--yaml`) from being passed together.
- **Expected Behaviour:** When two options marked as conflicting are both supplied (and not from default values), Click raises a `UsageError` naming both conflicting option flags before invoking the command callback. Help text optionally indicates the conflict group.
- **Why It Is New:** Native mutually exclusive option groups have historically been a third-party extension (`click-option-group`) rather than built-in `click.Option` behaviour (*must verify at chosen `base_commit`*).
- **Relevant Repository Modules:** `src/click/core.py` (`Option`, `Parameter`, `Command.parse_args`), `src/click/exceptions.py` (`UsageError`).
- **Expected Source Changes:** Extend `Option.__init__` with `conflicts_with: Sequence[str] | None = None`; validate parsed `ctx.params` and `ParameterSource` in `Command.parse_args()` / `Option.handle_parse_result()`.
- **Feature Test Strategy:** Use `click.testing.CliRunner` to test: (1) providing one option succeeds, (2) providing both conflicting options fails with non-zero exit code and clear `UsageError`, (3) default values do not falsely trigger conflict.
- **Regression Risk:** Low-to-medium; must ensure `ParameterSource.DEFAULT` does not trigger conflicts when only one option is explicitly passed on CLI.
- **Estimated Difficulty:** Medium.
- **Differentiation:** Modifies **argument-parsing cross-option validation rules** in `Command.parse_args` / `Option`.

### Candidate 2: Structured JSON Help / Schema Introspection (`--help-json` or `Command.to_info_dict()` extension)
- **Proposed Feature:** Add a built-in CLI flag or `Command` method extension that outputs a deterministic machine-readable JSON schema of a command, its subcommands, options, types, defaults, and required flags (e.g., `--help-format=json` or `format_help_json(ctx)`).
- **User Problem:** Tooling, AI agents, and shell integrations cannot reliably parse Click's human-formatted terminal help text to discover subcommands, option types, and defaults.
- **Expected Behaviour:** Invoking a command with the structured-help mechanism outputs valid JSON containing command `name`, `help`, `params` (name, opts, type, required, default, multiple), and nested `commands` without executing the command callback.
- **Why It Is New:** While `Command.to_info_dict(ctx)` exists in Click, there is no built-in CLI-facing JSON help output mode (*must verify at chosen `base_commit`*).
- **Relevant Repository Modules:** `src/click/core.py` (`Command`, `Group`, `Parameter`), `src/click/formatting.py`.
- **Expected Source Changes:** Add JSON serialization helper on `Command`/`Group` and an opt-in or built-in eager option/formatter hook.
- **Feature Test Strategy:** Test with `CliRunner` on single commands and nested `Group` hierarchies; parse `result.output` with `json.loads()` and assert schema fields, exit code `0`, and that command body was not executed.
- **Regression Risk:** Low; existing `--help` text formatting must remain byte-for-byte unchanged.
- **Estimated Difficulty:** Medium.
- **Differentiation:** Modifies **CLI introspection & formatting output**, not argument parsing or validation.

### Candidate 3: Environment Variable Prefix & Dotenv/Config File Fallback (`auto_envvar_prefix` + `default_map` loader)
- **Proposed Feature:** Add a `Command` / `Context` capability to load `default_map` entries from a structured JSON/TOML config file path (or `envvar_file`) with defined precedence: `CLI flag > envvar > config file default_map > param default`.
- **User Problem:** Click supports `default_map` in `Context`, but users must manually parse config files and merge them before `cli()` runs, often breaking precedence or nested subcommand mapping.
- **Expected Behaviour:** Providing a config file path (e.g., via `Context(default_map_file=...)` or `config_file` option) populates nested command defaults from JSON/TOML, while explicit CLI args and envvars still override them. Invalid/malformed config raises `ClickException` / `BadParameter`.
- **Why It Is New:** Click core does not ship a built-in config-file-to-`default_map` loader with precedence rules (*must verify at chosen `base_commit`*).
- **Relevant Repository Modules:** `src/click/core.py` (`Context`, `Command.make_context`, `Parameter.get_default`).
- **Expected Source Changes:** Add config loader utility and precedence integration in `Context.__init__` / `Command.make_context`.
- **Feature Test Strategy:** Use `CliRunner().isolated_filesystem()` to create temp JSON/TOML config files, verify nested subcommand defaults apply, CLI overrides config, envvar overrides config, and malformed config raises clean Click error.
- **Regression Risk:** Medium; `Context.lookup_default` and `ParameterSource` tracking must remain accurate for existing `default_map` tests.
- **Estimated Difficulty:** Medium-Hard.
- **Differentiation:** Modifies **Context configuration lifecycle & parameter-source precedence**.

### Candidate 4: Custom ParamType for Duration / Human-Readable Byte Sizes (`click.Duration` or `click.ByteSize`)
- **Proposed Feature:** Add a new built-in `ParamType` (e.g., `click.ByteSize` parsing `"10MB"`, `"1.5GiB"`, `"512B"` into integer bytes, or `click.Duration` parsing `"5m30s"`, `"2h"` into `datetime.timedelta` / seconds).
- **User Problem:** CLI developers repeatedly re-implement unit parsing for timeouts or size limits using custom `ParamType` subclasses with inconsistent error messages.
- **Expected Behaviour:** `click.ByteSize()` (or `click.Duration()`) converts valid unit strings (case-insensitive, SI & IEC or time units) to exact numeric/`timedelta` values, passes through already-typed values, and calls `self.fail(...)` with a descriptive `BadParameter` message on negative/malformed inputs.
- **Why It Is New:** `src/click/types.py` currently includes `STRING`, `INT`, `FLOAT`, `BOOL`, `UUID`, `DateTime`, `Path`, `File`, `Choice`, `IntRange`, `FloatRange`, `Tuple`, but not `ByteSize` or `Duration` (*must verify at chosen `base_commit`*).
- **Relevant Repository Modules:** `src/click/types.py`, `src/click/__init__.py` (public exports).
- **Expected Source Changes:** Implement `ByteSizeParamType(ParamType)` in `src/click/types.py`, export `ByteSize` in `src/click/__init__.py`.
- **Feature Test Strategy:** Unit-test `convert()` directly and via `@click.option("--limit", type=click.ByteSize())` with `CliRunner`; verify SI (`KB=1000`) vs IEC (`KiB=1024`), whitespace handling, invalid units, negative numbers, and `ParamType.name` in `--help`.
- **Regression Risk:** Very low; purely additive `ParamType` class and export.
- **Estimated Difficulty:** Easy-Medium.
- **Differentiation:** Modifies **`ParamType` value conversion & type system**.

### Candidate 5: Command Execution Hooks (`before_invoke` / `after_invoke` or Dry-Run / Audit Context Mode)
- **Proposed Feature:** Add `Group` / `Command` lifecycle hook support or a `Context` `dry_run` / `result_callback` enhancement that allows a parent `Group` to intercept subcommand invocation with structured `Command` + `params` metadata before execution (e.g., `pre_invoke` hook that can inspect or abort execution cleanly).
- **User Problem:** `Group.result_callback` only runs *after* a subcommand executes; there is no clean built-in hook to run pre-execution policy checks, logging, or timing across all subcommands of a `Group`.
- **Expected Behaviour:** Registering a `@group.pre_invoke()` callback invokes it with `(ctx, command_name, params)` immediately before the target subcommand callback runs; if it raises `click.Abort` or `click.ClickException`, the subcommand is not executed.
- **Why It Is New:** Click has `result_callback` (post-invocation) but no `pre_invoke` hook on `Group` (*must verify at chosen `base_commit`*).
- **Relevant Repository Modules:** `src/click/core.py` (`Group`, `Group.invoke`).
- **Expected Source Changes:** Add `_pre_invoke_callbacks` / `pre_invoke()` decorator to `Group` and invoke registered hooks in `Group.invoke()` prior to `sub_ctx.command.invoke(sub_ctx)`.
- **Feature Test Strategy:** Test with nested `Group` + subcommands using `CliRunner`: verify execution order (`pre_invoke` -> subcommand -> `result_callback`), verify parameter visibility, and verify aborting in `pre_invoke` prevents subcommand side effects.
- **Regression Risk:** Medium; must preserve exact `Group.invoke` behaviour and `chain=True` multi-command semantics when no `pre_invoke` is registered.
- **Estimated Difficulty:** Medium.
- **Differentiation:** Modifies **command dispatch & execution lifecycle hooks**.

---

## 4. Variation Summary Across the 5 Candidates

| Task | Subsystem | Behavioural Change | User-Facing Surface |
| :--- | :--- | :--- | :--- |
| 1. Mutually Exclusive Options | `Option` / `Command.parse_args` | Cross-option conflict enforcement | `conflicts_with` param + `UsageError` |
| 2. Structured JSON Help | `Command` / `formatting.py` | Machine-readable CLI schema output | JSON help output |
| 3. Config `default_map` Loader | `Context` / `make_context` | Config-file defaults + precedence | `default_map_file` / config loading |
| 4. `ByteSize` ParamType | `types.py` / `__init__.py` | Unit-string parsing to integer bytes | `click.ByteSize` type |
| 5. `Group.pre_invoke` Hook | `Group.invoke` | Pre-execution interception & abort | `@group.pre_invoke()` decorator |

All 5 tasks are **new feature-development tasks** (zero bug fixes), operate on **distinct subsystems and rules**, and start from the **same unmodified `pallets/click` base commit**.
