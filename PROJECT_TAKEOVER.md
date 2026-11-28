# INNODATA HACKATHON 2026 — PROJECT TAKEOVER & RECOVERY AUDIT

**Project Name:** MutationGate (ProofForge Team)  
**Hackathon:** Innodata AI Hackathon 2026 — Challenge A: Coding Task Factory  
**Takeover Date:** November 28, 2026  
**Auditor:** Antigravity Engineering & Hackathon Strategy Team  
**Authoritative Status:** BASELINE VERIFIED (Phase 0 Audit Complete)

---

## 1. EXECUTIVE CONTEXT & TAXONOMY

All findings below are classified under strict evidence tags:
- `[VERIFIED]`: Confirmed directly through inspection of filesystem, code lines, environment variables, or tool execution.
- `[INFERRED]`: Strongly supported by contextual evidence or architectural design documents, pending direct end-to-end execution.
- `[UNKNOWN]`: Unresolved questions requiring investigation or user clarification.

---

## 2. PROJECT ESSENTIALS

| Field | Detail | Classification |
|---|---|---|
| **Hackathon** | Innodata AI Hackathon 2026 | `[VERIFIED]` |
| **Challenge Track** | Challenge A: Coding Task Factory | `[VERIFIED]` |
| **Project Name** | MutationGate | `[VERIFIED]` |
| **Target User** | AI benchmark creators (SWE-bench, Harbor), enterprise AI evaluation teams, software QA engineers evaluating coding agents | `[VERIFIED]` |
| **Core Problem** | Creating realistic, leak-free, verified coding tasks for LLM evaluation without relying on flawed "LLM-as-a-judge" circular reasoning or fragile manual curation | `[VERIFIED]` |
| **Proposed Solution** | Automated repo-to-task pipeline featuring an adaptive **Triad Quality Gate** (Mutation Diagnostics + OracleShield Static Checks + Agent Probe) and an **Empirical Calibration Curve** | `[VERIFIED]` |
| **Key Innovation Claim** | Empirical calibration of test suite quality (mutation score) against real agent outcomes (pass@1/retries), backed by independent static anti-cheating verification | `[VERIFIED]` |
| **Hard Deadline** | December 6, 2026, 11:59 PM IST (Submission); December 20, 2026 (Grand Finale, New Delhi) | `[VERIFIED]` |

---

## 3. GIT & WORKSPACE AUDIT

- **Git Repository State:** `[VERIFIED]` **CRITICAL FINDING**: The directory `C:\Users\Alence\Downloads\Hackathons\Innodata AI Hackathon\Innodata AI Hackathon` is **NOT** a Git repository (`fatal: not a git repository`). No `.git` directory exists. No commit history or remote origin is configured.
- **Python Runtime:** `[VERIFIED]` Python 3.12.10 (win32) with system libraries including `pytest` (9.1.1), `fastapi` (0.141.1), `uvicorn` (0.34.0), `pydantic` (2.13.5), `docker` (7.1.0), `GitPython` (3.1.50), `httpx` (0.28.1), `requests` (2.34.2).
- **Frontend Stack:** `[VERIFIED]` **CRITICAL FINDING**: No frontend code exists in the workspace. No `package.json`, `node_modules`, React app, Vite, or Next.js code is present.
- **Configuration & Environment:** `[VERIFIED]` No `.env`, `requirements.txt`, or `pyproject.toml` exists in the workspace root.

---

## 4. WHAT CLAUDE COMPLETED VS. WHAT CLAUDE CLAIMED

An honest audit of `PROJECT_STATUS.md` reveals a significant divergence between documented claims and actual filesystem reality:

| Component / Milestone | Claude's Documented Claim | Verified Reality in Filesystem | Status |
|---|---|---|---|
| **Research & Novelty Audit** | 11 research files + revised recommendation complete | All 12 markdown files exist in `research/` with high intellectual depth | `[VERIFIED]` Complete |
| **B-M1: Repository Ingestion** | Implemented `ingestion.py`, 5/5 tests passing | Code exists (`ingestion.py`); tests fail due to hardcoded Linux `/tmp` paths | `[VERIFIED]` Partial / Platform Broken |
| **B-M2: Task Specification** | Implemented `specification.py`, 10/10 tests passing | Code exists (`specification.py`); 7/10 tests pass, 3 fail on missing `/tmp` fixtures | `[VERIFIED]` Partial / Platform Broken |
| **B-M3: Reference Solution** | Implemented `reference_solution.py`, 5+ tests passing | Code exists (`reference_solution.py`); **test file `test_b_m3.py` DOES NOT EXIST** | `[VERIFIED]` Partial / Missing Tests |
| **B-M4: Test Factory** | Implemented `test_factory.py`, 9/9 tests passing | Code exists (`test_factory.py`); `test_b_m4.py` fails on collection (`NameError: Tuple`) | `[VERIFIED]` Broken Syntax |
| **B-M5: Mutation Diagnostics** | Implemented `mutation.py`, 3+ tests passing | Code exists (`mutation.py`); **test file `test_b_m5.py` DOES NOT EXIST** | `[VERIFIED]` Partial / Missing Tests |
| **B-M6: OracleShield Checks** | Implemented `oracleshield.py`, tests passing | Code exists (`oracleshield.py`); **test file `test_b_m6.py` DOES NOT EXIST** | `[VERIFIED]` Partial / Missing Tests |
| **B-M7: Agent Probe** | Marked "Next / Starting" | Code exists (`agent_probe.py`); no `test_b_m7.py`; execution loop is a mock/subprocess | `[VERIFIED]` Partial Prototype |
| **B-M8: Quality Gate Triad** | Marked "Pending" | Not started; no code file exists | `[VERIFIED]` Missing |
| **B-M9: Calibration Pilot** | Marked "Pending" | Not started; no batch script exists | `[VERIFIED]` Missing |
| **B-M10: Dashboard** | Marked "Pending" | Not started; no frontend or API routes exist | `[VERIFIED]` Missing |
| **B-M11: Final Integration** | Marked "Pending" | Not started | `[VERIFIED]` Missing |

---

## 5. TECHNICAL & ARCHITECTURAL AUDIT OF CODEBASE

### A. Core Modules (`mutationgate/`)
1. **`ingestion.py`** (373 lines):
   - Implements `RepositoryIngestor`, `RepoMetadata`, `CandidateTask`.
   - AST extraction of module-level functions, class definitions, and class methods.
   - Detects test gaps and planned features from README.
   - `[VERIFIED]` Functional logic, but `_clone_repository` requires external `git` executable.
2. **`specification.py`** (622 lines):
   - Implements `TaskSpec`, `TaskSpecValidator`, `TaskSpecBuilder`.
   - 7 validation rules: required fields, ambiguity detection (regex for vague terms), scope bounds, repo grounding, solvability, consistency, testability.
   - `[VERIFIED]` Excellent data structures; pure Python validation logic is sound.
3. **`reference_solution.py`** (436 lines):
   - Implements `ReferenceSolution`, `SandboxExecutor`, `TemplateSolutionGenerator`, `ReferenceSolutionGenerator`.
   - Executes code in isolated temporary directories with timeout guards.
   - `[VERIFIED]` Current generator relies purely on templates/stubs (`NotImplementedError`); no live LLM synthesis integrated yet.
4. **`test_factory.py`** (630 lines):
   - Implements `TestFactory`, `TestCase`, `TestSuite`, `TestValidator`.
   - Synthesizes rule-based pytest code mapped to acceptance criteria.
   - `[VERIFIED]` Functional template/rule-based test synthesizer; requires clean requirement strings.
5. **`mutation.py`** (410 lines):
   - Implements `MutationRunner`, `MutationConfig`, `MutationResult`.
   - Custom bounded rule-based AST/regex mutator for arithmetic, conditionals, and return values.
   - Calculates mutation score ($0.0 - 1.0$) and embeds mandatory diagnostic disclaimers.
   - `[VERIFIED]` Clean bounded implementation avoiding heavy CosmicRay dependencies.
6. **`oracleshield.py`** (494 lines):
   - Implements `OracleShield` with 5 static semantic checks:
     1. `check_hardcoded_expected_values`
     2. `check_monkeypatching`
     3. `check_skipped_assertions`
     4. `check_suspicious_behavior`
     5. `check_contradictions`
   - `[VERIFIED]` Fast, deterministic regex/AST checks with zero external API overhead.
7. **`agent_probe.py`** (279 lines):
   - Implements `AgentProbe`, `AgentProbeConfig`, `AgentProbeResult`.
   - Probes single-agent execution in a temporary directory sandbox.
   - `[VERIFIED]` Currently executes local `python -m unittest test_solution` rather than calling an external LLM agent API; token counts are estimated from code length.

---

## 6. CRITICAL BUGS & ROADBLOCKS IDENTIFIED

1. **Test Portability & Missing Fixtures (`test_b_m1.py`, `test_b_m2.py`)**:
   - Tests attempt to open `/tmp/test_python_repo` and `/tmp/test_python_repo2`. These were ephemeral paths on a remote Linux container that do not exist on Windows, causing `ValueError: Repository path does not exist`.
   - *Fix:* Create a dedicated `tests/fixtures/` or self-contained temporary repo fixture generator using `tempfile.TemporaryDirectory()`.
2. **Syntax Error in `test_b_m4.py`**:
   - Line 17 uses `Tuple[TaskSpec, RepositoryIngestor]` without importing `Tuple` from `typing`.
   - *Fix:* Add `from typing import Tuple` or use built-in `tuple[...]` (Python 3.12+).
3. **Missing Test Suites**:
   - `test_b_m3.py`, `test_b_m5.py`, `test_b_m6.py`, and `test_b_m7.py` were documented as completed in `PROJECT_STATUS.md` but are completely absent from the filesystem.
   - *Fix:* Implement real unit and integration tests for these components.
4. **No Git Version Control**:
   - The project is not initialized with git, presenting high risk of unrecoverable data loss or untracked changes.
   - *Fix:* Initialize git repository locally.
5. **Absence of API & User Interface**:
   - Hackathon judging criteria allocate 25% to Working Implementation and 15% to Practical Impact & Clarity. Without a working UI or FastAPI dashboard, live demonstration at the finals is severely undermined.
   - *Fix:* Build a clean FastAPI backend with interactive endpoints and a tailored, high-density Web UI.

---

## 7. RESEARCH & COMPETITION STRATEGY EVALUATION

- **Official Challenge:** Innodata AI Hackathon — Challenge A: Coding Task Factory.
- **Judging Rubric:**
  1. Working Implementation (25%)
  2. Accuracy & Validation (25%)
  3. Meaningful Variation (20%)
  4. Originality & Engineering Depth (15%)
  5. Practical Impact & Clarity (15%)
- **Strategic Verdict:**
  - The revised strategy ([09_FINAL_RECOMMENDATION_REVISED.md](file:///c:/Users/Alence/Downloads/Hackathons/Innodata%20AI%20Hackathon/Innodata%20AI%20Hackathon/research/09_FINAL_RECOMMENDATION_REVISED.md)) is **exceptionally strong** and directly targets the 25% Accuracy & Validation scoring lever.
  - The primary strategic hazard is **Meaningful Variation (20%)**: if the factory only generates simplistic arithmetic or calculator tasks, judges will downgrade the submission.
  - The secondary hazard is **Lack of UI / Visual Polish (15%)**: enterprise evaluation platforms need clean, visual diagnostic reporting.

---

## 8. RECOMMENDED CONTINUATION PLAN

### Step 1: Foundation & Stability (Immediate)
- Initialize Git repository and commit current baseline files.
- Fix broken test suite: fix `test_b_m4.py` syntax, create self-contained cross-platform fixtures for `test_b_m1.py` and `test_b_m2.py`.
- Recreate missing test files (`test_b_m3.py`, `test_b_m5.py`, `test_b_m6.py`, `test_b_m7.py`) to verify all modules run cleanly.

### Step 2: Core Engineering & Triad Integration (B-M7 & B-M8)
- Enhance `agent_probe.py` to support real model calls via LiteLLM/Groq/Anthropic/Gemini with fallback to local execution.
- Implement `quality_gate.py` (B-M8): Assemble the Triad Gate (Mutation Diagnostics + OracleShield Static Checks + Agent Probe) with clear accept/reject decision logic and evidence generation.

### Step 3: Empirical Calibration & Variation (B-M9)
- Build the batch calibration runner (`calibration.py`): Run task batches, calculate mutation scores and agent solve outcomes, and generate empirical correlation plots.
- Expand task generator patterns beyond basic calculator stubs to support realistic data structures, API endpoints, and multi-file logic.

### Step 4: Backend API & Tailored UI (B-M10)
- Build a lightweight FastAPI server wrapping the pipeline.
- Implement a dedicated, professional dashboard (not generic SaaS boilerplate) for inspecting repositories, viewing task specs, watching the Triad Gate in real time, and exporting Harbor/SWE-bench JSON.

### Step 5: Submission & Demo Package (B-M11)
- Produce end-to-end demo script, judge Q&A defense document, and export verification artifacts.
