# 07 — Experiment & Validation Plan

*Prepared on 2026-11-27*

---

## 1. Experiment Overview

For **MutationGate**, we propose a multi-experiment validation plan that produces measurable evidence for every judging criterion. All experiments run against Python repositories and produce deterministic, auditable outputs.

---

## 2. Experimental Setup

| Component | Configuration |
|---|---|
| **Repositories** | 3-5 real Python repos (e.g., popular small libraries on GitHub with MIT/Apache licenses and test suites). |
| **Model Pool** | Claude 3.5 Sonnet (Anthropic API via FreeLLMAPI routing), GPT-4o mini, Gemini Pro. |
| **Mutation Tool** | CosmicRay (primary), mutmut (secondary). |
| **Sandbox** | Docker containers with repo-specific dependencies. |
| **Agent Runner** | Mini-SWE-agent pattern ReAct loop. |

---

## 3. Sample Sizes & Baselines

| Experiment | Tasks Generated | Baseline Tasks | Runs per Task |
|---|---|---|---|
| Task Generation Quality | 100 tasks across 5 repos | 10 manually created tasks | 1 generation |
| Mutation Score Distribution | 100 tasks | N/A | 1 mutation run |
| Agent Evaluation | 20 tasks | 5 SWE-bench Lite tasks | 3 agent models x 1 run |
| Reproducibility | 20 tasks | Same 20 tasks | Same seed x 2 runs |
| Test Quality Gate | 100 tasks | LLM-only tests (no mutation loop) | 1 iteration |

---

## 4. Metrics & Data Collection

| Metric | Definition | Collection Method |
|---|---|---|
| **Task Generation Rate** | Tasks generated per hour / successful generation rate | Pipeline logs |
| **Mutation Score** | Killed mutants / total mutants | CosmicRay report |
| **Test Quality Improvement** | Delta in mutation score before vs. after hardening loop | CosmicRay run #1 vs run #2 |
| **Agent Pass Rate** | % of tasks where agent passes all tests | Agent execution results |
| **Difficulty Correlation** | Correlation between mutation score and agent pass rate | Statistical analysis (Pearson r) |
| **Reproducibility Rate** | % of identical outputs on same seed | Re-run comparison |
| **Rejection Rate** | % of tasks rejected by quality gates | Pipeline logs |
| **Validation Failures** | % of tasks failing reference implementation test | Docker execution results |

---

## 5. Specific Experiments

### Experiment 1: Task Generation Quality & Validity

**Objective:** Prove we can generate valid, solvable tasks from real repositories.

**Method:** Generate 100 tasks across 5 repos. Validate each task has: requirements, reference implementation, test suite, reference solution passes tests.

**Metrics:** Generation rate, reference impl pass rate, acceptance rate.

**Baseline:** Manually curated tasks from same repos.

### Experiment 2: Mutation Score as Difficulty Predictor

**Objective:** Prove mutation score correlates with actual agent difficulty.

**Method:** Run 3 agent models on 20 tasks. Measure agent pass rate vs. mutation score.

**Metrics:** Correlation coefficient between mutation score and agent failure rate. Predictive power analysis.

**Hypothesis:** Higher mutation score → lower agent pass rate (i.e., harder tasks have higher mutation scores).

### Experiment 3: Test Hardening Loop Efficacy

**Objective:** Prove the mutation testing loop actually improves test quality.

**Method:** For 100 tasks, run mutation on initial tests (score S1), feed survivors back to LLM, generate new tests, run mutation again (score S2).

**Metrics:** Δ mutation score (S2 - S1), # iterations needed, acceptance rate improvement.

### Experiment 4: Reproducibility

**Objective:** Prove tasks are reproducible with identical seeds.

**Method:** Generate same 20 tasks twice with fixed random seeds. Compare outputs.

**Metrics:** Exact match rate of generated task content, reference implementation, test suites.

---

## 6. Limitations

- **Time constraint:** Only 9 days to run experiments; cannot validate on large-scale benchmarks.
- **Model availability:** FreeLLMAPI routing may limit model access; API rate limits possible.
- **Compute:** Docker sandbox requires RAM/CPU; running many tasks sequentially may be slow.
- **Scope:** Focus on Python only initially; multi-language support out of scope for MVP.

---

## 7. Evidence That Would Support Hypothesis

- Mutation score correlates significantly (r > 0.5) with agent failure rate.
- Test hardening loop increases mutation score by >20 points on average.
- >80% of generated tasks pass reference implementation.
- >60% reproducibility rate with identical seeds.

---

## 8. Evidence That Would Falsify Hypothesis

- No correlation between mutation score and agent difficulty.
- Test hardening loop provides negligible score improvement.
- Reference implementation fails on >20% of tasks.

---

*Prepared by the Hackathon Strategist & Technical Architect.*