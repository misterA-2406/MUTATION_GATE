# MutationGate — Adaptive Triad Quality Gate & Track 1 Coding Task Factory

**Team ProofForge** | Innodata AI Hackathon 2026 — Track 1: Coding Task Factory

MutationGate transforms an approved, pinned software repository (`pallets/click` `8.5.1`, `base_commit`: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`) into five distinct, repository-grounded feature-development task packages in **Harbor 0.25.0** format, qualified by the **Adaptive Triad Quality Gate** and verified inside Docker containers via Harbor `nop` (`0.0`) and `oracle` (`1.0`).

- **Walkthrough Video:** [Watch on YouTube](https://youtu.be/I4hjhGp2ODs) | Local recording: [demo/MutationGate_Full_Demo.mp4](demo/MutationGate_Full_Demo.mp4)

### Adaptive Triad Quality Gate
1. **MutationRunner:** Injects AST faults into reference implementations to measure test-suite fault-detection precision and expose weak assertions.
2. **OracleShield:** Performs static AST & anti-cheat checks on reference patches and tests (hardcoded expected values, monkeypatching, skipped assertions, suspicious behaviour).
3. **AgentProbe:** Evaluates solver separation (`naive_baseline` deterministic stub by default; optional live LLM evaluation via `MUTATIONGATE_LLM_API_KEY`).

### 5 Curated Track 1 Tasks (`pallets/click` 8.5.1) — Validated by Automated Gate
The five Track 1 tasks below are a **curated feature blueprint catalogue** (`mutationgate/generators/repo_factory.py`) applied to the pinned `pallets/click` commit and validated end-to-end by an **automated verification pipeline** (isolated git diff extraction, pre-flight `fail -> pass` & 3x flakiness checks, Harbor `0.25.0` packaging, Docker `nop`/`oracle` validation, AST mutation testing, and OracleShield static checks). *(Optional dynamic LLM task synthesis in `mutationgate/generators/repo_grounded.py` requires `MUTATIONGATE_LLM_API_KEY` and was not used for these 5 tasks.)*

1. `track1_types_new_param_type_42` — Add `click.ByteSize` (`ByteSizeParamType`) parameter type for human-readable byte sizes (`mutation_score: 0.417`, `5/12` killed).
2. `track1_core_cli_option_rule_143` — Add mutually exclusive option support via `Option(conflicts_with=...)` (`mutation_score: 1.0`, `1/1` killed).
3. `track1_core_group_hook_244` — Add `Group.pre_invoke()` lifecycle hook before subcommand execution (`mutation_score: 0.667`, `6/9` killed).
4. `track1_decorators_help_introspection_345` — Add `click.help_json_option` decorator for structured JSON CLI help output (`mutation_score: 0.5`, `4/8` killed).
5. `track1_core_context_lifecycle_446` — Add `Context(default_map_file=...)` for JSON/TOML configuration defaults (`mutation_score: 1.0`, `3/3` killed).

> **Gate Threshold Note (`0.417` `ACCEPTED` vs. `FLAGGED`):** `scripts/run_triad_gate5.py` uses a strict binary acceptance threshold (`mutation_score >= 0.40`, `flag_margin = 0.0`) once Harbor `nop=0.0` / `oracle=1.0` passes, which is why `track1_types_new_param_type_42` (`0.417`) is `ACCEPTED` in `artifacts/triad/summary.json`. In standalone/interactive runs, `QualityGate.evaluate()` (`mutationgate/quality_gate.py`) applies `QualityGateConfig.flag_margin = 0.10`, flagging scores in `[0.40, 0.50)` as `FLAGGED` (`DT_FLAGGED_BORDERLINE_MUTATION`) for manual review.

---

## Quickstart & Reproducibility

### One-Command Docker Quickstart (Linux / macOS / Windows)
```bash
docker build -f Dockerfile.render -t mutationgate . && docker run --rm -p 10000:10000 -e MUTATIONGATE_API_TOKEN=demo mutationgate
```
Open `http://127.0.0.1:10000` (Evidence Mode + API Mode; pass `-H "X-MutationGate-Token: demo"` for protected endpoints). For live Harbor `0.25.0` container validation (`harbor run`), use the local Python + Docker setup below.

### One-Command Local Setup (Linux / macOS)
```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/python scripts/setup_click_repo.py && .venv/bin/pytest mutationgate -q
```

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
.\.venv\Scripts\python.exe -m pytest mutationgate -q   # 113 passed
```

### 7. Launch Developer Workbench & API
```powershell
.\.venv\Scripts\python.exe -m uvicorn mutationgate.api:app --host 127.0.0.1 --port 3000
```
Open `http://127.0.0.1:3000` (API docs: `http://127.0.0.1:3000/docs`).
- **Workbench Features:** 9-view SPA (`01 Command Centre` through `09 Settings`), `Evidence Mode` vs. `Live Mode` toggle, 9-node keyboard-accessible Interactive Verification Graph, Harbor `0.25.0` Package Inspector, Forensic Evidence Vault, Calibration Lab, and 10-scene **Start Judge Demo** tour.
- **Public / Render Deployment (Optional Showcase):** See [render.yaml](render.yaml), [Dockerfile.render](Dockerfile.render), and [engineering/RENDER_DEPLOYMENT_INSTRUCTIONS.md](engineering/RENDER_DEPLOYMENT_INSTRUCTIONS.md). Set `MUTATIONGATE_PUBLIC_MODE=1`, `MUTATIONGATE_API_TOKEN`, and `MUTATIONGATE_DB_PATH=/var/data/mutationgate.db` for exposed deployments. Note: Harbor Docker validation returns `503` on Render (no Docker-in-Docker); full Harbor validation runs locally with Docker.
- **Track 1 Foundation:** `pallets/click` (`8.5.1`, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`) is the sole Track 1 starter repository for this submission.

---

## Architecture Pipeline

```text
Approved Repo (pallets/click @ cf19179e8e2fd54c601378cec9e0d21bb12b6fb1)
  │
  ▼  1. INGEST & VALIDATE (mutationgate/ingestion.py, security.py, profiles.py) — AST index, SSRF/commit guards
  ▼  2. PLAN (mutationgate/planner.py) — Track 1 feature-only planner (5 subsystems) + general AST planner
  ▼  3. SYNTHESIZE & PRE-FLIGHT (mutationgate/generators/repo_factory.py, repo_grounded.py) — Isolated git diff + tests
  ▼  4. HARBOR 0.25.0 EXPORT (mutationgate/harbor_exporter.py) — instruction.md, task.toml, Dockerfile, solution/, tests/
  ▼  5. HARBOR DOCKER GATE (scripts/validate_harbor_all.py, harbor_artifacts.py) — nop (0.0) & oracle (1.0)
  ▼  6. TRIAD QUALITY GATE (mutationgate/quality_gate.py, mutation.py, oracleshield.py, agent_probe.py)
  ▼  7. WORKBENCH, SQLITE & EVIDENCE (mutationgate/api.py, workbench_ui.py, storage.py, artifacts/)
```

---

## Submission Deliverables, Tools & Model Declaration

- **Walkthrough Demo & Captions:** [YouTube Walkthrough](https://youtu.be/I4hjhGp2ODs) | [demo/MutationGate_Full_Demo.mp4](demo/MutationGate_Full_Demo.mp4) (`1920x1080`, narrated with burned-in captions) and [demo/MutationGate_Captions.srt](demo/MutationGate_Captions.srt)
- **Harbor `0.25.0` Task Packages & Validation Logs:** `artifacts/generated_tasks/` and `artifacts/harbor_validation/summary.json` (`5/5 PASS`, `nop=0.0`, `oracle=1.0`)
- **Technical & Engineering Documentation:** [docs/](docs/) and [engineering/](engineering/)
- **Declared Tools & Models:**
  - **Runtime & Validation:** Python `3.12`, FastAPI + Uvicorn, `pytest`, Docker, Harbor CLI `0.25.0`
  - **Adaptive Triad:** AST mutation engine (`mutationgate/mutation.py`), static AST OracleShield (`mutationgate/oracleshield.py`), and `AgentProbe` (`naive_baseline` deterministic stub by default; optional live LLM evaluation via `MUTATIONGATE_LLM_API_KEY` / `OPENAI_API_KEY` using OpenAI-compatible API)
  - **Demo Recording:** Microsoft Edge headless CDP, Windows `System.Speech` (`Microsoft David Desktop`), and FFmpeg `9.0.2` (`scripts/record_demo.py`)
