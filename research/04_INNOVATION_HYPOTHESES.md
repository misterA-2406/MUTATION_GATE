# 04 — Innovation Hypotheses: 10 Technical Concepts for ProofForge

*Prepared on 2026-11-27*

---

## Executive Summary

We generated 10 distinct, technically substantive innovation concepts across the Coding Task Factory and Visual Task Factory tracks. Each concept was evaluated against:

- Technical originality (mechanism, not surface novelty)
- Feasibility within the 09-day hackathon timeline (Dec 6 submission deadline)
- Measurable impact on judging criteria (Working Implementation, Accuracy & Validation, Meaningful Variation, Originality & Engineering, Practical Impact & Clarity)

---

## Hypothesis Catalog

### CONCEPT 1 — MUTATION-GATED CHALLENGE FORGE (Coding Track)

| Field | Detail |
|---|---|
| **Name** | **MutationGate** — Mutation-Validated Task Forge |
| **Track** | Coding Task Factory |
| **Problem Addressed** | LLM-generated tasks/tests lack oracle quality; generated tasks often pass vacuously. |
| **Existing Solutions** | Repo2RLEnv, MuTAP, SWE-gen. |
| **Identified Gap** | No simple, self-contained pipeline that (a) generates tasks, (b) generates tests, (c) runs mutation testing, (d) iteratively strengthens failing mutants before task acceptance. |
| **Technical Innovation** | Introduces a **closed-loop "Mutant-Driven Test Refinement"** stage inside task generation: after generating candidate tests, run CosmicRay; feed surviving mutants back into the prompt to generate higher-quality test cases; re-run mutation until mutant coverage ≥ 0.8. Difficulty is derived directly from mutation statistics. |
| **Architecture** | Repo mapping → Feature mining → Task spec → Reference impl → Candidate tests → **Mutation Gate** → Test hardening loop → Validation → Task registry. |
| **How It Works** | 1. Generate reference solution via PR-reversal or LLM synthesis. 2. Generate initial tests. 3. Mutation score determines task difficulty. 4. Survivors → LLM test generation augmentation → repeat. 5. Accept task if mutation score ≥ threshold and no regression. |
| **How to Validate** | Run 100 generated tasks; measure mutation score distribution; compare agent pass rate vs. mutation score monotonicity. |
| **Judges' Live Demo** | Show task generation where tests initially miss a boundary bug, then automatically strengthened via mutation loop; show mutation score dropping after hardening. |
| **Feasibility** | **High**. Mutation tools are pip-installable; LLM loop is straightforward. |
| **Main Risks** | Runtime cost of repeated mutation runs; complexity of Docker isolation. |
| **Implementation Complexity** | **7 / 10**. |
| **Competitive Differentiation** | Unique: test quality → difficulty measurement → task quality gate in one loop. |
| **Score Potential** | **9 / 10** for Accuracy & Validation + Meaningful Variation. |

---

### CONCEPT 2 — DEBRIS-CODE CHALLENGE GENERATOR (Coding Track)

| Field | Detail |
|---|---|
| **Name** | **DebrisCode** — Real-World Failure Reconstruction Engine |
| **Track** | Coding Task Factory |
| **Problem Addressed** | Synthetic tasks are often too "clean" or too "weird" (from synthetic snippets). Real-world tasks have legacy debris and inconsistent patterns. |
| **Existing Solutions** | Change2Task (PR-reversal), SWE-gen (PR-reversal). |
| **Identified Gap** | Existing systems assume clean histories or clean generated snippets; lack of realistic "legacy debris" handling. |
| **Technical Innovation** | Introduces **semantic patch application onto messy code**: map PR changes onto a repo state containing realistic legacy debris (deprecated imports, dead code branches, outdated error messages), using AST-based delta application. |
| **Architecture** | Repo clone → debris detection (unused imports/variables via static analysis) → patch mapping → conflict resolution simulation → task generation. |
| **How It Works** | Identify feature requests in repo issues; detect surrounding legacy debris; apply changes using AST-aware diffing; generate task description referencing real-world context. |
| **How to Validate** | Compare generated task against real SWE-bench task difficulty distributions. |
| **Judges' Live Demo** | Take a real PR, introduce realistic legacy debris, generate task and reference solution. |
| **Feasibility** | **Medium**. AST diffing is complex but tree-sitter simplifies. |
| **Main Risks** | Patch conflict resolution complexity. |
| **Implementation Complexity** | **8 / 10**. |
| **Competitive Differentiation** | High realism; fills gap in "real-world messy code" task generation. |
| **Score Potential** | **8 / 10**. |

---

### CONCEPT 3 — SEMANTIC TASK DIVERSITY SCORER (Coding Track)

| Field | Detail |
|---|---|
| **Name** | **Semantic Fingerprint** — Task Similarity & Diversity Engine |
| **Track** | Coding Task Factory |
| **Problem Addressed** | Existing task generators produce superficial variations (renamed variables, changed constants). Difficulty variation is coarse. |
| **Existing Solutions** | No automated diversity detection; human curation for SWE-bench subsets. |
| **Identified Gap** | Quantitative, explainable "task similarity" beyond exact-diff matching. |
| **Technical Innovation** | Compute a **semantic fingerprint** of task intent using embedding-based similarity of requirement descriptions + architecture deltas + test characteristics (via hybrid lexical/syntactic hashing + embedding similarity). |
| **Architecture** | Task registry → fingerprint generation → cosine similarity clustering → diversity sampling. |
| **How It Works** | Map task features into a vector; cluster; reject near-duplicate tasks; select diverse tasks for benchmark suite. |
| **How to Validate** | Generate 500 tasks, compute cluster duplicates, measure retained semantic diversity vs. naive random selection. |
| **Judges' Live Demo** | Show clustering dashboard of task semantic fingerprints. |
| **Feasibility** | **High** (embeddings + clustering). |
| **Implementation Complexity** | **6 / 10**. |
| **Competitive Differentiation** | Directly addresses "Meaningful Variation" judging criterion. |
| **Score Potential** | **8 / 10**. |

---

### CONCEPT 4 — VISUAL CHALLENGE ENGINE (Visual Track)

| Field | Detail |
|---|---|
| **Name** | **ChartForge** — Deterministic Visual Challenge Generator |
| **Track** | Visual Task Factory |
| **Problem Addressed** | Existing chart benchmarks (ChartQA) rely on human-drawn or semi-synthetic charts; control over variables is limited. |
| **Existing Solutions** | PlotQA, ChartX, DVQA, FigureQA (programmatic templates). |
| **Identified Gap** | No unified engine that generates arbitrary chart types with arbitrary question types (comparison, trend, distribution, correlation) from a single structured input, all with deterministic ground truth. |
| **Technical Innovation** | Extends code-driven rendering (Matplotlib/D3) to **multi-chart-type generation** with **multi-step reasoning chains** (e.g., "compare Q3 vs Q4, then identify outlier"). |
| **Architecture** | Data generation → chart render → question generation → answer computation → validation. |
| **How It Works** | Structured data → code rendering → QA template instantiation; answer computed deterministically from source data. |
| **How to Validate** | Generate 100 charts, ask vision models, compare predicted vs. ground truth; measure accuracy per question type. |
| **Judges' Live Demo** | Generate a complex multi-layered chart, ask a multimodal model, instantly verify. |
| **Feasibility** | **High** (Matplotlib code gen is standard). |
| **Implementation Complexity** | **5 / 10**. |
| **Competitive Differentiation** | Unified generation + verification; deterministic ground truth. |
| **Score Potential** | **8 / 10**. |

---

### CONCEPT 5 — ADVERSARIAL VISUAL DIFFICULTY TUNER (Visual Track)

| Field | Detail |
|---|---|
| **Name** | **AdversarialChart** — Visual Difficulty Calibration Engine |
| **Track** | Visual Task Factory |
| **Problem Addressed** | Synthetic datasets may be too easy or not calibrated to model capabilities; existing tools (e.g., ChartVLM) use fixed datasets. |
| **Existing Solutions** | ChartVLM, ChartQA; difficulty not dynamically tuned. |
| **Identified Gap** | No dynamic difficulty calibration based on model performance. |
| **Technical Innovation** | **Automated adversarial generation** of visual challenges: generate charts at increasing difficulty (noise, overlapping labels, multi-step questions, distractors) and select thresholds where model accuracy drops below 0.7. |
| **Architecture** | Generate chart + question sets → evaluate models → calibrate difficulty → generate hard subset. |
| **How It Works** | Batch generation of difficulty levels; model probing; threshold selection. |
| **How to Validate** | Run on 2-3 vision models; measure accuracy curve vs. difficulty. |
| **Judges' Live Demo** | Show accuracy curve across generated difficulty tiers; pick hard tier. |
| **Feasibility** | **Medium** (requires vision model API access). |
| **Implementation Complexity** | **6 / 10**. |
| **Competitive Differentiation** | Introduces empirical difficulty calibration, mirroring our coding mutation approach. |
| **Score Potential** | **7 / 10**. |

---

### CONCEPT 6 — CODE-VISUAL DUAL-USE CHALLENGE (Cross-Track Innovation)

| Field | Detail |
|---|---|
| **Name** | **ForgeBench** — Unified "Challenge DNA" Benchmark Generator |
| **Track** | Cross-Track (both Coding and Visual) |
| **Problem Addressed** | The same engineering discipline of deterministic verification can be applied to both code and visual tasks; existing tools are siloed. |
| **Existing Solutions** | No unified framework. |
| **Identified Gap** | Lack of cross-domain validation framework sharing the same "Challenge DNA" specification, quality gates, and evidence collection mechanism. |
| **Technical Innovation** | Define a **Challenge DNA** schema that can express (a) behavioral requirements, and (b) visual requirements + ground truth. Use shared quality gates (determinism, oracle validation, difficulty scoring). |
| **Architecture** | Challenge DNA spec → task generation (code or visual) → reference implementation / render → tests / QAs → validation gates → scoring. |
| **How It Works** | A generic pipeline that branches into code or visual generation based on domain. |
| **How to Validate** | Generate one coding task and one visual task using the same pipeline; compare quality gates outcomes. |
| **Judges' Live Demo** | Show unified quality dashboard. |
| **Feasibility** | **Low-Medium** (requires significant engineering). |
| **Implementation Complexity** | **8 / 10**. |
| **Competitive Differentiation** | Conceptual unification; strong demo narrative. |
| **Score Potential** | **8 / 10** (Originality & Engineering). |

---

### CONCEPT 7 — AGENT-ROUTED TASK EVALUATION (Coding Track)

| Field | Detail |
|---|---|
| **Name** | **Multi-Agent Arena** — LLM-Model Comparative Evaluation Harness |
| **Track** | Coding Task Factory |
| **Problem Addressed** | SWE-bench evaluation is single-agent; multi-agent trajectories are under-measured; task evaluation requires multiple agent models. |
| **Existing Solutions** | SWE-together (records trajectories), OpenAI Evals, Anthropic internal evals. |
| **Identified Gap** | Turnkey open-source evaluation harness for heterogeneous agent models (Claude, GPT, Gemini, Llama) with shared task suite, standardized scoring, and difficulty-adjusted metrics. |
| **Technical Innovation** | Build a **lightweight agent evaluation router** that runs a fixed task suite across multiple LLMs via FreeLLMAPI routing, collects pass rates, retries, token usage, and failure categories; adjusts score by difficulty. |
| **Architecture** | Task suite → agent router → execution sandbox → telemetry → scorecard. |
| **How It Works** | Containerized agent runs per task; telemetry aggregated; difficulty-adjusted final score. |
| **How to Validate** | Evaluate 10 tasks across 3 agent models; measure relative performance. |
| **Judges' Live Demo** | Live run of two agents on a generated task with side-by-side scorecard. |
| **Feasibility** | **Medium-High** (agents already exist; task execution is main cost). |
| **Implementation Complexity** | **7 / 10**. |
| **Competitive Differentiation** | Practical, needed capability; easy to demo. |
| **Score Potential** | **7 / 10**. |

---

### CONCEPT 8 — DETERMINISTIC TEST ORACLE FORBIDDEN LISTS (Coding Track)

| Field | Detail |
|---|---|
| **Name** | **OracleShield** — Anti-Shortcut / Forbidden Pattern Enforcement |
| **Track** | Coding Task Factory |
| **Problem Addressed** | Agents may find "cheaty" shortcuts (hardcoded constants, disabling tests, regex-based checks) that pass generated tests. |
| **Existing Solutions** | SWE-bench harnesses generally detect obvious cheating? Not systematically. |
| **Identified Gap** | No automatic forbidden-pattern analysis to detect cheating. |
| **Technical Innovation** | Static analysis of agent-generated patch to detect forbidden patterns (e.g., hardcoded expected values, test monkeypatching, skipping assertions). |
| **Architecture** | Agent patch → static scan → flag → fail validation. |
| **How It Works** | AST/text heuristics for cheating patterns; automated rejection. |
| **How to Validate** | Inject cheating attempts into agent solutions; measure detection rate. |
| **Judges' Live Demo** | Show cheating pattern detection. |
| **Feasibility** | **High**. |
| **Implementation Complexity** | **5 / 10**. |
| **Competitive Differentiation** | Strong originality angle; simple to implement, high defensibility. |
| **Score Potential** | **8 / 10** (Accuracy & Validation). |

---

### CONCEPT 9 — VISUAL QUESTION DIVERSITY ENGINE (Visual Track)

| Field | Detail |
|---|---|
| **Name** | **VisualQuestionLab** — Programmatic Visual QA Generation |
| **Track** | Visual Task Factory |
| **Problem Addressed** | Existing visual QA generation is ad-hoc; hard to scale to diverse question types. |
| **Existing Solutions** | ChartM3, GQA-style template banks. |
| **Identified Gap** | No programmatic engine combining structured data + multiple question templates + deterministic answers. |
| **Technical Innovation** | Graph-based question generation from data dependencies (trends, comparisons, distributions, correlations) with answer derivation from source values. |
| **Architecture** | Data → dependency graph → question template → QA instance. |
| **How It Works** | Detect statistical relationships; generate questions; compute answers from data. |
| **How to Validate** | Generate 200 QAs; manually spot-check; evaluate vision models. |
| **Judges' Live Demo** | Generate QAs from simple table; show answers. |
| **Feasibility** | **Medium**. |
| **Implementation Complexity** | **7 / 10**. |
| **Competitive Differentiation** | High variation generation; deterministic answers. |
| **Score Potential** | **7 / 10**. |

---

### CONCEPT 10 — LOCAL-FIRST EVALUATION SANDBOX (Cross-Track)

| Field | Detail |
|---|---|
| **Name** | **LocalForge** — Local, Private, Reproducible Benchmark Runner |
| **Track** | Cross-Track (infrastructure) |
| **Problem Addressed** | Existing pipelines require cloud APIs; reproducibility suffers. |
| **Existing Solutions** | SWE-bench Docker harness, Kubric local mode. |
| **Identified Gap** | Turnkey local runner that can execute coding task containers and visual model inference locally, with zero cloud dependency. |
| **Technical Innovation** | Container-based task runner + local vision model wrapper (e.g., lightweight CLIP-based classifier + programmatic QA) with result logging. |
| **Architecture** | Task definition → container run → output log → metric. |
| **How It Works** | Docker exec for code; local model loading for visual. |
| **How to Validate** | Run 10 tasks locally end-to-end. |
| **Judges' Live Demo** | Run benchmark entirely locally. |
| **Feasibility** | **Medium**. |
| **Implementation Complexity** | **7 / 10**. |
| **Competitive Differentiation** | Privacy & reproducibility; demo-friendly. |
| **Score Potential** | **7 / 10**. |

---

## 10. Ranked Innovation Shortlist (Top 3)

1. **MutationGate (Coding)** — Highest combined score across Accuracy, Validation, and Working Implementation. Easiest to demo. Feasible in hackathon.
2. **ChartForge (Visual)** — Easiest to build deterministically; strong demo appeal; aligns with same deterministic ground truth philosophy.
3. **ForgeBench (Cross-Track)** — Highest conceptual originality but highest engineering complexity; risky for hackathon timeline.

---

## 11. Verdict on Hypotheses

All 10 concepts pass the "novelty vs. superficiality" test by introducing a **mechanism** (mutation loops, semantic fingerprints, adversarial calibration, forbidden-pattern detection) rather than merely assembling existing tools. The strongest immediate candidates for a hackathon MVP are Concepts 1, 4, and 8.

---

*Prepared by the Innovation & Competitive Gap Research Specialist (Agent 3).*