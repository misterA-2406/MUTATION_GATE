# MutationGate — Final Release Checklist

- [x] **Phase 0:** Complete system audit written to `engineering/FINAL_SYSTEM_AUDIT.md`.
- [x] **Phase 1:** Canonical `scripts/setup_click_repo.py` created and verified (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).
- [x] **Phase 1:** Dependencies pinned in `requirements.txt`, `requirements-harbor.txt`, and `pyproject.toml` (Python `3.12.10`).
- [x] **Phase 1:** `Dockerfile`, `.dockerignore`, and `.github/workflows/ci.yml` updated for clean-checkout reproducibility.
- [x] **Phase 2:** `AgentProbe` `llm` mode fixed to call live OpenAI-compatible API without falling back to `solution_code`.
- [x] **Phase 2:** `scripts/run_triad_gate5.py` updated to inspect patch-touched AST Python definitions (`5/5 ACCEPTED`).
- [x] **Phase 3:** Real Track 1 API orchestration (`POST /api/track1/plan`, `POST /api/track1/run`, `GET /api/jobs/{job_id}`, `POST /api/track1/tasks/{task_id}/validate-harbor`) and UI controls wired.
- [x] **Phase 4:** Security hardening (`mutationgate/security.py`: SSRF/DNS/allowlist, git hook/symlink disable, secret redaction, optional `MUTATIONGATE_API_TOKEN`, localhost CORS defaults).
- [x] **Phase 5:** Evidence paths normalized to POSIX relative paths (`artifacts/harbor_validation/summary.json`), `task_variation_report.json` reconciled, `submission_bundle/artifacts/` synced, and `engineering/FINAL_VERIFICATION_MANIFEST.json` generated.
- [x] **Phase 6:** Lightweight SQLite persistence (`mutationgate/storage.py` -> `artifacts/mutationgate.db`) integrated into `api.py`.
- [x] **Phase 7:** Full local test suite, hardening/integration tests, clean Docker build & container test run, and CI-equivalent checks executed after final edits.
