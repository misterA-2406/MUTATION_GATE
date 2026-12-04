# 03 — Codebase Architecture Audit

**Scope:** Complete source-code inspection of `mutationgate/`, `scripts/`, `schemas/`, `bench/`, `artifacts/`, and `Dockerfile` without relying on README claims.

---

## 1. Actual Execution Flow (Input to Output)

Currently, MutationGate has **two disconnected execution paths**:

### Path A: Interactive Web Workbench (`mutationgate/api.py` + `mutationgate/workbench_ui.py`)
1. **Ingest (`POST /api/ingest`)**: Calls `RepositoryIngestor.ingest_repository()` on a local path, `https://` git URL, or preset (`preset_calculator`, `preset_package`), then `extract_candidate_tasks()`.
2. **Manual/Sample Studio**: The UI (`workbench_ui.py`) does **not** automatically invoke `TaskPlanner` or `TaskGenerator` on the ingested repo to produce Harbor packages. Instead, `loadSampleTask()` populates a hardcoded `calc_stats` Python snippet, or the user manually edits `solutionCode` and `testCode` in textareas.
3. **Evaluate (`POST /api/quality-gate/evaluate`)**: Runs `QualityGate.evaluate()` -> Pre-Flight -> `MutationRunner` -> `OracleShield` -> `AgentProbe`.
4. **Export (`downloadHarbor`)**: Downloads a custom `harbor-task-v1` JSON file (`harbor_task_<id>.json`) if `decision == "ACCEPTED"`.

### Path B: Offline Benchmark Scripts (`scripts/run_all.py`)
1. `scripts/fetch_sample_repos.py` (`ensure_sample_repos`) writes 3 toy Python repos (`string_toolkit`, `math_stats_lib`, `config_validator`) to `sample_repos/`.
2. `mutationgate/bench/redteam.py` runs 30 synthetic cases from `bench/redteam_cases/cases.json` through `QualityGate`.
3. `mutationgate/bench/variation.py` runs `RepositoryIngestor -> TaskPlanner -> TemplateGenerator -> QualityGate` on the 3 toy repos (4 tasks each = 12 tasks).
4. `mutationgate/bench/repeatability.py` runs `TaskPlanner -> TemplateGenerator -> QualityGate` twice with `seed=42` and once with `seed=99` on `preset_calculator`.
5. `mutationgate/calibration.py` runs `CalibrationPool.get_expanded_pool(min_tasks=20)` through `MutationRunner` and `AgentProbe` (`template-only` and `naive_baseline`).

---

## 2. Module-by-Module Technical Findings

### 2.1 `mutationgate/ingestion.py` (`RepositoryIngestor`)
- **Language Lock-in**: Hardcoded to Python (`repo_path.rglob("*.py")`, `language="python"`). Cannot ingest TypeScript (`colinhacks/zod`) or C++ (`open-source-parsers/jsoncpp`).
- **Docstring vs. Implementation Mismatch**: `_extract_code_structure()` (lines 187–237) states *"Extract modules, functions, and classes from Python files using AST"*, but actually uses regex (`re.findall(r'^def\s+...')`, `re.findall(r'^\s{4}def\s+...')`, `re.findall(r'^class\s+...')`). Decorated functions, multi-line signatures, nested classes, or 2-space indented methods are misparsed or missed.
- **Dead Placeholder Code**: `extract_candidate_tasks()` Strategy 2 (lines 307–312) is a no-op loop containing `pass`.
- **Missing Claimed Feature**: Historical claims of **ZIP ingestion** and **ZIP Slip protection** are absent — there is zero `zipfile` usage anywhere in `mutationgate/`.
- **Security Controls Present**: `_clone_repository()` (lines 87–115) enforces `https://` scheme and a 50 MB post-clone size cap.

### 2.2 `mutationgate/planner.py` (`TaskPlanner`)
- **Out-of-Scope Task Types**: `TASK_TYPES` (lines 16–23) includes `"fix_bug"`, `"refactor"`, and `"write_tests"`. Track 1 explicitly prohibits bug-fix tasks (`Bug-fix tasks are out of scope`) and requires **new feature-development tasks or changes to existing behaviour**.
- **Shallow Symbol Ranking**: Ranks symbols only by whether a matching `test_<stem>.py` exists and whether `is_method` is False. Does not inspect call graphs, CLI commands, or existing feature coverage.

### 2.3 `mutationgate/generators/base.py` (`TemplateGenerator`, `LLMGenerator`)
- **Synthetic Disconnected Templates**: `TemplateGenerator.generate()` (lines 58–197) ignores the actual body of the target function/file in `repo_ctx`. It emits standalone `solution.py` snippets (e.g., `if value is None or value < 0: raise ValueError(...)`, `return a + b`) that import `from solution import <fn>` instead of modifying the actual repository.
- **LLM Fallback**: `LLMGenerator.generate()` (lines 225–243) checks `MUTATIONGATE_LLM_API_KEY` or `OPENAI_API_KEY`; if absent, it silently delegates to `TemplateGenerator`.

### 2.4 `mutationgate/specification.py` & `mutationgate/reference_solution.py` & `mutationgate/test_factory.py`
- **Legacy vs. Phase 2 Split**: `TaskSpecBuilder`, `ReferenceSolutionGenerator`, and `TestFactory` are older rule-based/template classes used in early unit tests (`test_b_m2.py`–`test_b_m4.py`) and imported by `api.py` (lines 23–25), though `api.py` does not even expose endpoints calling `TaskSpecBuilder`, `ReferenceSolutionGenerator`, or `TestFactory`! They are effectively **unused in the active API/benchmark flow**.
- **Full-File Overwrite Instead of Patches**: `SandboxExecutor.run_in_sandbox()` writes `solution_files` directly over files rather than applying/validating `git diff` patches.

### 2.5 `mutationgate/mutation.py` (`MutationRunner`)
- **Functional & Well-Structured**: Implements bounded mutation testing (`max_mutants=200`), 3 regex-based mutant operators (`_apply_arithmetic_mutant`, `_apply_conditional_mutant`, `_apply_return_value_mutant`), AST-dump deduplication (`_ast_signature`), equivalent-suspect tracking, and `adjusted_mutation_score`.
- **Single-File Assumption**: `_run_mutant_subprocess()` (lines 188–213) writes `reference_code` to `{module_name}.py` and `solution.py` in a temp dir and runs `pytest test_runner.py`. It cannot mutate a multi-file installed package like `pallets/click` in-place unless adapted to a repo working copy.
- **Regex Operators**: Operators are line-based regexes, which can occasionally mutate string literals or comments inline.

### 2.6 `mutationgate/oracleshield.py` (`OracleShield`)
- **Functional Static Checks**: 5 checks (`HARDCODED_EXPECTED`, `MONKEYPATCHING`, `SKIPPED_ASSERTIONS`, `SUSPICIOUS_BEHAVIOR`, `CONTRADICTIONS`) with AST line/node reporting.
- **False-Positive Risk on Real Repo Tests**: `check_hardcoded_expected_values()` flags patterns like `assert result == 42` or `assert out == "ok"` (lines 81–88). In real `pallets/click` CLI tests (e.g., `result = runner.invoke(cli, ...); assert result.output == "..."`), legitimate assertions on CLI output strings or exit codes would be flagged unless scoped carefully.
- **Noisy Heuristic**: `check_contradictions()` flags any vocabulary difference between `acceptance_criteria` and `requirements` as `keyword_mismatch` (`status="fail"`), which `quality_gate.py` has to downgrade to `FLAGGED` (`DT_FLAGGED_ORACLE_WARNING`).

### 2.7 `mutationgate/agent_probe.py` (`AgentProbe`)
- **Misleading Default Behaviour**: With default `runner_name="template-only"`, `_execute_agent_probe()` (lines 104–120) **copies `solution_code` (the reference solution) into `solution.py` and runs `pytest test_solution.py`**. It does **not** invoke an AI coding agent!
- **Estimated Tokens**: `token_info` (lines 163–171) is fabricated from `len(solution_code) + len(test_code) // 4`, marked `token_info_estimated = True`.
- **Consequence**: `AgentProbe` currently only proves that the reference solution passes its own tests in a temp dir — it does not measure real AI agent solvability or task difficulty.

### 2.8 `mutationgate/quality_gate.py` (`QualityGate`, `QualityGateResult`)
- **Strong Decision Table & Pre-Flight**: `_run_preflight()` checks `FAIL->PASS` (starter fails, reference passes), 3x flakiness, and basic solution-leakage. Decision table cleanly separates `ACCEPTED`, `FLAGGED`, and `REJECTED`.
- **Non-Compliant Export**: `to_harbor_task()` / `export_harbor_task()` (lines 158–241) exports `harbor-task-v1` JSON, **not** Harbor 0.25.x directory packages.

### 2.9 `mutationgate/sandbox.py`
- **Good Subprocess Hygiene**: `scrubbed_env()` strips sensitive env vars (`KEY`, `TOKEN`, `SECRET`, `PASSWORD`, etc.). `run_sandboxed_command()` enforces timeouts and kills process trees (`taskkill /F /T` on Windows, `os.killpg` on POSIX).
- **Platform Limitation**: `RLIMIT_CPU` and `RLIMIT_AS` are POSIX-only; on Windows, memory/CPU limits are not enforced, and network access is not blocked by subprocesses (only Docker provides full isolation).

### 2.10 `mutationgate/api.py`
- **In-Memory Volatile State**: `EVALUATION_HISTORY` and `INGESTED_REPOS` (lines 74–75) are plain Python dicts lost on server restart.
- **Hardcoded Healthcheck**: `GET /api/health` (lines 89–100) returns static `True` for all 10 milestones regardless of actual environment state (e.g., Docker/Harbor availability).

---

## 3. Summary of Critical Code-Quality & Architecture Gaps

| Category | Finding | Impact |
| :--- | :--- | :--- |
| **Harbor Format** | Exports `harbor-task-v1` JSON instead of Harbor 0.25.x directory package | **Critical Blocker** — Harbor CLI cannot run exported tasks |
| **Repo Grounding** | `TemplateGenerator` produces toy `solution.py` instead of `git diff` patches on real repo | **Critical Blocker** — Tasks are not real feature tasks on an approved repo |
| **Agent Probe** | Default runner tests the reference solution against itself | **High** — Misleading telemetry; does not test actual agent solvability |
| **Task Scope** | `TaskPlanner` includes `fix_bug`, `refactor`, `write_tests` | **Critical Blocker** — Bug-fix tasks are explicitly prohibited in Track 1 |
| **Unused Imports/Code** | `api.py` imports unused `TaskSpecBuilder`, `ReferenceSolutionGenerator`, `TestFactory`; `ingestion.py` has dead `pass` loop | **Low/Medium** — Technical debt and misleading architecture |
| **Test Suite Status** | Earlier docs claim `68/68` passing, but live `pytest` run observed at least 1 failure (`F`) in progress | **Medium** — Historical pass claim is stale; must inspect and fix |
