# MutationGate — Technical Overview (Track 1: Coding Task Factory)

**Team:** ProofForge  
**Competition:** Innodata AI Hackathon 2026 — Track 1: Coding Task Factory  
**Target Repository:** `pallets/click` (`8.5.1`), `base_commit`: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`  

---

## 1. Design Decisions & Architecture
- **Repository-Grounded Generation (`mutationgate/ingestion.py`, `planner.py`, `generators/repo_factory.py`):** Operates on isolated temporary copies of `repos/click` without modifying the canonical checkout. Uses Python `ast.parse()` for symbol/signature indexing, enforces `APPROVED_TRACK1_REPOS` + clean `git status`, excludes `fix_bug` tasks in `track1_mode=True`, and checks upstream novelty before generating `git diff` patches and `click.testing.CliRunner` feature tests.
- **Harbor 0.25.0 Compliance (`mutationgate/harbor_exporter.py`):** Emits official `schema_version = "1.4"` directory packages (`instruction.md`, `task.toml`, `environment/Dockerfile`, `solution/fix.patch`, `solution/solve.sh`, `tests/test.sh`, `tests/run_eval.py`, `tests/fail_to_pass.json`, `tests/pass_to_pass.json`).
- **Adaptive Triad Quality Gate (`mutationgate/mutation.py`, `oracleshield.py`, `agent_probe.py`):** Complements (never replaces) Harbor validation with:
  1. **Repo-Aware Mutation Diagnostics:** Mutates added lines from `fix.patch` in an isolated repo copy to verify feature tests detect broken implementations.
  2. **OracleShield:** AST/regex anti-cheat checks calibrated for Click `CliRunner` & `@click.group()` test helpers.
  3. **AgentProbe:** Explicitly separates `naive_baseline_stub`, `reference_solution_sanity_check_not_live_llm`, and live `llm` evaluation.

## 2. Models, Tools & Reused Components
- **Upstream Repository:** `pallets/click` (`8.5.1`, BSD-3-Clause, `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).
- **Frameworks & CLI Tools:** Python `3.12.10`, Harbor `0.25.0`, Docker Desktop `28.2.2` (Linux engine), FastAPI `0.165.1`, Uvicorn `0.55.0`, Pydantic `2.14.4`, Pytest `9.2.0`, GitPython `3.2.1`, Matplotlib `3.11.2`.
- **LLM Usage:** Deterministic repo-grounded blueprint synthesis was used for the 5 reproducible Click 8.5.1 tasks (`live_llm_status = "not_run_no_api_key"` in `AgentProbe`); optional `LLMGenerator` supports OpenAI-compatible endpoints via `OPENAI_API_KEY` / `MUTATIONGATE_LLM_API_KEY`.

## 3. Task Variation Strategy (5 Substantively Different Click Features)
1. `track1_types_new_param_type_42`: `click.ByteSize` (`src/click/types.py`, `__init__.py`) — SI/IEC unit string parsing.
2. `track1_core_cli_option_rule_143`: `Option(conflicts_with=...)` (`src/click/core.py`) — Parse-time mutually exclusive option enforcement.
3. `track1_core_group_hook_244`: `Group.pre_invoke()` (`src/click/core.py`) — Pre-execution group dispatch lifecycle hook.
4. `track1_decorators_help_introspection_345`: `click.help_json_option` (`src/click/decorators.py`, `__init__.py`) — Eager JSON CLI schema output wrapping `ctx.to_info_dict()`.
5. `track1_core_context_lifecycle_446`: `Context(default_map_file=...)` (`src/click/core.py`) — JSON/TOML config-file defaults with `CLI > envvar > config > default` precedence.

## 4. Known Limitations
- Windows subprocess `MutationRunner` lacks POSIX `RLIMIT_AS`/`RLIMIT_CPU`; full container isolation is provided by Harbor Docker runs.
- Live LLM `AgentProbe` requires an API key in environment variables (`not_run_no_api_key` when offline).
- `harbor lint` reports `[shared-verifier]` notice because `shared` mode is used so `/tests/run_eval.py` evaluates `/app` edits directly.
