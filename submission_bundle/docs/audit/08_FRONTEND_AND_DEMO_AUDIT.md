# 08 — Frontend & Demonstration Audit

**Inspected Files:** `mutationgate/workbench_ui.py` (1,641 lines), `mutationgate/api.py` (416 lines), `submission/DEMO_SCRIPT.md`.

---

## 1. Reality Check: Displayed Features vs. Actual Backend

| UI Feature / View | Backend Endpoint | Real or Simulated? | Audit Finding |
| :--- | :--- | :--- | :--- |
| **01 Overview (`overview`)** | `GET /api/workspace/summary`, `GET /api/health` | **Mostly Real, Volatile** | Aggregates `INGESTED_REPOS` and `EVALUATION_HISTORY` in memory. Lost on server restart. `GET /api/health` hardcodes all 10 milestones to `True` without checking Docker/Harbor. |
| **02 Repositories (`repositories`)** | `POST /api/ingest`, `GET /api/repo/file` | **Real (Python only)** | Ingests local path, `https://` URL, or `preset_calculator`/`preset_package`. **Gap:** No UI option or validation for Track 1 approved repos (`pallets/click`), `base_commit` verification, or baseline `pytest` execution. |
| **03 Task Factory (`factory`)** | None (client-side JS `loadSampleTask()`) | **Simulated / Manual** | Clicking **Load Template** (`loadSampleTask()` at line 1501) loads a hardcoded `calc_stats` snippet in JS rather than invoking `TaskPlanner` + `TaskGenerator` on the ingested repository! |
| **04 Quality Gate (`gate`)** | `POST /api/quality-gate/evaluate`, `GET /api/quality-gate/history/{id}` | **Real Triad, Wrong Harbor** | Runs real `MutationRunner`, `OracleShield`, and `AgentProbe` (in `template-only` mode). **Gap:** `downloadHarbor()` (line 1450) downloads `harbor_task_<id>.json` (`harbor-task-v1`), NOT a Harbor 0.25.x package, and there is **no Harbor NOP/Oracle log viewer**. |
| **05 Calibration Lab (`calibration`)** | `GET /api/calibration/summary`, `GET /api/calibration/chart` | **Real (on synthetic pool)** | Reads `artifacts/calibration_evidence.json` and `calibration_plot.png` (or computes on demand). **Honesty Note:** `statistical_limitations` and `r = N/A` handling in UI (lines 1469–1477) is well-implemented and transparent. |
| **06 Evidence Vault (`vault`)** | `GET /api/evidence/vault` | **Real, Volatile** | Lists `EVALUATION_HISTORY` items from current server session. Empty on fresh boot until evaluations are run. |
| **Judge Mode Tour (`tour`)** | Client-side guided steps (lines 1558–1583) | **Demo-Scripted** | Steps 1–5 ingest `preset_calculator` and load `loadSampleTask()`. Not an end-to-end `pallets/click` -> 5 Harbor tasks -> Harbor NOP/Oracle demonstration. |

---

## 2. Specific UX & Credibility Gaps for Hackathon Judges

1. **No 5-Task Factory Trigger in UI:** Judges cannot click a button to generate 5 distinct feature tasks from `pallets/click` and inspect each task's `instruction.md`, `solution/fix.patch`, `tests/fail_to_pass.json`, `tests/pass_to_pass.json`, and `task.toml`.
2. **No Harbor Validation Panel:** Judges have no way to see `harbor run -a nop` (reward `0.0`) and `harbor run -a oracle` (reward `1.0`) execution status, container logs, or reward extraction inside the UI.
3. **Misleading "Terminal-Bench Ready" Badge:** Line 660 displays `Format: harbor-task-v1 (Terminal-Bench Ready)`, which is inaccurate because `harbor-task-v1` is an internal JSON format rejected by Harbor 0.25.x.
4. **Silent `catch {}` Blocks:** `loadCalibration()` (line 1479) and `refreshVault()` (line 1486) swallow fetch errors silently (`catch {}`) instead of surfacing an error state to the user.
5. **Agent Probe Telemetry Labelling:** The UI shows `agent.token_info.total_estimated_tokens` without clearly distinguishing `template-only` (reference solution self-check) from a live LLM agent run.

---

## 3. Targeted Frontend Improvements (Post-Compliance)

1. **Replace `harbor-task-v1` Export with Harbor 0.25.x Package Inspector & ZIP/Folder Export:** Show the 5-file package tree (`instruction.md`, `task.toml`, `environment/Dockerfile`, `solution/fix.patch`, `tests/`) for each generated task.
2. **Add Harbor Validation Card:** Display `NOP Reward (0.0)` and `Oracle Reward (1.0)` badges, timestamps, and expandable container stdout/stderr logs for each of the 5 tasks.
3. **Wire Task Factory to Real Backend Generation:** Add `POST /api/factory/generate` so the UI triggers `TaskPlanner -> Generator -> Triad Gate` on the ingested `pallets/click` repo instead of `loadSampleTask()`.
4. **Update Judge Tour & `DEMO_SCRIPT.md`:** Walk through `pallets/click` @ `base_commit` -> 5 generated tasks -> Triad Gate -> Harbor NOP/Oracle validation.
