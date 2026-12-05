# MutationGate — Phase 2.1 Test Report

**Date:** December 5, 2026  
**Python Runtime:** `Python 3.12.10` (`.venv`)

## Summary

- **Full Pytest Suite (`.venv\Scripts\python.exe -m pytest mutationgate -q`):** **107 passed, 0 failed, 0 skipped** (`task-497`, after all Phase 2.1 edits).
- **Bytecode Compilation (`.venv\Scripts\python.exe -m compileall -q mutationgate scripts`):** **PASS** (exit code `0`).
- **Harbor Artifact Resolver on All 5 Archived Tasks:** **5/5 PASS** (`nop=0.0`, `oracle=1.0`, `6` verifier files resolved per mode).
- **Submission Bundle Path Verification (`submission_bundle/INDEX.md`):** **11/11** documented paths verified present (`Missing: []`).
- **Browser QA (`http://127.0.0.1:3055/`):** **PASS** across all 9 views, SVG click + `Enter` keyboard activation, Harbor package tree inspection (`12` real files), `#settingApiToken`, Evidence/Live mode switching, and all 10 Judge Demo scenes (`0` console errors, `0/42` failed network requests).

## Phase 2.1 Automated Tests Added (`mutationgate/test_phase2_1.py`)

1. `test_harbor_artifact_resolver_on_real_archived_tasks` — verifies timestamped run directory discovery, `result.json`, `reward.txt`, and verifier log resolution.
2. `test_harbor_artifact_resolver_missing_and_malformed` — verifies missing directories, malformed JSON, and wrong rewards (`nop=1.0`, `oracle=0.0`) fail explicitly.
3. `test_task_detail_exposes_real_harbor_artifacts_and_files` — verifies `/api/track1/tasks/{task_id}` returns `harbor_artifacts` and `existing_files`.
4. `test_live_track1_endpoint_and_sqlite_visibility` — verifies `/api/track1/live` surfaces persisted SQLite live records with `harbor_passed=None` prior to Harbor validation.
5. `test_api_authentication_consistency` — verifies all sensitive read/write endpoints enforce `MUTATIONGATE_API_TOKEN` via `X-MutationGate-Token` or `Bearer`.
6. `test_workbench_ui_security_a11y_polling_and_graph_guards` — verifies safe DOM candidate rendering (no inline JSON `onclick`), SVG keyboard `Enter`/`Space` + `:focus-visible`, polling timeout/error handling, `harborLivePassed` graph separation, and `#settingApiToken`.

## Remaining Limitations

- Live Docker execution of `POST /api/track1/tasks/{task_id}/validate-harbor` was verified at the reward-checking code path and via the 5 archived Harbor `0.25.0` runs; a fresh 5-container Harbor Docker re-run was not re-executed in Phase 2.1.
- Playwright is not installed in `.venv`; browser QA was executed via the Antigravity browser agent (`7fda6764-8aad-4c48-bf89-e97c3365daad`).
