# 09 — Final Strategic Recommendation

*Prepared on 2026-11-27*

---

## A. Which Track Should We Choose?

**Recommendation: Coding Task Factory (Challenge A)**

**Why:**

1. **Deterministic verification:** Code execution provides hard pass/fail results, whereas visual tasks rely on vision model outputs that can be flaky or non-deterministic.
2. **Strong judging alignment:** The five criteria align directly with code testing and mutation analysis, which judges can immediately verify.
3. **Team capability match:** Python/FastAPI/React stack is well-suited to task generation and test infrastructure.
4. **Evidence-backed differentiation:** No existing open-source system combines mutation-tested test quality gates with semantic difficulty scoring in a single hackathon-feasible pipeline.
5. **Risk profile:** Visual track requires multimodal model API inference, which introduces external dependency and non-determinism we cannot fully control in 9 days.

---

## B. Which Concept Should We Build?

**Product Name: MutationGate**

**Full Name:** MutationGate — Mutation-Validated Task Forge for AI Coding Evaluation

**One-sentence pitch:** MutationGate generates realistic software tasks from repositories, builds reference implementations, creates test suites, validates them through mutation testing, and scores task difficulty — all in an automated, verifiable pipeline.

---

## C. What Is the Innovation?

**In simple terms:** Most AI coding benchmarks just generate a task and hope the tests catch bugs. MutationGate deliberately breaks the reference solution (mutation testing) to prove the tests actually catch real bugs, then uses those results to score how hard each task is — so we know our benchmark is rigorous, not just long.

**In technical terms:** MutationGate introduces a closed-loop **Mutant-Driven Test Refinement** stage inside the task generation pipeline:
1. Generate candidate tests for a task.
2. Run mutation testing (CosmicRay/mutmut) against the reference solution.
3. Feed surviving mutants back into the LLM to generate additional test cases.
4. Re-run mutation analysis; accept the task only when mutation score ≥ 70%.
5. Derive task difficulty directly from mutation statistics (higher mutation score → harder task).

This yields:
- An oracle-rich, high-quality test suite per task.
- An intrinsic, data-driven difficulty metric.
- A quality gate that rejects trivial or vacuous tasks.

---

## D. What Already Exists?

| Competitor | What It Does | Why It's Not Enough |
|---|---|---|
| **SWE-bench** | Real GitHub issue benchmark (Python) | Static dataset; no generation pipeline; cannot generate new tasks. |
| **Change2Task** | PR-to-task conversion | No mutation testing; no test quality iteration; no difficulty scoring. |
| **SWE-gen** | PR reversal for task generation | No mutation testing loop; no test hardening. |
| **Repo2RLEnv (code_instruct)** | LLM task/solution/test generation | Relies on Docker validation only; no mutation-based test quality scoring. |
| **MuTAP** | LLM + mutation feedback for test generation | Research paper; no complete hackathon-feasible pipeline; no UI/dashboard. |
| **ChartQA / FigureQA / PlotQA** | Visual chart reasoning benchmarks | Different track entirely; human-annotated or template-based visual QA. |

---

## E. What Is Our Defensible Difference?

**MutationGate implements three mechanisms no current open-source system combines for a hackathon-feasible MVP:**

1. **Mutation-validated test quality gate** — Every task's test suite must pass mutation testing (≥70% mutation score) before acceptance. This is direct, objective proof the tests can catch real bugs.

2. **Difficulty derived from mutation statistics** — Task difficulty is not an arbitrary label; it is computed from mutant survival rates, making it explainable and verifiable.

3. **Closed-loop test hardening** — Surviving mutants feed back into LLM prompts to generate targeted tests, creating an iterative quality improvement cycle within task generation.

---

## F. Why Could This Win? (Mapped to Judging Criteria)

| Criterion | Weight | How MutationGate Delivers |
|---|---|---|
| **Working Implementation** | 25% | End-to-end pipeline: repo → task → reference impl → tests → mutation gate → agent run. Fully functional Docker-based sandbox with React dashboard. |
| **Accuracy & Validation** | 25% | Mutation testing provides objective, deterministic validation. No circular "LLM judging LLM." Reference solution verified by execution. |
| **Meaningful Variation** | 20% | Multiple repos, feature types, difficulty levels computed from mutation scores; semantic fingerprinting for diversity. |
| **Originality & Engineering** | 15% | First hackathon-feasible pipeline combining mutation testing, test hardening loops, and mutation-derived difficulty scoring. |
| **Practical Impact & Clarity** | 15% | Directly useful for AI benchmark creation and enterprise QA; clean dashboard showing live agent runs, scorecards, and mutation metrics. |

---

## G. What Will the Live Demo Look Like?

**Demo sequence (~7 minutes):**

1. **Select a repository** from dropdown (e.g., a small Python library).
2. **Generate a task:** Click "Generate Task." MutationGate scans the repo, identifies a feature opportunity, and creates requirements + acceptance criteria.
3. **Reference implementation:** Show the generated solution code and confirm it passes the test suite.
4. **Mutation Gate in action:** Show CosmicRay breaking the solution; show surviving mutants; show LLM generating additional tests; show mutation score rising from ~40% to ~85%.
5. **Task accepted:** MutationGate accepts the task with difficulty score computed from mutation statistics.
6. **Agent evaluation:** Run Mini-SWE-agent against the task; watch live test pass/fail; show scorecard with pass rate, retries, token usage.
7. **Evidence dashboard:** Display quality gates summary, mutation scores, difficulty distribution across generated tasks.

**Judges takeaway:** Every claim is backed by visible, executable evidence — not slides.

---

## H. Technical Risks (Brutally Honest)

| Risk | Severity | Mitigation |
|---|---|---|
| Docker sandbox dependency conflicts | High | Pre-build minimal images; fall back to local venv. |
| Reference solution generation fails | Medium | LLM iterative refinement loop (max 3 retries). |
| Mutation testing too slow | High | Selective mutation only (arithmetic + conditional); sample mutants. |
| API rate limits / token exhaustion | High | FreeLLMAPI routing; small models for filtering; caching. |
| No correlation between mutation score and difficulty | Medium | Pre-experiment check; pivot to ChartForge if correlation < 0.4. |

---

## I. MVP Milestone Plan

| Milestone | Target Date | Deliverable |
|---|---|---|
| **M1: Core pipeline scaffold** | Dec 1 | Repo ingestion → task generation → reference impl synthesis |
| **M2: Mutation gate + test hardening** | Dec 2 | CosmicRay integration; mutation score gate; test refinement loop |
| **M3: Agent evaluation harness** | Dec 3 | Mini-SWE-agent runner; telemetry collection; scorecard |
| **M4: UI dashboard** | Dec 4 | React frontend; task registry view; live agent run display |
| **M5: Integration + experiments** | Dec 5 | Run 20-task validation suite; collect metrics; video demo |
| **M6: Submission** | Dec 6 | Final code, docs, demo video, submission package |

---

## J. What Should We NOT Build

1. **Multi-agent orchestration:** Avoid complex agent frameworks. Mini-SWE-agent ReAct loop is sufficient.
2. **Multi-language support:** Python only for MVP; add languages post-hackathon.
3. **Visual track components:** Do not build ChartForge unless kill criteria are hit.
4. **User authentication / accounts:** Not needed for hackathon demo.
5. **Cloud deployment infrastructure:** Docker Compose local deployment is sufficient.
6. **Mobile app:** Web dashboard only.
7. **Real-time collaboration:** Single-user demo mode.

---

## K. Evidence Plan

See `07_EXPERIMENT_AND_VALIDATION_PLAN.md` for full experiment design. Key evidence:

- Mutation score vs. agent difficulty correlation (primary proof).
- Test hardening loop improvement delta.
- Reference implementation pass rate (>80%).
- Reproducibility with fixed seeds.
- Quality gate rejection rate.

---

## L. Final Verdict: **STRONG PURSUIT**

MutationGate is technically sound, hackathon-feasible, directly aligned with all five judging criteria, and introduces genuine technical innovation (mutation-validated test quality gates with difficulty scoring) that no existing open-source system combines in a demonstrable MVP.

**Recommended next step:** Proceed immediately to architecture design and implementation of M1 (Core pipeline scaffold).

---