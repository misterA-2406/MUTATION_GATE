# 09 — Final Strategic Recommendation (REVISED — Post-Novelty Audit)

*Prepared: November 27, 2026*  
*Status: Research complete. Implementation NOT YET STARTED.*

---

## EXECUTIVE SUMMARY: WHAT CHANGED

| Previous Claim | Reality After Audit | Revised Position |
|---|---|---|
| "First to combine mutation testing + test hardening + difficulty scoring" | **False.** SWE-Mutation, SEBGen, MuTAP, SWE-Bench++, and ESEM 2026 test-aware mutants all cover overlapping ground. | We are **not first**. Our defensible contribution is **integration quality, independent verification rigor, and empirical calibration** — not mechanism novelty. |
| "Mutation score = task difficulty" | **False.** Mutation score measures *test-suite fault detection effectiveness*, not agent solve difficulty. | We will **not equate them**. We will *calibrate* mutation score against actual agent outcomes experimentally. |
| "70% mutation threshold" | Arbitrary; no citation supports this as a universal gate. | Replace with **adaptive, experimentally calibrated quality gate** with baseline comparison. |
| "Independent verification via mutation testing" | Mutation testing shares the same reference implementation assumptions as the tests. | **Strengthen independence**: Add static analysis checks, semantic requirement consistency, and cross-validated agent evaluation. |

---

## 1. PRIOR ART MAP — WHAT ALREADY EXISTS (2025–2026)

| System / Paper | Venue / Date | What It Does | Overlap with MutationGate |
|---|---|---|---|
| **SWE-Mutation** (Sunny4Coding) | ACL 2026 Findings (Jul 2026) | Agentic mutation generation (Locate→Mutation→Judge→Self-Play); 2,636 mutants from SWE-bench Verified + Multilingual; evaluates LLM test generation & repair. **Best model: 10.20% verification, 36.15% detection.** | **High.** Uses LLM-generated realistic mutants to evaluate test suites. Directly addresses "test quality via mutation." |
| **SEBGen** (Huang et al.) | Electronics/MDPI (Sep 2026) | Self-evolving benchmark generation from repos: quality validation, difficulty adaptation, evaluation protocol, LLM-as-judge. | **High.** Repo→task generation with quality gates, difficulty adaptation, self-evolution loop. |
| **Test-Aware Mutant Generation** (Kiele et al.) | ESEM 2026 (Oct 2026) | LLM generates mutants that pass base tests but are caught by oracle (EvalPlus). 87.7% (HumanEval) / 79.1% (MBPP) verified fault rates. Code: `codingWhale13/test-aware-mutants`. | **Medium.** LLM-driven mutant generation informed by existing tests — similar "feedback" principle to MuTAP. |
| **MuTAP** (Fan et al.) | ScienceDirect 2024 / arXiv 2023 | Surviving mutants → LLM prompt augmentation → improved test generation. Iterative loop. | **High.** Core mechanism of "surviving mutants guide LLM test generation" is identical to our proposed hardening loop. |
| **SWE-Bench++** (Vergopoulos et al.) | arXiv Dec 2025 | Scalable PR-to-task across 11 langs, 11,133 instances, 3,971 repos. 4-stage pipeline: sourcing → env synthesis → oracle extraction → QA. | **High.** End-to-end repo→task generation with quality assurance, multilingual. |
| **Harbor / Terminal-Bench** (Laude Institute) | 2025–2026 | Framework for evaluating agents; task registry; CLI agents (Claude Code, OpenHands). `harbor run --dataset terminal-bench@2.0 --agent claude-code`. | **Medium.** Evaluation harness and task format standard we should adopt. |

---

## 2. REVISED TRACK & CONCEPT

### A. Track Choice: **Coding Task Factory (Challenge A)** — **UNCHANGED**

**Rationale remains valid:**
- Deterministic code execution provides verifiable pass/fail
- Judging criteria align with code testing infrastructure
- Team stack (Python/FastAPI/React) is well-suited
- Visual track adds non-determinism from vision APIs we cannot control in 9 days

### B. Product Name: **MutationGate** — **UNCHANGED**

**But the pitch changes:**

| Old Pitch | Revised Pitch |
|---|---|
| "First to combine mutation testing + test hardening + difficulty scoring" | "A repo-to-task pipeline that **calibrates test quality against real agent outcomes** using mutation testing as a *diagnostic signal*, not a difficulty proxy." |

---

## 3. PRECISELY STATED INNOVATION

### What We Are NOT Claiming as Novel
- Mutation testing for test quality assessment (SWE-Mutation, standard practice)
- Surviving mutants → LLM test augmentation (MuTAP, 2023)
- LLM-generated realistic mutants (SWE-Mutation agentic framework; ESEM 2026 test-aware)
- Repo-to-task generation with quality gates (SEBGen, SWE-Bench++)
- Self-evolving difficulty adaptation (SEBGen)
- LLM-as-judge for task validation (SEBGen)

### Our Defensible Technical Contribution

**Three integrated engineering choices, not a new mechanism:**

1. **Calibration over assumption** — We do *not* assume mutation score = difficulty. We run a controlled experiment: generate N tasks, measure mutation score, run M agents, compute correlation. If correlation is weak (r < 0.4), we **publish the negative result** and use agent pass rate as the difficulty metric. The *calibration experiment itself* is the contribution.

2. **Independent verification triad** — Three *independent* quality signals, not one:
   - **Mutation score** (test-suite fault detection)
   - **Static semantic checks** (requirement consistency, no hardcoded constants, no test monkeypatching — OracleShield)
   - **Cross-validated agent evaluation** (multiple agents, fixed seeds, trajectory metrics)

   A task passes the quality gate only if *all three* signal acceptability. This reduces reliance on any single proxy.

3. **End-to-end vertical slice with evidence** — Instead of building many features, we build **one complete, auditable pipeline**: repo → task → reference impl → tests → mutation diagnostics → agent run → calibrated scorecard. The artifact is the *evidence package*, not the feature count.

---

## 4. CLOSEST EXISTING IMPLEMENTATIONS & WHAT THEY ALREADY DO

| System | What It Already Does | What We Add / Do Differently |
|---|---|---|
| **SWE-Bench++** | PR→task at scale (11K instances, 11 langs); env synthesis; oracle extraction; QA pipeline. | We are **not building a benchmark dataset**. We are building a **generation + calibration tool** that *produces* tasks with *measured* quality, not just *claimed* quality. |
| **SEBGen** | Self-evolving repo→task; quality validator; difficulty adapter; LLM-as-judge. | We **calibrate difficulty against real agents**, not an LLM judge. We add **mutation diagnostics** as an orthogonal signal. |
| **SWE-Mutation** | Agentic mutant generation; evaluates LLM test generation/repair on SWE-bench. | We use mutation as a **task-quality diagnostic** for *newly generated* tasks, not as a benchmark for *existing* test suites. |
| **MuTAP / Test-Aware** | Surviving mutants → LLM → better tests (function-level). | We apply the loop at **repo-level task generation** with **independent quality gates** (static + agent), not just mutation score. |
| **Harbor / Terminal-Bench** | Evaluation harness, task registry, agent CLI integration. | We **emit Harbor-compatible tasks** and can run Terminal-Bench agents. We are a *producer*, not the harness. |

---

## 5. ARCHITECTURE (MINIMAL VIABLE VERTICAL SLICE)

```
┌─────────────────────────────────────────────────────────────────┐
│                    MUTATIONGATE PIPELINE                         │
├─────────────────────────────────────────────────────────────────┤
│  1. REPO INGESTION                                              │
│     git clone → tree-sitter AST → feature opportunity mining    │
│     Output: structured "Challenge DNA" (requirements, deps)     │
├─────────────────────────────────────────────────────────────────┤
│  2. REFERENCE SOLUTION SYNTHESIS                                │
│     LLM generates solution from Challenge DNA                   │
│     Docker exec: verify solution compiles & passes trivial tests│
│     Iterative fix loop (max 3 retries)                          │
├─────────────────────────────────────────────────────────────────┤
│  3. TEST GENERATION                                             │
│     LLM generates pytest suite from requirements + solution     │
│     Optional: Hypothesis property-based tests                   │
├─────────────────────────────────────────────────────────────────┤
│  4. QUALITY GATE (TRIAD)                                        │
│     ┌─────────────┐  ┌─────────────┐  ┌─────────────┐           │
│     │ Mutation    │  │ Static      │  │ Agent       │           │
│     │ Diagnostics │  │ Semantic    │  │ Probe       │           │
│     │ CosmicRay   │  │ OracleShield│  │ Mini-SWE x2 │           │
│     │ score +     │  │ req check,  │  │ pass@1,     │           │
│     │ survivors   │  │ no cheat    │  │ retries     │           │
│     └─────────────┘  └─────────────┘  └─────────────┘           │
│     → Task ACCEPTED only if ALL THREE pass thresholds           │
├─────────────────────────────────────────────────────────────────┤
│  5. CALIBRATION EXPERIMENT (OFFLINE, BATCH)                     │
│     Generate 50 tasks → measure mutation scores → run 3 agents  │
│     → compute correlation(r) → publish calibration curve        │
├─────────────────────────────────────────────────────────────────┤
│  6. UI DASHBOARD (React)                                        │
│     Task registry | Live generation | Quality gate details      │
│     Agent run viewer | Calibration plot | Evidence export       │
└─────────────────────────────────────────────────────────────────┘
```

---

## 6. MVP SCOPE (WHAT WE BUILD IN 9 DAYS)

### Must-Have (Vertical Slice)

| Component | Description | Day Target |
|---|---|---|
| Repo ingestion + feature mining | Clone, AST parse, extract 3–5 candidate feature tasks | D1 |
| Reference solution synthesis + Docker verify | LLM generate → exec → retry loop | D1–D2 |
| Test generation | LLM pytest from reqs + solution | D2 |
| Mutation diagnostics | CosmicRay run; extract score + surviving mutants | D2–D3 |
| Static semantic checks (OracleShield) | AST scan for hardcoded constants, test patching, skipped asserts | D3 |
| Agent probe (Mini-SWE-agent x2) | Run 2 agents on task; collect pass@1, retries, trajectory | D3–D4 |
| Quality gate logic | Triad acceptance: all three signals must pass | D4 |
| React dashboard | Task list, generation view, quality gate details, agent run viewer | D4–D5 |
| Calibration experiment script | Batch 50 tasks, 3 agents, correlation plot | D5 |
| Demo video + submission package | End-to-end walkthrough, evidence export | D6 |

### Explicitly OUT OF SCOPE (Do Not Build)

- Multi-language support (Python only)
- Self-evolving loop / difficulty adaptation (SEBGen does this)
- LLM-as-judge for task validation (SEBGen does this; we use agent probe)
- Agentic mutant generation (SWE-Mutation does this; we use CosmicRay rule-based)
- Benchmark dataset publication (we produce tasks, not a static benchmark)
- Cloud deployment / multi-user / auth
- Visual track components

---

## 7. VALIDATION STRATEGY (WHAT WE PROVE TO JUDGES)

### Primary Evidence: Calibration Experiment

**Setup:** 50 generated tasks across 3 repos → mutation score + static checks → 3 agents (Claude, GPT-4o-mini, Gemini) → pass@1, retries, tokens.

**Measure:** Pearson r between mutation score and agent pass@1.

**Success Criteria (what we show judges):**
- If r ≥ 0.5: "Mutation score is a usable difficulty proxy; here is the calibration curve."
- If 0.2 ≤ r < 0.5: "Mutation score has weak correlation; we use agent pass@1 as primary difficulty metric; mutation score serves as test-quality diagnostic."
- If r < 0.2: "Mutation score does not predict agent difficulty for our tasks; we publish this negative result and rely on static checks + agent probe."

**Either way, the *experiment itself* is the evidence.**

### Secondary Evidence: Quality Gate Effectiveness

- Compare tasks that pass triad vs. tasks that fail one signal but pass mutation only
- Show mutation score improvement from initial tests → hardened tests (if we implement hardening loop as *optional* enhancement)

### Tertiary Evidence: Independent Verification

- Reference solution passes tests in clean Docker env
- OracleShield catches injected cheat patterns (hardcoded return, test monkeypatch)
- Two agents produce consistent difficulty ranking (rank correlation)

---

## 8. EXPERIMENTAL PLAN (MEASURABLE, WITH BASELINES)

| Experiment | Baseline | Treatment | Metric |
|---|---|---|---|
| **E1: Calibration** | N/A (observational) | 50 tasks × 3 agents | Pearson r (mutation score vs pass@1); Spearman ρ (rank correlation) |
| **E2: Quality gate value** | Tasks accepted by mutation score only | Tasks accepted by full triad | Agent pass@1 difference; cheat detection rate |
| **E3: Test hardening (optional)** | Initial LLM tests | Tests after 1 hardening iteration | Δ mutation score; Δ agent pass@1 |
| **E4: Reproducibility** | Same seed, 2 runs | — | Exact task content match rate; mutation score variance |

**Sample size justification:** 50 tasks × 3 agents = 150 agent runs. Feasible in ~6 hours sequential Docker execution. Minimum for correlation detection (α=0.05, power=0.8) requires n≈29 for r=0.5; n=50 gives margin.

**Baselines:** SWE-bench Lite (500 tasks) — we compare our generated task difficulty distribution against SWE-bench Lite agent pass rates.

---

## 9. RISKS & KILL CRITERIA (BRUTALLY HONEST)

| Risk | Probability | Impact | Kill Condition (If True, Pivot/Stop) |
|---|---|---|---|
| Docker sandbox fails on target repos | High | High | >30% of repos fail env synthesis after 2 days → pivot to pre-built Docker images only |
| Reference solution generation <70% pass after 3 retries | Medium | High | Pass rate <50% on 10 test repos → simplify to PR-reversal only (SWE-gen style) |
| Mutation testing >15 min/task | High | Medium | Avg >10 min after selective mutation → drop to mutmut only; sample 200 mutants max |
| Agent probe too slow / API limits | High | High | <5 tasks/hour throughput → reduce to 1 agent probe; cache results |
| Calibration r < 0.2 (mutation score useless) | Medium | Low | **Not a kill.** Publish negative result; use agent pass@1 as difficulty. |
| Token budget exhausted before MVP | Medium | High | >700k tokens used by D3 → switch to smaller models for test gen; cache aggressively |
| Dashboard not demo-ready by D5 | Medium | High | If React UI blocks pipeline → ship CLI + JSON evidence + screen-recorded demo |

**Pivot Option:** If repo ingestion fails, switch to **PR-reversal only** (SWE-gen style) on a curated set of 20 PRs from popular repos. Still demonstrates mutation diagnostics + calibration.

---

## 10. HACKATHON TIMELINE (9 DAYS: NOV 28 – DEC 6)

| Date | Milestone | Deliverable |
|---|---|---|
| **Nov 28 (Sat)** | D1: Scaffold + Repo Ingestion | `clone → AST → feature candidates` working on 3 test repos |
| **Nov 29 (Sun)** | D2: Ref Solution + Tests + Mutation | End-to-end: task → solution → tests → CosmicRay score |
| **Nov 30 (Mon)** | D3: Quality Gate Triad | OracleShield + Agent Probe + Mutation → accept/reject logic |
| **Dec 1 (Tue)** | D4: Dashboard + Integration | React UI shows task gen, quality gate, agent run |
| **Dec 2 (Wed)** | D5: Calibration Experiment | 50 tasks batch run; correlation plot; evidence JSON |
| **Dec 3 (Thu)** | D6: Polish + Demo Video | Record 7-min walkthrough; package submission |
| **Dec 4 (Fri)** | Buffer / Fixes | Address any critical bugs; ensure demo reliability |
| **Dec 5 (Sat)** | Final QA | Full end-to-end run; verify all evidence exports |
| **Dec 6 (Sun, 11:59 PM IST)** | **SUBMISSION DEADLINE** | Code + docs + video + research files |

**Critical Path:** Repo ingestion → Ref solution → Tests → Mutation → Agent probe → Dashboard. Every day has a working vertical slice.

---

## 11. EXPLICIT CLAIMS WE CAN SAFELY MAKE TO JUDGES

1. **"We built a repo-to-task pipeline that generates tasks with reference implementations and test suites, and validates them through three independent quality signals: mutation diagnostics, static semantic checks, and live agent probes."** — *True, verifiable in demo.*

2. **"We ran a calibration experiment measuring the correlation between mutation score and actual AI agent solve rates on 50 generated tasks across 3 models. The result is [r=X]. This tells you whether mutation score is a usable difficulty proxy for our pipeline."** — *True, evidence-based.*

3. **"Our quality gate rejects tasks that pass mutation testing but fail static checks for hardcoded constants or test monkeypatching, or that agents solve trivially."** — *True, demonstrable.*

4. **"We emit Harbor-compatible task JSON and can evaluate with Terminal-Bench agents."** — *True, integration exists.*

5. **"Our system produces auditable evidence: every task includes mutation report, static check log, agent trajectory, and calibration data."** — *True, by design.*

---

## 12. CLAIMS WE MUST AVOID

| Forbidden Claim | Why | Safe Alternative |
|---|---|---|
| "First to combine mutation testing with test generation" | MuTAP (2023), SWE-Mutation (2026) | "We integrate mutation diagnostics as one of three independent quality signals in a repo-to-task pipeline." |
| "Mutation score measures task difficulty" | False; measures test-suite fault detection | "We experimentally calibrate mutation score against agent outcomes and publish the correlation." |
| "70% mutation threshold ensures quality" | Arbitrary; no universal basis | "Our quality gate requires passing mutation diagnostics AND static checks AND agent probe — a triad." |
| "Our test hardening loop is novel" | MuTAP does surviving-mutant→LLM test augmentation | "We apply mutation-guided test augmentation at the repo-task level with independent verification." |
| "We solve the benchmark contamination problem" | SEBGen, SWE-Bench++ address this | "We generate tasks from repos with quality gates; contamination risk is mitigated by not publishing static benchmarks." |
| "Our difficulty adaptation is self-evolving" | SEBGen has this | "We measure difficulty via agent probe; adaptation is a future direction." |

---

## 13. FINAL VERDICT: **PURSUE WITH CHANGES**

**Why:** The core vertical slice (repo→task→mutation diagnostics→agent probe→calibration experiment) is technically sound, feasible in 9 days, and produces *honest, measurable evidence* — which is exactly what the judging criteria reward. The novelty is in **integration rigor and empirical calibration**, not mechanism invention. That is a defensible, winning position for a hackathon.

**What Changed from Previous Recommendation:**
1. Dropped "mutation score = difficulty" assumption → replaced with calibration experiment
2. Dropped arbitrary 70% threshold → replaced with triad quality gate
3. Acknowledged MuTAP, SWE-Mutation, SEBGen, SWE-Bench++ as prior art
4. Narrowed scope to vertical slice; removed self-evolution, LLM-judge, multi-lang
5. Added OracleShield (static semantic checks) as independent signal
6. Made calibration experiment the *primary evidence artifact*
7. Explicitly listed forbidden claims and safe alternatives
8. Added kill criteria with concrete thresholds

**Next Step:** Proceed to M1 (Repo Ingestion + Feature Mining scaffold) on Nov 28.

---

*This revised report supersedes `09_FINAL_RECOMMENDATION.md`. All research files in `research/` remain valid as background; this document is the authoritative strategic recommendation.*