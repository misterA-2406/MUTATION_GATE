# MutationGate — Phase 2.1 Review Findings

**Baseline Audited:** Commit `90126ec` (built on `6000285`)  
**Date:** December 5, 2026

## Findings Identified

1. **Priority 1 — Harbor Artifact Resolution:**
   - `mutationgate/api.py` (`get_track1_task_detail`) only checked flat `artifacts/harbor_validation/<task_id>/nop_cli.log` and `oracle_cli.log` without resolving timestamped run subdirectories (`<mode>/YYYY-MM-DD__HH-MM-SS/result.json` and `<trial>/verifier/reward.txt`, `test-stdout.txt`, `feature.log`, `regression.log`).
   - `workbench_ui.py` (`harbor.inspect`) unconditionally appended `'logs/nop_cli.log'` and `'logs/oracle_cli.log'` to `#hbPackageTree` even if absent.
2. **Priority 2 — Verification Graph Correctness:**
   - Evidence Mode `graph.getNodeStatus(idx)` marked all 9 nodes `completed` with `manifest.generated_at_utc` whenever `state.manifest` or `state.track1Overview` existed.
   - Live Mode `graph.getNodeStatus(idx)` marked all 9 nodes `completed` (including `08 NOP & Oracle`) when `/api/track1/run` completed, even though Harbor Docker validation had not run.
3. **Priority 3 — Live Job Result Integration:**
   - `runTrack1Pipeline()` called `actions.loadTrack1Overview()` (static archived JSONs) on completion instead of loading persisted SQLite live records, hiding newly generated live results.
4. **Priority 4 — Harbor Validation Correctness:**
   - `trigger_harbor_validation` (`_run_harbor`) only checked `nop_res.returncode == 0 and ora_res.returncode == 0`, without verifying `nop_reward == 0.0` and `oracle_reward == 1.0` from `result.json` / `verifier/reward.txt`.
5. **Priority 5 — Frontend Interaction Correctness:**
   - `actions.ingest()` serialized candidate objects into inline `onclick="MG.actions.selectCandidate(${JSON.stringify(c)...})"`.
   - SVG `.vg-node` elements lacked `Enter`/`Space` keyboard handlers and `:focus-visible` outlines.
   - `runTrack1Pipeline()` and `harbor.runLiveValidation()` lacked `try/catch` and timeout guards inside `poll()`, risking stuck disabled buttons on transient polling errors.
6. **Priority 6 — API Authentication Consistency:**
   - Read endpoints (`/api/workspace/summary`, `/api/repo/file`, `/api/evidence/vault`, `/api/track1/*`, `/api/manifest`, `/api/jobs*`) lacked `Depends(_require_api_token)`, and `workbench_ui.py` did not forward `X-MutationGate-Token`.
7. **Priority 7 — Legacy Test Assertion Drift:**
   - `mutationgate/test_b_m10.py::test_api_dashboard_html` still asserted removed `harbor-task-v1` / `Terminal-Bench Ready` strings from pre-redesign UI.
