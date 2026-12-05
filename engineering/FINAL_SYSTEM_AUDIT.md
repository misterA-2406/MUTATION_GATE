# MutationGate — Phase 0 Complete System Audit

**Audit Date:** December 5, 2026  
**Repository:** `Innodata AI Hackathon` (branch `master`, HEAD `681dec7`)  
**Python Runtime Observed:** `Python 3.12.10` (`.venv`)  
**Target Demo Repository:** `pallets/click` `8.5.1` (`repos/click`, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)

---

## 1. Current Architecture

MutationGate is a Python 3.12 FastAPI + CLI task factory and quality-gate system structured as follows:

- **Ingestion & AST Indexing (`mutationgate/ingestion.py`)**: `RepositoryIngestor` clones HTTPS repos (or opens local paths), parses `.py` files with `ast.parse`, extracts modules, functions/methods (with signatures), classes, syntax errors, and non-Python files, and validates Track 1 allow-listed repos (`pallets/click`, `colinhacks/zod`, `open-source-parsers/jsoncpp`) via `validate_track1_repository()`.
- **Task Planning (`mutationgate/planner.py`)**: `TaskPlanner` deterministically plans `(target_symbol, task_type, seed)` items (`plan()` for generic tasks; `plan_track1_features()` for Track 1 Click feature tasks, excluding `fix_bug` and `write_tests`).
- **Task Specification (`mutationgate/specification.py`)**: `TaskSpec`, `TaskSpecValidator`, `TaskSpecBuilder` with 7 structural/ambiguity/grounding validation rules.
- **Generators (`mutationgate/generators/base.py`, `mutationgate/generators/repo_factory.py`)**:
  - `TemplateGenerator` & `LLMGenerator` (cached OpenAI-compatible HTTP client with fallback to `TemplateGenerator`) for standalone snippet tasks.
  - `RepoTaskFactory` for Track 1 `pallets/click` tasks: synthesizes 5 curated Click feature blueprints (`ByteSize`, `Option(conflicts_with=...)`, `Group.pre_invoke()`, `click.help_json_option`, `Context(default_map_file=...)`), generates `git diff` patches in isolated temp copies, verifies novelty, and runs pre/post-patch `pytest` checks.
- **Sandboxed Execution (`mutationgate/sandbox.py`)**: `run_sandboxed_command()` & `scrubbed_env()` strip sensitive env vars (`KEY`, `TOKEN`, `SECRET`, `PASSWORD`, `OPENAI_`, etc.), disable pytest plugin autoloading (`PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`), apply POSIX `RLIMIT_CPU`/`RLIMIT_AS` when on POSIX, and kill process trees on timeout.
- **Triad Quality Gate (`mutationgate/quality_gate.py`)**:
  - Pre-flight: leak check, 3x flakiness check, `FAIL->PASS` check.
  - Signal 1 (`mutationgate/mutation.py`): `MutationRunner` (bounded regex/AST-line mutator for standalone code; `run_repo_patch_mutation()` for Click `fix.patch` hunks).
  - Signal 2 (`mutationgate/oracleshield.py`): `OracleShield` (5 static AST/regex checks: `HARDCODED_EXPECTED`, `MONKEYPATCHING`, `SKIPPED_ASSERTIONS`, `SUSPICIOUS_BEHAVIOR`, `CONTRADICTIONS`).
  - Signal 3 (`mutationgate/agent_probe.py`): `AgentProbe` (`template-only`, `naive_baseline`, and `llm` runner labels).
  - Decision engine: `ACCEPTED`, `REJECTED`, `FLAGGED` with `decision_branch` codes and `to_harbor_task()`.
- **Harbor 0.25.x Export (`mutationgate/harbor_exporter.py`)**: `export_harbor_package()` writes Harbor 0.25.0 directory packages (`instruction.md`, `task.toml`, `environment/Dockerfile`, `solution/fix.patch`, `solution/solve.sh`, `tests/run_eval.py`, `tests/test.sh`, `fail_to_pass.json`, `pass_to_pass.json`).
- **Calibration & Benchmarks (`mutationgate/calibration.py`, `mutationgate/bench/`)**: `CalibrationRunner` (Pearson $r$, Spearman $\rho$, 95% CI, constant-outcome handling, Matplotlib chart), plus `redteam.py`, `variation.py`, `repeatability.py`.
- **API & Workbench UI (`mutationgate/api.py`, `mutationgate/workbench_ui.py`)**: FastAPI app serving REST endpoints and a single-page HTML/JS workbench.

---

## 2. Actual Execution Flow

1. **Track 1 CLI Pipeline (`scripts/generate_gate3_tasks.py` -> `scripts/export_harbor_tasks.py` -> `scripts/validate_harbor_all.py` -> `scripts/run_triad_gate5.py`)**:
   - Ingests `repos/click`, plans 5 Track 1 tasks, generates patches & tests via `RepoTaskFactory`, exports Harbor 0.25.0 directories to `artifacts/generated_tasks/`, runs `harbor run -a nop` and `harbor run -a oracle` in Docker, and runs `run_triad_gate5.py` to produce `artifacts/triad/`.
2. **Web UI / API Flow (`mutationgate/api.py`)**:
   - Ingests repo (`POST /api/ingest`) into in-memory `INGESTED_REPOS`.
   - Evaluates standalone code snippets (`POST /api/quality-gate/evaluate`) into in-memory `EVALUATION_HISTORY`.
   - Displays *pre-generated* Track 1 artifacts from disk via `GET /api/track1/overview` and `GET /api/track1/tasks/{task_id}`.

---

## 3. API Inventory (`mutationgate/api.py`)

| Method | Path | Purpose | Backing Store / Behavior |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | Health + live env checks | Checks `.venv/Scripts/harbor.exe`, `docker info`, `repos/click/.git`, archived JSONs |
| `POST` | `/api/ingest` | Ingest local/remote repo or preset | Runs `RepositoryIngestor`; stores in memory (`INGESTED_REPOS`) |
| `POST` | `/api/quality-gate/evaluate` | Run Triad Gate on snippet | Runs `QualityGate.evaluate()`; stores in memory (`EVALUATION_HISTORY`) |
| `GET` | `/api/quality-gate/history/{task_id}` | Versioned eval history | Reads `EVALUATION_HISTORY` (lost on restart) |
| `GET` | `/api/workspace/summary` | Workbench metrics | Aggregates `INGESTED_REPOS` + `EVALUATION_HISTORY` |
| `GET` | `/api/repo/file` | Read file from ingested repo | Path-traversal guarded against `INGESTED_REPOS` |
| `GET` | `/api/evidence/vault` | List evaluated evidence | Reads `EVALUATION_HISTORY` |
| `GET` | `/api/variation/summary` | Variation report | Reads `artifacts/variation_report.json` or computes |
| `GET` | `/api/redteam/summary` | Red-team confusion matrix | Reads `artifacts/redteam_report.json` or computes |
| `GET` | `/api/repeatability/run` | Determinism check | Reads `artifacts/repeatability_report.json` or computes |
| `GET` | `/api/calibration/summary` | Calibration stats | Reads `artifacts/calibration_evidence.json` or computes |
| `GET` | `/api/calibration/chart` | Calibration PNG | Reads `artifacts/calibration_plot.png` or generates |
| `GET` | `/api/track1/overview` | Track 1 5-task summary | Reads `artifacts/task_variation_report.json`, `harbor_validation/summary.json`, `triad/summary.json` |
| `GET` | `/api/track1/tasks/{task_id}` | Inspect Harbor task + logs | Reads `artifacts/generated_tasks/{task_id}`, `harbor_validation/{task_id}`, `triad/{task_id}.json` |
| `GET` | `/` | Workbench SPA HTML | Calls `render_workbench_html()` |

---

## 4. Test Inventory

- **Collected:** 94 tests across 17 test files (`test_b_m1.py`..`test_b_m10.py`, `test_evidence_refinement.py`, `test_gate2_factory.py`, `test_gate5_triad.py`, `test_gate6_api_ui.py`, `test_harbor_exporter.py`, `test_ingestion.py`, `test_phase_upgrades.py`).
- **Baseline Execution Note:** Live `pytest mutationgate -q` was started during Phase 0 (`Python 3.12.10`, progressed through 70+ tests; full completion output will be recorded in Phase 1).
- **Test Hygiene Issue Found:** `mutationgate/test_ingestion.py` contains `test_with_clone()` which clones `https://github.com/psf/requests` and `https://github.com/pallets/click` over the network during pytest and writes `test_ingestion_output.json` into the repo root; `test_local_repo()` returns `None` without assertions.

---

## 5. Critical, High, Medium, and Low-Priority Issues

### Critical
1. **Clean-Checkout / Reproducibility Failure (`Dockerfile`, `.github/workflows/ci.yml`, `repos/click`)**:
   - `repos/click` is gitignored/external to a clean checkout, yet `test_gate2_factory.py` and `test_gate5_triad.py` require `repos/click` at `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Neither `Dockerfile` nor `.github/workflows/ci.yml` clones `pallets/click` at that commit.
2. **Unpinned Dependencies (`Dockerfile`, `.github/workflows/ci.yml`)**:
   - No `requirements.txt` or `pyproject.toml` exists. `Dockerfile` and `ci.yml` run `pip install fastapi uvicorn pydantic pytest matplotlib httpx GitPython` unpinned and omit `harbor==0.25.0`.
3. **`AgentProbe` `llm` Mode Does Not Call an LLM (`mutationgate/agent_probe.py:112-128`)**:
   - When `runner_name == "llm"` and `MUTATIONGATE_LLM_API_KEY` / `OPENAI_API_KEY` is *absent*, it returns an error. When an API key *is* present, it silently falls through to `candidate_solution = solution_code` (the reference solution!) and runs pytest on it, never calling any LLM API.

### High
4. **OracleShield Bypassed on Unified Diffs in Track 1 (`scripts/run_triad_gate5.py:52-56`)**:
   - `run_triad_gate5.py` passes `solution_code=git_patch` (a `.patch` diff, not Python) to `OracleShield.run_all_checks()`. `ast.parse(git_patch)` raises `SyntaxError`, which `oracleshield.py` silently ignores—meaning `solution_code` AST checks never run on the patched Click source files.
5. **UI/API Cannot Trigger Real Track 1 Pipeline (`mutationgate/api.py`, `mutationgate/workbench_ui.py`)**:
   - `POST /api/quality-gate/evaluate` only evaluates standalone `solution_code`/`test_code` snippets. There are no API endpoints to run Track 1 planning, `RepoTaskFactory.generate_task()`, `run_repo_patch_mutation()`, Harbor package export, or Harbor validation with job tracking.
6. **Zero Persistence Across Restarts (`mutationgate/api.py:74-75`)**:
   - `EVALUATION_HISTORY` and `INGESTED_REPOS` are in-memory dicts; all workbench state is lost on server restart.
7. **API & Ingestion Security Gaps**:
   - `api.py` sets `CORSMiddleware(allow_origins=["*"])` with `allow_credentials=True` and has no request size limits, rate limits, or optional auth guard.
   - `RepositoryIngestor._clone_repository()` only checks `scheme == "https"`; no SSRF/private-IP/redirect/DNS check, no allowlist enforcement on general cloning, and `POST /api/ingest` accepts arbitrary local filesystem paths.
   - Subprocess `sandbox.py` provides env scrubbing and timeout/process-tree kill, and POSIX `RLIMIT_CPU`/`RLIMIT_AS`, but on Windows has no memory/CPU/network isolation—must not be described as full container isolation.

### Medium
8. **Evidence & Path Portability Inconsistencies**:
   - `artifacts/harbor_validation/summary.json` uses Windows backslash paths (`artifacts\\generated_tasks\\...`).
   - `artifacts/task_variation_report.json` states `"Gate 4 Harbor Docker NOP/Oracle validation pending"` even though `artifacts/harbor_validation/summary.json` (`all_passed: true`) was generated afterward.
   - `submission_bundle/artifacts/` is a duplicate snapshot of `artifacts/` (verified identical hashes on `harbor_validation/summary.json` and `triad/summary.json`, so `artifacts/` is authoritative and `submission_bundle/` is the packaged copy).
9. **Network-Dependent Test in Pytest Suite (`mutationgate/test_ingestion.py`)**:
   - `test_with_clone()` hits GitHub live during `pytest mutationgate`.
10. **OpenTelemetry / `get_logger()` Compatibility**:
    - `opentelemetry-api 1.45.3` is installed in `.venv` alongside `fastapi 0.165.1`; needs explicit verification in Phase 1.2.

### Low
11. **Docker Daemon Not Running at Audit Time**:
    - `docker info` returned `500 Internal Server Error` on `//./pipe/dockerDesktopLinuxEngine` during Phase 0 (`harbor.exe --version` returned `0.25.0`). Fresh Docker/Harbor runs will require Docker Desktop Linux engine to be started.
12. **Outdated `PROJECT_STATUS.md`**:
    - `PROJECT_STATUS.md` still reports `68/68 Passing Tests` from Nov 28, whereas 94 tests now exist in `mutationgate/`.

---

## 6. Authoritative vs. Historical Artifacts

- **Authoritative code & artifacts:** `mutationgate/`, `scripts/`, `artifacts/` (`generated_tasks/`, `harbor_validation/`, `triad/`, `security/`).
- **Snapshot copy:** `submission_bundle/artifacts/` (matches `artifacts/` hashes; must be kept in sync or regenerated when `artifacts/` updates).
- **Historical / superseded docs:** `PROJECT_STATUS.md` (Nov 28, 68 tests), `PROJECT_TAKEOVER.md` (Nov 28), and `audit/01..13` (pre-implementation audit) do not reflect Gates 1–6 implemented on Dec 4.
