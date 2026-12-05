# MutationGate Phase 3 — Render Deployment Plan

**Date:** December 5, 2026

---

## 1. Render Platform Constraints & Architectural Fit

1. **No Docker-in-Docker on Standard Render Web Services:**
   - Render containers do **not** expose `/var/run/docker.sock` for spawning nested Harbor Docker containers.
   - **Impact:** On Render, `/api/health` will report `docker_daemon_running: false`, and `POST /api/track1/tasks/{task_id}/validate-harbor` will truthfully return `HTTP 503 ("Docker daemon is not running")`. Archived Harbor `0.25.0` results (`5/5 NOP=0.0, Oracle=1.0`), live Track 1 Triad generation (`POST /api/track1/run`), custom evaluations, Evidence Vault, and Calibration Lab all work natively.
   - **Optional Future Worker:** If live Harbor Docker runs are needed remotely, attach an external Docker-capable worker VM via `MUTATIONGATE_HARBOR_WORKER_URL` (authenticated with `MUTATIONGATE_API_TOKEN`).
2. **Ephemeral Container Filesystem:**
   - Render resets local container disk on every deploy/restart unless a **Render Persistent Disk** is mounted (e.g. `/var/data`).

---

## 2. Docker & Startup Configuration

- **Current `Dockerfile` gap:** Currently ends with `CMD ["python", "-m", "pytest", "mutationgate", "-q"]`, which runs tests and exits instead of serving HTTP!
- **Render Production Image (`Dockerfile.render` or multi-target `Dockerfile`):**
  - Keep `pytest` target for CI.
  - Add runtime `CMD`: `uvicorn mutationgate.api:app --host 0.0.0.0 --port ${PORT:-10000} --workers 1` (`workers=1` because SQLite + in-process `threading.Thread` job queue share local state).
  - Pre-clone `repos/click` at `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` during Docker build via `scripts/setup_click_repo.py` so Track 1 works immediately with zero startup clone delay.
  - Run as non-root user (`useradd -m appuser`).

---

## 3. Environment Variables & Persistent Storage

| Variable | Render Value | Purpose |
| :--- | :--- | :--- |
| `PORT` | Injected by Render (`10000`) | Uvicorn bind port |
| `MUTATIONGATE_DB_PATH` | `/var/data/mutationgate.db` | SQLite persistence on Render Persistent Disk |
| `MUTATIONGATE_PUBLIC_MODE` | `1` | Restricts local path ingestion to workspace `repos/` & `sample_repos/` |
| `MUTATIONGATE_API_TOKEN` | Secret (Render env var) | Protects mutating and sensitive read endpoints |
| `MUTATIONGATE_CORS_ORIGINS` | `https://<your-app>.onrender.com` | Locks CORS to deployed origin |
| `MUTATIONGATE_LLM_API_KEY` | Optional Secret | Enables live `AgentProbe(runner_name="llm")` |

---

## 4. Background Jobs & Health Checks

- **Health Check Path:** `GET /api/health` (fast `200 OK`, verifies `repos/click` and archived artifacts; `docker info` timeout capped at `2s` so health checks never block).
- **Job Concurrency:** Limit concurrent `/api/track1/run` threads (`Semaphore(1)`) on Render Starter/Free RAM (512 MB–2 GB) to prevent OOM when copying `repos/click` and running `pytest` subprocesses.
- **No Unnecessary Paid Services:** Uses Render Web Service + Persistent Disk (SQLite) — no external Redis, Celery, or managed Postgres required for Phase 3.
