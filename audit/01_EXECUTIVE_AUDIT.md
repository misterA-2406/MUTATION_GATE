# 01 — Executive Technical Audit: MutationGate

**Project:** MutationGate (Team ProofForge)  
**Target Track:** Innodata AI Hackathon 2026 — Track 1: Coding Task Factory  
**Audit Authority:** `Innodata AI Hackathon - Participant Submission Process and Guidelines.pdf`  
**Audit Date:** December 4, 2026  

---

## 1. Overall Assessment

MutationGate has a **well-structured verification core** (the **Adaptive Triad Quality Gate**: `MutationRunner`, `OracleShield`, `AgentProbe`, plus deterministic `PreFlight` checks and SHA-256 evidence packaging) and a polished **FastAPI + SPA Workbench**.

However, **as a Track 1: Coding Task Factory submission, MutationGate is currently NON-COMPLIANT and NOT READY for submission.**

There is a fundamental disconnect between what MutationGate currently produces (synthetic, single-file `solution.py` toys exported as a custom `harbor-task-v1` JSON file) and what Track 1 requires (5 substantively different feature-development task packages generated from a real, unmodified commit of an approved repository — `pallets/click`, `colinhacks/zod`, or `open-source-parsers/jsoncpp` — exported in **Harbor 0.25.x** directory format and validated in **Docker** via `harbor run -a nop` and `harbor run -a oracle`).

---

## 2. Critical Findings (Verified in Source Code & Environment)

1. **Wrong Harbor Format (Critical Blocker):**
   - `QualityGateResult.to_harbor_task()` (`mutationgate/quality_gate.py`) exports a custom single-file JSON (`harbor-task-v1`, `schemas/harbor_task_v1.schema.json`).
   - Harbor 0.25.x requires a **directory package** per task containing: `instruction.md`, `solution/` (code patch), `tests/` (`fail_to_pass.json`, `pass_to_pass.json`, feature & regression tests, test runner), `environment/Dockerfile`, and `task.toml` (with full 40-char `base_commit`).
2. **Harbor 0.25.x & Docker Not Operational in Environment (Critical Blocker):**
   - `harbor` CLI is **not installed** (`harbor --version` -> `CommandNotFoundException`; absent from `python -m pip list`).
   - Docker Desktop is installed (`28.2.2`), **but the Docker daemon is NOT running** (`//./pipe/dockerDesktopLinuxEngine` not found).
   - Zero Harbor `nop` or `oracle` runs have been executed.
3. **No Approved Track 1 Repository Integrated (Critical Blocker):**
   - `scripts/fetch_sample_repos.py` creates 3 local toy repos (`string_toolkit`, `math_stats_lib`, `config_validator`) with `0000...` placeholder SHAs; `test_fixtures.py` uses `preset_calculator` and `preset_package`.
   - None of `pallets/click`, `colinhacks/zod`, or `open-source-parsers/jsoncpp` is cloned, built, baseline-tested, or used.
4. **Generators Do Not Produce Real Repository Patches (Critical Blocker):**
   - `TemplateGenerator` (`mutationgate/generators/base.py`) emits hardcoded toy `solution.py` snippets unrelated to the ingested repository.
   - `TaskPlanner` (`mutationgate/planner.py`) includes `"fix_bug"` in `TASK_TYPES`, which is explicitly **out of scope** per Track 1 rules.
5. **AgentProbe Default Mode Is a Reference-Solution Self-Check:**
   - `AgentProbe._execute_agent_probe()` (`mutationgate/agent_probe.py`) with default `runner_name="template-only"` copies `solution_code` (the reference solution itself) to `solution.py` and estimates tokens from string length (`len(solution_code) + len(test_code)`).
6. **Stale / Discrepant Claims vs. Code:**
   - Historical claims of **ZIP ingestion / ZIP Slip protection** are absent from `mutationgate/*.py` (zero `zipfile` usage).
   - `RepositoryIngestor._extract_code_structure()` docstring claims AST parsing, but implementation uses regex (`re.findall`).
   - Historical claim of `68/68` passing tests is stale: live `python -m pytest mutationgate -q` run collected **82 tests** and resulted in **81 passed, 1 failed** (`mutationgate/test_b_m5.py::test_run_test_with_timeout_passing_and_failing` timed out at `timeout=3` in 380.35s total suite time).

---

## 3. Competition Readiness Verdict

**Verdict: NOT READY (Blocked on P0 Compliance Gaps).**

- **What is Strong &Worth Preserving:** Bounded `MutationRunner` (with AST dedup), `OracleShield` (5 static checks), `QualityGate` decision table & `PreFlight` (`FAIL->PASS`, 3x flakiness, leak check), `sandbox.py` env scrubbing & process-tree cleanup, and honest statistical reporting in `calibration.py`.
- **What Must Be Built Next:** Lock onto **`pallets/click`** at a verified stable `base_commit`, replace toy templates with repo-grounded `git diff` + `CliRunner` test generation for 5 distinct features, implement a **Harbor 0.25.x** directory exporter, start Docker + install `harbor==0.25.*`, and pass `harbor run -a nop` (`0.0`) and `harbor run -a oracle` (`1.0`) on all 5 tasks.
