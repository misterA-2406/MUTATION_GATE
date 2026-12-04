# Gate 5 — Triad Quality Gate Upgrade Report

**Date:** December 4, 2026  
**Artifact Directory:** `artifacts/triad/` (`summary.json` + 5 per-task JSONs)  
**Status:** **COMPLETE — 5/5 CLICK TASKS ACCEPTED BY TRIAD + HARBOR**

---

## 1. Triad Signal Upgrades

1. **Signal 1 — Repo-Aware Mutation Diagnostics (`mutationgate/mutation.py`):**
   - Added `MutationRunner.run_repo_patch_mutation()` to apply `fix.patch` in an isolated copy of `repos/click`, mutate added lines in the patched Click source files, and run each task's `test_feature_*.py` in `scrubbed_env`.
2. **Signal 2 — OracleShield Calibration (`mutationgate/oracleshield.py`):**
   - Updated `check_suspicious_behavior()` to scope pass-only body checks to `def test_*` functions via AST, preventing false positives on legitimate `@click.group() def cli(): pass` helpers while preserving anti-cheat detection on empty/pass-only tests.
3. **Signal 3 — Honest AgentProbe Telemetry (`mutationgate/agent_probe.py`):**
   - Explicitly labeled `telemetry_mode` (`naive_baseline_stub` vs. `reference_solution_sanity_check_not_live_llm`).
   - Added explicit `live_llm=False` / `pass_fail="error"` when `runner_name="llm"` is invoked without an API key, never faking a live agent pass.

---

## 2. Triad Evaluation Results Across All 5 Click Tasks (`artifacts/triad/summary.json`)

| Task ID | Harbor NOP / Oracle | Mutation Score | Killed / Executed | OracleShield Hard Fails | Naive Baseline | Live LLM | Triad Verdict |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `track1_core_cli_option_rule_143` | `0.0` / `1.0` | `1.000` | `1 / 1` | None | `fail` | `not_run_no_api_key` | **ACCEPTED** |
| `track1_core_context_lifecycle_446` | `0.0` / `1.0` | `1.000` | `3 / 3` | None | `fail` | `not_run_no_api_key` | **ACCEPTED** |
| `track1_core_group_hook_244` | `0.0` / `1.0` | `0.667` | `6 / 9` | None | `fail` | `not_run_no_api_key` | **ACCEPTED** |
| `track1_decorators_help_introspection_345` | `0.0` / `1.0` | `0.500` | `4 / 8` | None | `fail` | `not_run_no_api_key` | **ACCEPTED** |
| `track1_types_new_param_type_42` | `0.0` / `1.0` | `0.417` | `5 / 12` | None | `fail` | `not_run_no_api_key` | **ACCEPTED** |

---

## 3. Limitations & Transparency Notes
- Live LLM coding-agent evaluation was not executed in Gate 5 (`live_llm_status = "not_run_no_api_key"`); `naive_baseline` and Harbor `nop`/`oracle` provide the verified empirical bounds.
- `run_repo_patch_mutation()` mutates added lines in `fix.patch` using `max_mutants=12` for bounded execution time.
