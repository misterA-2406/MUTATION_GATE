# MutationGate — Render Final Readiness Report

**Date:** December 5, 2026  
**Container Image:** `Dockerfile.render` (tested as `mutationgate:render-test`)  
**Blueprint:** `render.yaml`

---

## 1. Deployment Configuration Audit

| Check | Configured Value | Status |
| :--- | :--- | :--- |
| **Bind Host & Port** | `uvicorn mutationgate.api:app --host 0.0.0.0 --port ${PORT:-10000} --workers 1` | **PASS** |
| **Non-Root User** | `appuser` (UID `10001`), owns `/app` and `/var/data` | **PASS** |
| **Health Check** | `GET /api/health` (`docker info` timeout capped at `2s`) | **PASS** (`200 OK` observed in `task-598`) |
| **Authentication** | `MUTATIONGATE_API_TOKEN` (`X-MutationGate-Token` / `Bearer`) | **PASS** (`401` unauth / `200` auth observed) |
| **Public Mode Guard** | `MUTATIONGATE_PUBLIC_MODE=1` restricts local path ingestion to `repos/` & `sample_repos/` | **PASS** |
| **SQLite Persistence** | `MUTATIONGATE_DB_PATH=/var/data/mutationgate.db` (Render Persistent Disk) | **PASS** (requires `starter` plan or higher for Disk) |
| **Job Concurrency** | `_TRACK1_SEMAPHORE = threading.Semaphore(1)` + `--workers 1` | **PASS** |
| **Harbor Validation** | Returns `HTTP 503` when Docker/Harbor CLI is unavailable | **PASS** (`503` observed in `task-598`) |

---

## 2. Explicit Operating Modes

1. **Evidence Mode (Always Available on Render):**
   - Serves the 5 verified `pallets/click` `8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`) Track 1 tasks, archived Triad results (`5/5 ACCEPTED`), archived Harbor `0.25.0` logs (`5/5 NOP=0.0, Oracle=1.0`), `FINAL_VERIFICATION_MANIFEST.json`, and Calibration Lab data.
2. **API Mode (Always Available on Render):**
   - Serves `GET /api/health`, `GET /api/profiles`, `GET /api/track1/overview`, `GET /api/track1/live`, `GET /api/track1/tasks/{task_id}`, `GET /api/manifest`, `GET /api/jobs*`, and `POST /api/quality-gate/evaluate` behind `MUTATIONGATE_API_TOKEN`.
3. **Execution Mode (Bounded / Harbor Unavailable on Render):**
   - Live Python snippet/Track 1 Triad execution (`POST /api/track1/run`, `POST /api/quality-gate/evaluate`) runs in `scrubbed_env()` subprocesses serialized by `_TRACK1_SEMAPHORE`.
   - **Harbor Docker Validation (`POST /api/track1/tasks/{task_id}/validate-harbor`):** Intentionally returns `HTTP 503` on Render because Render does not expose a Docker daemon; no archived result is ever presented as a fresh live run.

---

## 3. Render Free vs. Starter Verdict

- **Render Free:** Can host **Evidence Mode + API Mode** temporarily for demos, **but** lacks Persistent Disk (SQLite resets on every sleep/redeploy), spins down after 15 minutes of inactivity (cold starts ~30–50s), and has 512 MB RAM (risking OOM on full `repos/click` copy + `pytest`).
- **Render Starter (`render.yaml` default):** Recommended minimum for persistent SQLite (`/var/data/mutationgate.db`), no spin-down, and reliable API + Evidence Mode hosting.

---

## 4. Verified Regression & Smoke Results

- **Full Pytest Suite:** `113 passed, 0 failed, 0 skipped` (`.venv\Scripts\python.exe -m pytest mutationgate -q`).
- **Render Container Smoke (`mutationgate:render-test`):**
  - `GET /api/health` → `200` (`docker_daemon_running: False`, `approved_click_repo_present: True`)
  - `GET /api/profiles` → `200` (`['pallets/click', 'fastapi/fastapi', 'pydantic/pydantic', 'colinhacks/zod']`)
  - `GET /api/track1/overview` → `401` without token, `200` (`5` tasks) with `X-MutationGate-Token`
  - `POST /api/track1/tasks/track1_core_cli_option_rule_143/validate-harbor` → `503`
