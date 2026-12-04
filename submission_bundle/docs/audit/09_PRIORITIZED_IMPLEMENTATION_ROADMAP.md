# 09 — Prioritized Implementation Roadmap

> **Note:** Mandatory competition compliance (Phases 0–4) is strictly separated from optional Triad/UI enhancements (Phases 5–6).

---

## PHASE 0 — Compliance Blockers & Environment Setup

### P0-01: Install Harbor 0.25.x & Start Docker Daemon
- **Priority:** P0 (Blocker)
- **Problem:** `harbor` CLI is not installed (`CommandNotFoundException`), and Docker Desktop daemon is not running.
- **Affected Files / Env:** Local Python environment / `Dockerfile` / `requirements.txt`.
- **Required Implementation:** Start Docker Desktop (`docker info` succeeds); install `pip install "harbor==0.25.*"`; verify `harbor --version` and `harbor tasks --help`.
- **Dependencies:** Docker Desktop running, internet/PyPI access.
- **Verification Procedure:** Run `docker info`, `harbor --version`, and `git --version`.
- **Expected Evidence:** Terminal output showing Docker server version, `harbor 0.25.x`, and `git` version.
- **Acceptance Criteria:** All 3 commands exit `0` with `harbor==0.25.*`.
- **Risk:** High if Docker Desktop or WSL2 fails to start on Windows.

### P0-02: Clone & Verify Approved Repository (`pallets/click`) at Pinned `base_commit`
- **Priority:** P0 (Blocker)
- **Problem:** No approved Track 1 repository (`pallets/click`, `colinhacks/zod`, or `open-source-parsers/jsoncpp`) is integrated or verified.
- **Affected Files:** `scripts/fetch_sample_repos.py`, `mutationgate/ingestion.py`.
- **Required Implementation:** Clone `https://github.com/pallets/click.git` into a clean workspace (e.g., `repos/click`), checkout a recent stable release tag (e.g., `8.1.7` or `8.1.8`), record the full 40-char SHA, run `pip install -e .` and `pytest` in a clean venv/container.
- **Dependencies:** `git`, Python 3.12.
- **Verification Procedure:** `git -C repos/click rev-parse HEAD` (40 chars), `git status --porcelain` (empty), `pytest` (all pass).
- **Expected Evidence:** Saved `base_commit` SHA + full `pytest` baseline pass log.
- **Acceptance Criteria:** 100% of upstream `pallets/click` tests pass at `base_commit`.
- **Risk:** Low.

### P0-03: Fix Existing Broken Test in `mutationgate/`
- **Priority:** P1
- **Problem:** Live `pytest mutationgate -q` run observed at least 1 failure (`F`), contradicting stale `68/68` claims in `PROJECT_STATUS.md`.
- **Affected Files:** Failing test file(s) identified by `pytest` output.
- **Required Implementation:** Inspect failure traceback and fix root cause without relaxing assertions.
- **Dependencies:** None.
- **Verification Procedure:** Run `python -m pytest mutationgate -q`.
- **Expected Evidence:** Clean `pytest` summary with 0 failures.
- **Acceptance Criteria:** All unit tests pass.
- **Risk:** Low.

---

## PHASE 1 — Mandatory Factory Pipeline (Repo-Grounded)

### P1-01: Upgrade `RepositoryIngestor` to True AST & Approved-Repo Validation
- **Priority:** P0
- **Problem:** `ingestion.py` uses regex instead of `ast.parse`, has a dead `pass` Strategy 2, and does not enforce approved Track 1 repo / clean git commit checks.
- **Affected Files:** `mutationgate/ingestion.py`.
- **Required Implementation:** Replace regex extraction in `_extract_code_structure` with `ast.parse` (`ast.FunctionDef`, `ast.AsyncFunctionDef`, `ast.ClassDef`, docstrings, signatures); add `validate_approved_repo()` checking `remote_url` against Track 1 allow-list, 40-char `commit_sha`, and clean `git status`.
- **Dependencies:** P0-02.
- **Verification Procedure:** Run ingestion on `repos/click` and verify extracted modules (`src/click/core.py`, `types.py`, `formatting.py`, etc.) and 40-char SHA.
- **Expected Evidence:** Ingestion JSON output + unit test log.
- **Acceptance Criteria:** Accurate AST index of `pallets/click` + clean-commit enforcement.
- **Risk:** Low.

### P1-02: Enforce Track 1 Task Scope in `TaskPlanner`
- **Priority:** P0
- **Problem:** `planner.py` includes `fix_bug`, `refactor`, and `write_tests` — bug fixes are prohibited in Track 1.
- **Affected Files:** `mutationgate/planner.py`.
- **Required Implementation:** Add Track 1 `FEATURE_TASK_TYPES` mode (excluding `fix_bug` and standalone `write_tests`); ensure 5 planned tasks target distinct modules/symbols/behaviours in `pallets/click`.
- **Dependencies:** P1-01.
- **Verification Procedure:** Run `TaskPlanner(seed=42).plan(click_meta, max_tasks=5, track1_mode=True)`.
- **Expected Evidence:** 5 `TaskPlanItem`s with zero `fix_bug` types and distinct target subsystems.
- **Acceptance Criteria:** All 5 tasks are feature/behaviour-change tasks on distinct targets.
- **Risk:** Low.

### P1-03: Implement Repo-Grounded Patch & Feature-Test Generation
- **Priority:** P0
- **Problem:** `TemplateGenerator` produces disconnected `solution.py` toys instead of `git diff` patches against `pallets/click` and `pytest` suites using `click.testing.CliRunner`.
- **Affected Files:** `mutationgate/generators/base.py` (or new `mutationgate/generators/repo_patch_generator.py`), `mutationgate/reference_solution.py`.
- **Required Implementation:** Implement LLM-backed (and deterministic repo-grounded) patch generation that: (1) reads actual `src/click/*.py` context, (2) checks upstream novelty (symbol/flag does not already exist), (3) emits a unified `git diff` (`fix.patch`) + new `tests/test_feature_<id>.py` + `instruction.md`, and (4) verifies `git apply --check` and `FAIL->PASS` on a temp clone of `pallets/click`.
- **Dependencies:** P1-02, LLM API key in env (or deterministic spec-to-patch pipeline).
- **Verification Procedure:** Apply generated `fix.patch` to temp `pallets/click` clone; run new feature tests before and after patch.
- **Expected Evidence:** Clean `git apply --check`, pre-patch `pytest` fail, post-patch `pytest` pass.
- **Acceptance Criteria:** Automated generation of valid `git diff` patches and `FAIL->PASS` feature tests without manual editing.
- **Risk:** High — LLM patch generation can produce syntax/context mismatches; requires retry/validation loop against real `pallets/click` clone.

---

## PHASE 2 — Five Valid Feature Tasks

### P2-01: Generate & Verify 5 Substantively Different `pallets/click` Feature Tasks
- **Priority:** P0 (Blocker)
- **Problem:** No 5-task output exists from an approved repository.
- **Affected Files:** `scripts/` (factory runner), `output/click_tasks/`.
- **Required Implementation:** Run the automated factory pipeline on `pallets/click` at the single pinned `base_commit` to produce 5 distinct feature tasks (e.g., mutually exclusive options, structured JSON help, config `default_map` loader, `ByteSize` ParamType, `Group.pre_invoke` hook). Verify each against upstream `pallets/click` to confirm novelty.
- **Dependencies:** P1-03.
- **Verification Procedure:** Inspect all 5 `instruction.md`, `solution/fix.patch`, and `tests/` files; run variation distinctness check.
- **Expected Evidence:** 5 generated task directories + `variation_report.json` showing distinct modules/behaviours.
- **Acceptance Criteria:** 5 non-bugfix, non-upstream-duplicate, behaviourally distinct tasks from the same `base_commit`.
- **Risk:** Medium-High.

---

## PHASE 3 — Harbor 0.25.x & Docker Integration

### P3-01: Implement Harbor 0.25.x Directory Package Exporter
- **Priority:** P0 (Blocker)
- **Problem:** `quality_gate.py` exports `harbor-task-v1` JSON instead of the Harbor 0.25.x directory package.
- **Affected Files:** `mutationgate/harbor_exporter.py` (new), `mutationgate/quality_gate.py`.
- **Required Implementation:** Emit per-task directory containing: `instruction.md`, `task.toml` (with 40-char `base_commit`, repo, license), `environment/Dockerfile` (builds `pallets/click` at `base_commit`), `solution/` (`fix.patch`, `solve.sh`), and `tests/` (`test.sh`, feature tests, `fail_to_pass.json`, `pass_to_pass.json`).
- **Dependencies:** P0-01, P2-01.
- **Verification Procedure:** Validate exported directories with `harbor` CLI task validation / schema checks.
- **Expected Evidence:** 5 complete Harbor task directories.
- **Acceptance Criteria:** Harbor 0.25.x recognizes and builds every exported task.
- **Risk:** Medium (exact `harbor==0.25.*` `task.toml` and `test.sh` conventions must match installed Harbor version).

---

## PHASE 4 — Mandatory NOP / Oracle Validation

### P4-01: Execute Harbor NOP & Oracle on All 5 Tasks
- **Priority:** P0 (Blocker)
- **Problem:** Zero Harbor Docker validations have been executed.
- **Affected Files:** `scripts/validate_harbor.py` (new), `artifacts/harbor_validation/`.
- **Required Implementation:** Automate `harbor run -p <task_dir> -a nop -k 1 -o <out> --no-delete -y` and `harbor run -p <task_dir> -a oracle -k 1 -o <out> --no-delete -y` for all 5 tasks; extract and verify rewards (`0.0` for NOP, `1.0` for Oracle) and repeat runs for determinism.
- **Dependencies:** P0-01, P3-01.
- **Verification Procedure:** Run script and inspect Harbor output directories (`reward.txt`, test logs).
- **Expected Evidence:** Archived Harbor NOP & Oracle logs and reward summary JSON for all 5 tasks.
- **Acceptance Criteria:** 5/5 NOP `reward == 0.0`, 5/5 Oracle `reward == 1.0`, 0 `null` rewards.
- **Risk:** Medium (Docker build/test timeouts or `pass_to_pass` test selection issues).

---

## PHASE 5 — Triad Quality Improvements

### P5-01: Repo-Aware Mutation Diagnostics & OracleShield Calibration
- **Priority:** P1
- **Problem:** `MutationRunner` only mutates single-file `solution.py`; `OracleShield` can false-positive on `CliRunner` assertions; `AgentProbe` tests the reference solution by default.
- **Affected Files:** `mutationgate/mutation.py`, `mutationgate/oracleshield.py`, `mutationgate/agent_probe.py`.
- **Required Implementation:** Support mutating patched hunks in a temp copy of `pallets/click`; calibrate `OracleShield` for `click.testing.CliRunner` assertions; clearly separate `naive_baseline` vs. live LLM `AgentProbe`.
- **Dependencies:** P1-03.
- **Verification Procedure:** Run Triad Gate on all 5 `pallets/click` tasks + `bench/redteam.py`.
- **Expected Evidence:** Triad Gate evidence JSONs for all 5 tasks + updated `redteam_report.json`.
- **Acceptance Criteria:** All 5 valid tasks `ACCEPTED`; redteam recall/precision preserved.
- **Risk:** Low-Medium.

---

## PHASE 6 — Frontend & Demo Improvements

### P6-01: Wire UI to Real Factory, Harbor 0.25.x Export & Harbor Log Viewer
- **Priority:** P2
- **Problem:** UI loads hardcoded `calc_stats` sample, exports `harbor-task-v1` JSON, and has no Harbor validation view.
- **Affected Files:** `mutationgate/api.py`, `mutationgate/workbench_ui.py`, `submission/DEMO_SCRIPT.md`.
- **Required Implementation:** Add `/api/factory/generate` and `/api/harbor/validate` endpoints; display 5-task Harbor package contents and NOP/Oracle rewards in UI; update `DEMO_SCRIPT.md`.
- **Dependencies:** P3-01, P4-01.
- **Verification Procedure:** Run UI end-to-end against `pallets/click` and record walkthrough.
- **Expected Evidence:** Screenshots / demo video of live UI workflow.
- **Acceptance Criteria:** Full pipeline demonstrable from UI without manual hidden edits.
- **Risk:** Low.

---

## PHASE 7 — Final Testing & Submission

### P7-01: Full Regression, Security Audit, Docs & Walkthrough Video
- **Priority:** P0/P1
- **Problem:** Deliverables (`Sample Outputs`, `Validation Evidence`, `Technical Explanation`, `Walkthrough Demo`) are incomplete or stale.
- **Affected Files:** `README.md`, `PROJECT_OVERVIEW.md`, `submission/`, `artifacts/`.
- **Required Implementation:** Run full `pytest`, security tests, repeatability runs, and Harbor checks; update technical documentation with exact models, tools, `pallets/click` `base_commit`, failure cases, and manual fixes; record end-to-end walkthrough video.
- **Dependencies:** Phases 0–6.
- **Verification Procedure:** Verify every item on `10_FINAL_SUBMISSION_CHECKLIST.md`.
- **Expected Evidence:** Complete submission package.
- **Acceptance Criteria:** 100% checklist pass.
- **Risk:** Low if Phases 0–4 are complete.
