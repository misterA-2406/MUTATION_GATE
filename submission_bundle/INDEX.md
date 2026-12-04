# MutationGate — Track 1 Competition Submission Bundle

**Team:** ProofForge  
**Competition:** Innodata AI Hackathon 2026 — Track 1: Coding Task Factory  
**Target Repository:** `pallets/click` (`8.5.1`, `base_commit`: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)  

---

## Folder Structure

### `docs/` — Documentation & Audit Trail
- `docs/README.md` — Setup, installation, and reproduction commands.
- `docs/PROJECT_OVERVIEW.md` — Technical architecture, models/tools, task variation strategy, and limitations.
- `docs/engineering/` — Gate 1–6 engineering reports, `IMPLEMENTATION_BASELINE.md`, `REQUIREMENTS_TRACEABILITY.md`, `TECHNICAL_DECISIONS.md`, `REPOSITORY_ANALYSIS_DESIGN.md`, `TASK_GENERATION_DESIGN.md`, `SESSION_HANDOFF.md`.
- `docs/audit/` — All 13 pre-implementation technical audit reports (`01_EXECUTIVE_AUDIT.md` through `13_FINAL_COMPETITION_READINESS_REPORT.md`).
- `docs/submission/` — `DEMO_SCRIPT.md`, `FINAL_SUBMISSION_CHECKLIST.md`, `JUDGE_QA.md`.

### `artifacts/` — Generated Tasks & Validation Evidence
- `artifacts/generated_tasks/` — All 5 **Harbor 0.25.0** Click task packages (`instruction.md`, `task.toml`, `environment/Dockerfile`, `solution/fix.patch`, `solution/solve.sh`, `tests/`).
- `artifacts/harbor_validation/` — `summary.json` (`5/5` NOP `0.0`, `5/5` Oracle `1.0`) plus per-task `nop_cli.log`, `oracle_cli.log`, `reward.txt`, and `result.json`.
- `artifacts/triad/` — `summary.json` (`5/5 ACCEPTED`) + per-task Triad diagnostics (repo-aware mutation scores, OracleShield, `naive_baseline` AgentProbe).
- `artifacts/task_variation_report.json` — Comparison of all 5 Click tasks across subsystems, APIs, patches, and pre/post-patch test results.
- `artifacts/security/security_report.json` — Security & leak-free verification (`all_passed: true`).
- `artifacts/calibration_evidence.json`, `calibration_plot.png`, `redteam_report.*`, `repeatability_report.json`, `variation_report.json`, `variation_plot.png`.
