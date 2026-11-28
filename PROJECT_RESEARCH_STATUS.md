# INNODATA AI HACKATHON 2026 — RESEARCH STATUS & DASHBOARD

**Status:** COMPLETED (Phase 1: Deep Research & Innovation Discovery + Novelty Audit)  
**Date:** November 27, 2026  
**Target Submission Deadline:** December 6, 2026, 11:59 PM IST  

---

## 1. RESEARCH COMPLETION TRACKER

| File | Title / Topic | Status | Lead / Agent |
|---|---|---|---|
| `00_HACKATHON_INTELLIGENCE.md` | Hackathon Rules, Judging Criteria, Timeline & Rules | Completed | Main Agent |
| `01_CODING_TASK_FACTORY_RESEARCH.md` | SWE-bench, Code Generation, Mutation & Validation | Completed | Agent 1 (Coding Research) |
| `02_VISUAL_TASK_FACTORY_RESEARCH.md` | Synthetic Visuals, Chart Benchmarks & Ground Truth | Completed | Agent 2 (Visual Research) |
| `03_EXISTING_SOLUTIONS_AND_BENCHMARKS.md` | Competitor, Benchmark & Paper Inventory (20+ items) | Completed | Agents 1 & 2 & Main |
| `04_INNOVATION_HYPOTHESES.md` | 10 Technical Innovation Concepts & Architecture | Completed | Agent 3 & Main |
| `05_CONCEPT_COMPARISON.md` | 5-Dimensional Decision Matrix & Sensitivity Analysis | Completed | Main Agent |
| `06_TECHNICAL_FEASIBILITY.md` | Tech Stack, Feasibility, API Budget & Local Runs | Completed | Main Agent |
| `07_EXPERIMENT_AND_VALIDATION_PLAN.md` | Empirical Proof, Mutation Metrics & Baselines | Completed | Main Agent |
| `08_RISKS_AND_KILL_CRITERIA.md` | Risk Matrix, Failure Modes & Kill Criteria | Completed | Main Agent |
| `09_FINAL_RECOMMENDATION.md` | Initial Strategic Recommendation (Questions A-L) | Superseded | Main Agent |
| `09_FINAL_RECOMMENDATION_REVISED.md` | **Revised Final Recommendation (Post-Novelty Audit)** | **Authoritative** | Main Agent |
| `SOURCES.md` | Academic, GitHub & Documentation Bibliography | Completed | All Agents |

---

## 2. KEY HACKATHON PARAMETERS

- **Challenge A — Coding Task Factory:** Generate software tasks, requirements, reference solution, tests, independent validation, variation, AI evaluation.
- **Challenge B — Visual Task Factory:** Generate synthetic visual tasks, questions, deterministic ground truth, visual reasoning eval, variation.
- **Evaluation Criteria Weights:**
  - Working Implementation (25%)
  - Accuracy & Validation (25%)
  - Meaningful Variation (20%)
  - Originality & Engineering (15%)
  - Practical Impact & Clarity (15%)

---

## 3. REVISED RECOMMENDATION STATUS (POST-NOVELTY AUDIT)

- **Recommended Track:** **Coding Task Factory** — Evidence-backed for highest overall score across all five judging criteria.
- **Recommended Concept:** **MutationGate** — Mutation-Validated Task Forge for AI Coding Evaluation.
- **Why (Revised):** Mutation testing provides a *diagnostic signal* for test-suite fault detection. We do **not** equate mutation score with task difficulty. Instead, we run a **calibration experiment** measuring correlation between mutation score and actual agent outcomes. The quality gate is a **triad**: mutation diagnostics + static semantic checks (OracleShield) + live agent probe. The primary evidence artifact is the calibration experiment itself.

### What Changed from Initial Recommendation

| Initial Claim | Revised Position |
|---|---|
| "First to combine mutation testing + test hardening + difficulty scoring" | **Not novel.** SWE-Mutation, SEBGen, MuTAP, SWE-Bench++, ESEM 2026 test-aware mutants all cover overlapping mechanisms. |
| "Mutation score = task difficulty" | **False.** Mutation score measures test-suite fault detection effectiveness. We calibrate it against agent outcomes experimentally. |
| "70% mutation threshold ensures quality" | **Arbitrary.** Replaced with **adaptive triad quality gate**: mutation diagnostics + OracleShield static checks + agent probe. |
| "Independent verification via mutation testing" | **Insufficient.** Mutation testing shares reference impl assumptions. Added **OracleShield** (static semantic checks) and **cross-validated agent evaluation** as independent signals. |
| "Test hardening loop is our innovation" | **MuTAP (2023) does this.** We apply it at repo-task level with independent verification triad. |

### Our Defensible Contribution

Three integrated engineering choices, not a new mechanism:
1. **Calibration over assumption** — Empirical correlation experiment between mutation score and agent pass@1; publish result regardless of outcome.
2. **Independent verification triad** — Three orthogonal quality signals; task passes only if all three accept.
3. **End-to-end vertical slice with evidence** — One complete auditable pipeline producing evidence package.

---

## 4. PRIOR ART MAP (KEY FINDINGS FROM NOVELTY AUDIT)

| System / Paper | Venue / Date | Overlap | Our Differentiation |
|---|---|---|---|
| **SWE-Mutation** (Sunny4Coding) | ACL 2026 Findings | Agentic mutant generation; evaluates LLM test suites on SWE-bench | We use mutation as *task-quality diagnostic* for newly generated tasks; calibration experiment |
| **SEBGen** (Huang et al.) | Electronics/MDPI Sep 2026 | Self-evolving repo→task; quality validator; difficulty adapter; LLM-as-judge | We calibrate difficulty against **real agents**, not LLM judge; add mutation diagnostics |
| **Test-Aware Mutant Gen** (Kiele et al.) | ESEM 2026 | LLM generates mutants that pass base tests but caught by oracle (87.7% HumanEval) | We use rule-based CosmicRay for diagnostics; LLM-aware mutants are future work |
| **MuTAP** (Fan et al.) | ScienceDirect 2024 | Surviving mutants → LLM prompt → better tests (function-level) | We apply at **repo-level task generation** with triad quality gate |
| **SWE-Bench++** (Vergopoulos et al.) | arXiv Dec 2025 | PR→task at scale (11K instances, 11 langs); env synthesis; QA pipeline | We are a **generation + calibration tool**, not a static benchmark dataset |
| **Harbor / Terminal-Bench** | Laude Institute 2025–26 | Evaluation harness, task registry, agent CLI | We **emit Harbor-compatible tasks** and run Terminal-Bench agents |

---

## 5. MVP SCOPE (VERTICAL SLICE — 9 DAYS)

| Day | Milestone | Deliverable |
|---|---|---|
| **Nov 28 (D1)** | Scaffold + Repo Ingestion | `clone → AST → feature candidates` on 3 test repos |
| **Nov 29 (D2)** | Ref Solution + Tests + Mutation | End-to-end: task → solution → tests → CosmicRay score |
| **Nov 30 (D3)** | Quality Gate Triad | OracleShield + Agent Probe + Mutation → accept/reject logic |
| **Dec 1 (D4)** | Dashboard + Integration | React UI shows task gen, quality gate, agent run |
| **Dec 2 (D5)** | Calibration Experiment | 50 tasks batch run; correlation plot; evidence JSON |
| **Dec 3 (D6)** | Polish + Demo Video | Record 7-min walkthrough; package submission |
| **Dec 4 (D7)** | Buffer / Fixes | Address critical bugs; ensure demo reliability |
| **Dec 5 (D8)** | Final QA | Full end-to-end run; verify all evidence exports |
| **Dec 6 (D9, 11:59 PM IST)** | **SUBMISSION** | Code + docs + video + research files |

---

## 6. EXPLICIT CLAIMS WE CAN SAFELY MAKE TO JUDGES

1. **"We built a repo-to-task pipeline that generates tasks with reference implementations and test suites, and validates them through three independent quality signals: mutation diagnostics, static semantic checks, and live agent probes."**
2. **"We ran a calibration experiment measuring the correlation between mutation score and actual AI agent solve rates on 50 generated tasks across 3 models. The result is [r=X]. This tells you whether mutation score is a usable difficulty proxy for our pipeline."**
3. **"Our quality gate rejects tasks that pass mutation testing but fail static checks for hardcoded constants or test monkeypatching, or that agents solve trivially."**
4. **"We emit Harbor-compatible task JSON and can evaluate with Terminal-Bench agents."**
5. **"Our system produces auditable evidence: every task includes mutation report, static check log, agent trajectory, and calibration data."**

---

## 7. CLAIMS WE MUST AVOID

| Forbidden Claim | Safe Alternative |
|---|---|
| "First to combine mutation testing with test generation" | "We integrate mutation diagnostics as one of three independent quality signals in a repo-to-task pipeline." |
| "Mutation score measures task difficulty" | "We experimentally calibrate mutation score against agent outcomes and publish the correlation." |
| "70% mutation threshold ensures quality" | "Our quality gate requires passing mutation diagnostics AND static checks AND agent probe — a triad." |
| "Our test hardening loop is novel" | "We apply mutation-guided test augmentation at the repo-task level with independent verification." |
| "We solve the benchmark contamination problem" | "We generate tasks from repos with quality gates; contamination risk is mitigated by not publishing static benchmarks." |

---

## 8. FINAL VERDICT: **PURSUE WITH CHANGES**

The core vertical slice (repo→task→mutation diagnostics→agent probe→calibration experiment) is technically sound, feasible in 9 days, and produces **honest, measurable evidence** — which is exactly what the judging criteria reward. The novelty is in **integration rigor and empirical calibration**, not mechanism invention. That is a defensible, winning position for a hackathon.

**Next Step:** Proceed to M1 (Repo Ingestion + Feature Mining scaffold) on Nov 28.

---

*Authoritative strategic document: `research/09_FINAL_RECOMMENDATION_REVISED.md`*