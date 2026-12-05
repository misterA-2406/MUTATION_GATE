# MutationGate — Final Regression Report

**Date:** December 5, 2026  
**Python Runtime:** `Python 3.12.10`  
**Target Demo Repository:** `pallets/click` `8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)

---

## 1. Test Execution Summary

| Check | Environment | Command | Result |
| :--- | :--- | :--- | :--- |
| **Click checkout verify** | Windows `.venv` | `.venv\Scripts\python.exe scripts\setup_click_repo.py --verify-only` | **PASS** (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`) |
| **Bytecode compilation** | Windows `.venv` | `.venv\Scripts\python.exe -m compileall -q mutationgate scripts` | **PASS** (exit code `0`) |
| **Full pytest suite (local)** | Windows `.venv` | `.venv\Scripts\python.exe -m pytest mutationgate -q` | **107 passed, 0 failed, 0 skipped** (`task-497`) |
| **Docker clean build** | Linux container (`python:3.12-slim`) | `docker build -t mutationgate:final .` | **PASS** (exit code `0`, cloned Click `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, installed pinned `requirements.txt`, compiled all sources) |
| **Docker full pytest suite** | Linux container (`mutationgate:final`) | `docker run --rm mutationgate:final` | **101 passed, 0 failed, 0 skipped** (`task-310`) |
| **Track 1 Triad Gate 5** | Windows `.venv` | `.venv\Scripts\python.exe -m scripts.run_triad_gate5` | **5/5 ACCEPTED** (mutation scores: `1.000` [1/1], `1.000` [3/3], `0.667` [6/9], `0.500` [4/8], `0.417` [5/12]; `oracle_hard_fails: []`) |
| **Security audit script** | Windows `.venv` | `.venv\Scripts\python.exe -m scripts.run_security_audit` | **PASS** (`all_passed: true`, 6/6 checks) |
| **Harbor CLI version** | Windows `.venv` | `.venv\Scripts\harbor.exe --version` | **`0.25.0`** |
| **Harbor lint check** | Windows `.venv` | `.venv\Scripts\harbor.exe lint artifacts\generated_tasks\track1_core_cli_option_rule_143` | Expected `[shared-verifier]` mode notice only (no dependency/schema errors) |

---

## 2. Archived Harbor 0.25.0 Docker Validation (`artifacts/harbor_validation/summary.json`)

- **5/5** Track 1 Click tasks verified in Harbor `0.25.0` Docker containers (`nop` reward = `0.0`, `oracle` reward = `1.0`, `all_passed: true`, normalized to POSIX relative paths).
- Fresh `harbor run` re-execution of all 5 containers was not re-run in this session (archived Dec 4 container logs and `result.json` files remain intact and verified).

---

## 3. Test Coverage Breakdown (107 Tests)

- `test_b_m1.py`..`test_b_m10.py`: Core ingestion, TaskSpec, ReferenceSolution, TestFactory, MutationRunner, OracleShield, AgentProbe, QualityGate, Calibration, and FastAPI/UI (`68` tests).
- `test_evidence_refinement.py`: Calibration constant-outcome handling, OracleShield explainability, export integrity, versioning, workbench endpoints (`7` tests).
- `test_gate2_factory.py`: AST indexing, approved repo validation, Track 1 planner, ByteSize vertical slice, all 5 Click tasks preflight (`5` tests).
- `test_gate5_triad.py`: Calibrated OracleShield, AgentProbe honest telemetry + mocked live LLM execution, repo-patch mutation (`4` tests).
- `test_gate6_api_ui.py`: Health env checks, Track 1 overview/inspector, workbench UI (`3` tests).
- `test_harbor_exporter.py`: Harbor 0.25.0 package structure (`1` test).
- `test_ingestion.py`: Deterministic offline Click ingestion & serialization (`2` tests).
- `test_phase_upgrades.py`: Preflight fail/flaky/leak, flagged branches, planner determinism, LLM cache replay, naive vs template, URL allowlist, OpenAPI (`7` tests).
- `test_hardening_and_integration.py`: SSRF/DNS/allowlist guards, public-mode path guard & secret redaction, SQLite `StateStore` persistence, `MUTATIONGATE_API_TOKEN` enforcement + `/api/track1/plan`, `/api/track1/run` + `/api/jobs/{job_id}` end-to-end, evidence path portability & consistency (`6` tests).
- `test_phase2_1.py`: Harbor artifact resolver (real + missing/malformed), task detail artifacts, `/api/track1/live` SQLite visibility, API auth consistency across read/write endpoints, UI DOM safety/keyboard a11y/polling/graph guards (`6` tests).
