# MutationGate — Implementation Baseline (Gate 0)

**Date:** December 4, 2026  
**Team:** ProofForge  
**Target Track:** Innodata AI Hackathon 2026 — Track 1: Coding Task Factory  
**Authority:** `Innodata AI Hackathon - Participant Submission Process and Guidelines.pdf`  

---

## 1. Verified Current Architecture

MutationGate currently implements an offline/local Python task evaluation workbench with two disconnected paths:
1. **Interactive Web Workbench (`mutationgate/api.py` + `mutationgate/workbench_ui.py`):**
   - `POST /api/ingest` (`RepositoryIngestor`) ingests local paths, `https://` Git repos, or presets (`preset_calculator`, `preset_package`).
   - `workbench_ui.py` populates a hardcoded `calc_stats` sample via `loadSampleTask()` (or manual edits).
   - `POST /api/quality-gate/evaluate` runs `QualityGate.evaluate()` (Pre-Flight -> `MutationRunner` -> `OracleShield` -> `AgentProbe`) and exports a custom `harbor-task-v1` JSON (`schemas/harbor_task_v1.schema.json`).
2. **Offline Benchmark Scripts (`scripts/run_all.py`):**
   - Materializes 3 toy Python repos (`sample_repos/string_toolkit`, `math_stats_lib`, `config_validator`) via `scripts/fetch_sample_repos.py`.
   - Runs `bench/redteam.py` (30 synthetic cases), `bench/variation.py` (12 tasks across 3 toy repos), `bench/repeatability.py` (seeded determinism on `preset_calculator`), and `calibration.py` (`n=20` synthetic pool x 2 runners).

---

## 2. Existing Working Features vs. Broken / Incomplete Features

### Working Features (Verified in Code)
- **Triad Decision Engine (`mutationgate/quality_gate.py`):** Deterministic `PreFlight` (`FAIL->PASS`, 3x flakiness, AST/string leak check), decision table (`ACCEPTED`, `FLAGGED`, `REJECTED`), and SHA-256 `evidence_package` generation.
- **Bounded Mutation Diagnostics (`mutationgate/mutation.py`):** Arithmetic, conditional, and return-value mutation operators, AST-dump deduplication, equivalent-suspect tracking, and `adjusted_mutation_score`.
- **OracleShield (`mutationgate/oracleshield.py`):** 5 static anti-cheat/contradiction checks with AST line/node findings.
- **Subprocess Sandbox (`mutationgate/sandbox.py`):** `scrubbed_env()` strips sensitive keys/tokens; `run_sandboxed_command()` enforces timeouts and kills process trees cross-platform.
- **Calibration & Red-Team Harnesses (`mutationgate/calibration.py`, `mutationgate/bench/redteam.py`):** Statistical honesty guardrails (explicit `pearson_valid`, CI, limitations) and 30-case confusion matrix.

### Broken, Incomplete, or Non-Compliant Features
- **Harbor 0.25.x Export (FAIL):** `QualityGateResult.to_harbor_task()` emits a custom single-file `harbor-task-v1` JSON instead of the Harbor 0.25.x directory package (`instruction.md`, `task.toml`, `environment/Dockerfile`, `solution/`, `tests/` with `fail_to_pass.json` & `pass_to_pass.json`).
- **Approved Repository Integration (FAIL):** None of `pallets/click`, `colinhacks/zod`, or `open-source-parsers/jsoncpp` is cloned, pinned, or baseline-tested.
- **Task Generation (`mutationgate/generators/base.py`, `mutationgate/planner.py`):** `TemplateGenerator` outputs synthetic `solution.py` snippets unrelated to the ingested repo; `TaskPlanner` includes prohibited `fix_bug` tasks.
- **AST Indexing (`mutationgate/ingestion.py`):** `_extract_code_structure()` docstring claims AST parsing, but uses `re.findall`. Strategy 2 in `extract_candidate_tasks()` is a dead `pass` loop. Claimed ZIP ingestion / ZIP Slip protection does not exist in code.
- **AgentProbe (`mutationgate/agent_probe.py`):** Default `runner_name="template-only"` copies `solution_code` (reference solution) into `solution.py` and estimates tokens from character counts.
- **Unused Legacy Imports (`mutationgate/api.py`):** Imports `TaskSpecBuilder`, `ReferenceSolutionGenerator`, and `TestFactory` without exposing endpoints for them.

---

## 3. Environment Status (Updated After Gate 1)

| Component | Observed State | Status |
| :--- | :--- | :--- |
| **Python** | Dedicated `.venv` (`Python 3.12.10`) with `harbor-0.25.0`, `pytest-9.2.0`, `fastapi-0.165.1`, `GitPython-3.2.1` | **PASS** |
| **Git** | Installed and functional | **PASS** |
| **Docker** | `Docker version 28.2.2`, `OSType=linux`, `OperatingSystem=Docker Desktop` (`docker info` verified) | **PASS** |
| **Harbor CLI** | `harbor==0.25.0` installed in `.venv` (`harbor.exe --version` -> `0.25.0`) | **PASS** |
| **Approved Repo** | `repos/click` (`pallets/click` tag `8.5.1`, SHA `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, clean tree) | **PASS** |

---

## 4. Actual Test Results & Root-Cause Investigation

- **Pre-Fix Suite (External Venv, `python -m pytest mutationgate -q`):**
  - `1 failed, 81 passed, 1 warning in 380.35s (0:06:20)` (`test_b_m5.py::test_run_test_with_timeout_passing_and_failing`).
- **Root Cause & Fix (`mutationgate/sandbox.py`):**
  - Added `safe["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"` in `scrubbed_env()` to prevent child pytest subprocesses from autoloading third-party `pytest11` plugins.
- **Post-Fix Suite (`.venv\Scripts\python.exe -m pytest mutationgate -q`):**
  - **82 passed in 167.27s (0:02:47)** (0 failures, 0 warnings; all assertions preserved).
- **Approved Repo Baseline (`repos/click` @ `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`):**
  - `2350 passed, 108 skipped, 31000 deselected, 1 xfailed in 22.07s`.

---

## 5. Official Compliance Status, Critical Dependencies & Risks

- **Compliance Status:** **0 PASS / 5 PARTIAL / 13 FAIL** across the 18 Track 1 requirements (`audit/02_OFFICIAL_REQUIREMENTS_TRACEABILITY.md`).
- **Critical Dependencies / Blockers:**
  1. Start Docker Desktop daemon (or WSL2 Docker engine).
  2. Install `harbor==0.25.*` in a clean dedicated `.venv`.
  3. Clone `pallets/click` at a pinned stable 40-char `base_commit` and verify `pip install -e . && pytest`.
- **Top Risks:** Harbor/Docker Windows path/daemon issues (fallback: WSL2 Ubuntu), LLM patch generation stability against real `pallets/click` files, and `OracleShield` false positives on `CliRunner` assertions.
