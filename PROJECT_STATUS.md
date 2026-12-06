# MutationGate — Project Status

**Project:** MutationGate (ProofForge team)  
**Hackathon:** Innodata AI Hackathon 2026 — Coding Task Factory (Challenge A)  
**Deadline:** December 6, 2026, 11:59 PM IST (Submission) | December 20, 2026 (Grand Finale, New Delhi)  
**Current Phase:** Phase 2.1 Complete (Backend Hardening, 9-View Workbench UI, Harbor 0.25.0 Resolver & Browser QA Verified)  

---

## Milestone Status

| Milestone | Status | Completed | Notes |
|---|---|---|---|
| **Research & Novelty Audit** | ✅ Complete | Nov 27 | All 12 research files + revised recommendation |
| **B-M1: Repository Ingestion** | ✅ Verified | Nov 28 | Ingestion, AST extraction, candidate tasks (`test_b_m1.py` 5/5 pass) |
| **B-M2: Task Specification** | ✅ Verified | Nov 28 | TaskSpec builder, 7 validator rules, JSON export (`test_b_m2.py` 10/10 pass) |
| **B-M3: Reference Solution** | ✅ Verified | Nov 28 | ReferenceSolution, SandboxExecutor, template generator (`test_b_m3.py` 8/8 pass) |
| **B-M4: Test Factory** | ✅ Verified | Nov 28 | Rule-based pytest generation, TestValidator (`test_b_m4.py` 9/9 pass) |
| **B-M5: Mutation Diagnostics** | ✅ Verified | Nov 28 | Bounded AST mutation, real mutant sandbox execution (`test_b_m5.py` 6/6 pass) |
| **B-M6: OracleShield Static Checks** | ✅ Verified | Nov 28 | 5 anti-cheating static semantic checks (`test_b_m6.py` 6/6 pass) |
| **B-M7: Agent Probe** | ✅ Verified | Nov 28 | Single-agent evaluation loop, quota/timeout guards (`test_b_m7.py` 4/4 pass) |
| **B-M8: Quality Gate (Triad)** | ✅ Verified | Nov 28 | Triad acceptance, auditable evidence package, Harbor export (`test_b_m8.py` 6/6 pass) |
| **B-M9: Calibration Pilot** | ✅ Verified | Nov 28 | 5-task pilot, Pearson $r$ / Spearman $\rho$, empirical scatter chart (`test_b_m9.py` 5/5 pass) |
| **B-M10: Dashboard & API** | ✅ Verified | Nov 28 | FastAPI backend, REST endpoints, SPA Web UI dashboard (`test_b_m10.py` 7/7 pass) |
| **B-M11: Final Demo Packaging** | ✅ Ready | Nov 28 | Live demo scripts, Judge Q&A guide, submission package |

**Total Test Suite Verification:** **113 passed** (`pytest mutationgate -q`, 0 failed, 0 skipped; up from 68 in the initial Nov 28 milestone baseline).

---

## B-M8 Summary: Triad Quality Gate & Harbor Export ✅

### Implemented Components
**`mutationgate/quality_gate.py`** — Triad Quality Gate Orchestrator:
- Integrates three orthogonal, non-circular signals:
  1. **Signal 1 (Mutation Diagnostics)**: Test suite fault detection sensitivity ($S \ge \text{min\_mutation\_score}$).
  2. **Signal 2 (OracleShield)**: AST static semantic checks against trivial pass, hardcoded answers, test monkeypatching, and contradiction.
  3. **Signal 3 (Agent Probe Telemetry)**: Single-agent empirical solvability without multi-agent token burn.
- **Decision Engine**: `TriadGateDecision.ACCEPTED`, `REJECTED`, or `FLAGGED`.
- **Evidence Packaging**: `result.to_dict()` produces fully auditable JSON tracing every mutant killed/survived and every static check.
- **Harbor Task Schema Export**: `result.to_harbor_task()` exports valid Harbor (`harbor-task-v1`) and Terminal-Bench compatible benchmarks.

---

## B-M9 Summary: Calibration Pilot ✅

### Implemented Components
**`mutationgate/calibration.py`** — Empirical Calibration Engine:
- **`CalibrationPool`**: 5 representative domain tasks spanning math, strings, data structures, validation, and algorithms.
- **Statistical Analyzers**:
  - Exact Pearson correlation coefficient $r$.
  - Exact Spearman rank correlation coefficient $\rho$.
  - Explicit objective thesis interpretation (disclaims mutation score as sole difficulty proxy).
- **Publication Chart Generator**: `generate_calibration_chart()` produces publication-grade Matplotlib scatter plot.
- **Generated Artifacts**:
  - `artifacts/calibration_evidence.json` (Structured pilot data points and correlation analysis)
  - `artifacts/calibration_plot.png` (High-resolution scatter plot)

---

## B-M10 Summary: FastAPI Backend & Interactive Web UI Dashboard ✅

### Implemented Components
**`mutationgate/api.py`** — Full-Stack API and Single-Page Application:
- **REST Endpoints**:
  - `GET /api/health` — Verifies system status and all 10 milestones.
  - `POST /api/ingest` — Ingests repositories or presets, returning AST metadata and candidate tasks.
  - `POST /api/quality-gate/evaluate` — Runs full Triad Quality Gate on any specification, solution, and test suite.
  - `GET /api/calibration/summary` — Serves calibration statistics and empirical findings.
  - `GET /api/calibration/chart` — Delivers live PNG plot of calibration curve.
  - `GET /` — Serves responsive dark-mode SPA dashboard with real-time diagnostic cards, code studio, candidate selector, and one-click Harbor/Evidence JSON download.

---

## Checkpoint Log

| Date | Milestone | Action | Result |
|---|---|---|---|
| Nov 27 | Research | Completed all research + novelty audit | ✅ |
| Nov 27 | B-M1 | Implemented RepositoryIngestor | ✅ |
| Nov 28 | Baseline | Stabilized Windows/POSIX test runners & fixtures | ✅ |
| Nov 28 | B-M2 | Implemented TaskSpec + 7-Rule Validator | ✅ |
| Nov 28 | B-M3 | Implemented ReferenceSolution & SandboxExecutor | ✅ |
| Nov 28 | B-M4 | Implemented TestFactory & TestValidator | ✅ |
| Nov 28 | B-M5 | Overhauled MutationRunner & sandbox execution | ✅ |
| Nov 28 | B-M6 | Fixed monkeypatch detection in OracleShield | ✅ |
| Nov 28 | B-M7 | Fixed variable scoping in AgentProbe | ✅ |
| Nov 28 | B-M8 | Built Triad Quality Gate & Harbor exporter | ✅ |
| Nov 28 | B-M9 | Built Calibration Engine & generated artifacts | ✅ |
| Nov 28 | B-M10 | Built FastAPI backend, REST API & Web Dashboard | ✅ |
| **Nov 28** | **Full Suite** | **68/68 Tests Passing across B-M1–B-M10 (expanded to 113/113 in final release)** | ✅ **100%** |
