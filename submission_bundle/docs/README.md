# MutationGate — Adaptive Triad Quality Gate & Track 1 Coding Task Factory

**Team ProofForge** | Innodata AI Hackathon 2026 — Track 1: Coding Task Factory

MutationGate transforms an approved, pinned software repository (`pallets/click` `8.5.1`, `base_commit`: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`) into five distinct, repository-grounded feature-development task packages in **Harbor 0.25.0** format, qualified by the **Adaptive Triad Quality Gate** and verified inside Docker containers via Harbor `nop` (`0.0`) and `oracle` (`1.0`).

---

## Quickstart & Reproducibility

### 1. Prerequisites & Network Requirements
- Python `3.12` (verified on `3.12.10`)
- Git
- Docker Desktop (Linux engine running, required for Harbor container validation and Docker image builds)
- **Network requirement (first-time setup):** HTTPS access to `https://github.com/pallets/click.git` (for `scripts/setup_click_repo.py`) and PyPI (for `pip install -r requirements.txt`). Once `repos/click` is cloned at `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, the core test suite runs offline.

### 2. Environment Setup (Pinned Dependencies)
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
# Optional: for Harbor 0.25.0 container validation
.\.venv\Scripts\python.exe -m pip install -r requirements-harbor.txt
```

### 3. Clone & Verify Approved Starting Repository (`pallets/click`)
```powershell
.\.venv\Scripts\python.exe scripts\setup_click_repo.py
.\.venv\Scripts\python.exe -m pip install -e .\repos\click
Push-Location repos\click; ..\..\.venv\Scripts\python.exe -m pytest -q; Pop-Location
```

### 4. Generate 5 Track 1 Tasks & Export Harbor 0.25.0 Packages
```powershell
.\.venv\Scripts\python.exe -m scripts.generate_gate3_tasks
.\.venv\Scripts\python.exe -m scripts.export_harbor_tasks
```
Outputs:
- `artifacts/task_variation_report.json`
- `artifacts/generated_tasks/<task_id>/` (`instruction.md`, `task.toml`, `environment/Dockerfile`, `solution/fix.patch`, `solution/solve.sh`, `tests/`)

### 5. Mandatory Harbor 0.25.0 Docker Validation (NOP & Oracle)
```powershell
.\.venv\Scripts\python.exe -m scripts.validate_harbor_all
```
Or per task:
```powershell
.\.venv\Scripts\harbor.exe run -p artifacts\generated_tasks\<task_id> -a nop    -k 1 -o <out_dir> --no-delete -y
.\.venv\Scripts\harbor.exe run -p artifacts\generated_tasks\<task_id> -a oracle -k 1 -o <out_dir> --no-delete -y
```
Expected: `nop` reward = `0.0`, `oracle` reward = `1.0` (archived in `artifacts/harbor_validation/summary.json`).

### 6. Run Triad Quality Gate, Security Audit & Test Suite
```powershell
.\.venv\Scripts\python.exe -m scripts.run_triad_gate5
.\.venv\Scripts\python.exe -m scripts.run_security_audit
.\.venv\Scripts\python.exe -m pytest mutationgate -q
```

### 7. Launch Developer Workbench & API
```powershell
.\.venv\Scripts\python.exe -m uvicorn mutationgate.api:app --host 127.0.0.1 --port 3000
```
Open `http://127.0.0.1:3000` (API docs: `http://127.0.0.1:3000/docs`).

---

## Architecture Pipeline

```text
Approved Repo (pallets/click @ cf19179e8e2fd54c601378cec9e0d21bb12b6fb1)
  │
  ▼  1. INGEST & VALIDATE (mutationgate/ingestion.py) — Python ast.parse index, clean-tree & SHA check
  ▼  2. PLAN (mutationgate/planner.py) — Track 1 feature-only planner (no bug-fix tasks; 5 subsystems)
  ▼  3. SYNTHESIZE & PRE-FLIGHT (mutationgate/generators/repo_factory.py) — Isolated git diff + CliRunner tests
  ▼  4. HARBOR 0.25.0 EXPORT (mutationgate/harbor_exporter.py) — instruction.md, task.toml, Dockerfile, solution/, tests/
  ▼  5. HARBOR DOCKER GATE (scripts/validate_harbor_all.py) — nop (0.0) & oracle (1.0)
  ▼  6. TRIAD QUALITY GATE (mutationgate/quality_gate.py, mutation.py, oracleshield.py, agent_probe.py)
  ▼  7. WORKBENCH & EVIDENCE (mutationgate/api.py, workbench_ui.py, artifacts/)
```
