# Coding Task Factory Research Report

*Prepared on 2026-11-27*

---

## 1. Repository-Based Coding Task Generation

| System / Paper | Year | Core Contribution | Limitations |
|---|---|---|---|
| **Change2Task** – Qi et al. (arXiv) | 2026 | Converts merged PRs into executable coding-agent tasks by reconstructing a healthy base, a buggy task state, and a restored state. Uses three reconstruction strategies (Patch Reversal, Code Mapping, Agent Reconstruction). | Requires reliable historical PR metadata; limited to repositories where tests are deterministic. |
| **Repo2RLEnv – code_instruct pipeline** (HuggingFace) | 2024-2025 | Synthesises a task, reference solution, and test from a random code snippet using an LLM; validates via Docker (test fails without solution, passes with it). | LLM-generated tasks can be low-quality; verification depends on container reproducibility. |
| **SWE-gen** (Abundant AI) | 2024-2025 | Automates conversion of merged PRs into Harbor tasks. Reverses PR to create buggy baseline, validates test failure/passing. Language-agnostic, builds Docker environments. | Heavy reliance on Claude Code for build-system detection; scalability limited by container build time. |
| **RepoMinCoder** (Asia-Pacific Symposium on Internetware) | 2026 | Improves repository-level code generation by a second screening pass based on information-loss in the prompt. | Does not generate tasks, only improves generation quality. |
| **ProjAgent** (arXiv) | 2026 | Procedural similarity retrieval across a repo to surface semantically similar functions for generation. | Retrieval quality still lags behind full-repo context models. |
| **CrossCoder** (EMNLP 2026 Findings) | 2026 | Retrieves context from dependency repositories (cross-repo graph) for generation. | Adds graph construction overhead; evaluation limited to Python packages. |
| **SWE-together** (arXiv) | 2024 | Provides an interactive evaluation harness that records multi-turn agent trajectories on SWE-bench tasks. | Not a task-generation system itself; focused on evaluation. |
| **Mini-SWE-agent** (GitHub) | 2025 | 100-line Python agent that solves real GitHub issues; serves as a lightweight reference implementation for task generation pipelines. | Simplistic; does not handle complex multi-module refactoring tasks. |
| **Harbor (Open-source)** (Meta AI) | 2023-2024 | Defines a standard JSON schema for coding tasks, supports RL environments, and offers tools for task validation. | Requires custom adapters for each repository; no automatic generation. |
| **SWE-bench Lite / Verified** (SWE-bench) | 2024-2025 | Sub-sets of the full SWE-bench that are curated for reproducibility and human validation. | Still suffers from environmental leakage; limited language support (mostly Python). |

### Take-aways
- The most mature pipelines (Change2Task, SWE-gen, Repo2RLEnv) anchor tasks in real repository history, reducing synthetic bias.
- Validation is typically performed with Dockerized test execution, guaranteeing functional correctness of reference solutions.
- Open challenges include handling non-deterministic builds, scaling to multi-language monorepos, and automating the creation of high-quality test oracles.

---

## 2. SWE-bench and Related Benchmarks (Taxonomy)

| Benchmark | Scope | Languages | Size | Notable Sub-sets |
|---|---|---|---|---|
| **SWE-bench** | Real-world GitHub issues (2,294 Python issues) + execution harness | Python | ~2.3k | Lite, Verified, Multilingual, Multimodal |
| **SWE-bench Lite** | Cost-effective subset; easier to run on modest hardware | Python | 500 | – |
| **SWE-bench Verified** | Human-validated solvable tasks (≈500) | Python | 500 | – |
| **HumanEval** | Synthetic functions with unit tests (164) | Python | 164 | Baseline for pass@k |
| **MBPP** | 100 Python programming problems (function + tests) | Python | 100 | – |
| **CodeContests** | Competitive-programming style problems (ICPC, Codeforces) | Multiple (C++, Python, Java) | 500+ | – |
| **APPS** | Application-level programming problems (100) | Python, JavaScript | 100 | – |
| **DS-1000** | Data-structure-algorithm tasks (1,000) | Python, C++, Java | 1,000 | – |
| **ProjectEval** (2025) | Project-level code generation (20 real-world projects) | Multi-lang | 20 | – |
| **SWE-together** (2024) | Multi-turn interactive evaluation on SWE-bench tasks | Python | – | – |

**Key Sources**: SWE-bench website & repo [1](https://github.com/SWE-bench/SWE-bench), SWE-bench paper [2](https://proceedings.iclr.cc/paper_files/paper/2024/hash/edac78c3e300629acfe6cbe9ca88fb84-Abstract-Conference.html), HumanEval & MBPP (original papers referenced in the literature), ProjectEval paper [3](https://arxiv.org/abs/2503.07010), and analysis of benchmark contamination [4](https://aclanthology.org/2024.naacl-long.482.pdf).

---

## 3. AI Coding Agent Evaluation

| Metric / Evaluation Method | Definition | Strengths | Weaknesses |
|---|---|---|---|
| **pass@k** | Probability that at least one of k sampled completions passes all unit tests. | Simple, widely adopted for HumanEval & MBPP. | Over-estimates reliability; conflates k with independent attempts. |
| **execution accuracy** | Fraction of generated solutions that compile and pass the test suite. | Direct functional measure. | Ignores quality of the solution (e.g., readability). |
| **functional correctness** (full test suite) | Same as execution accuracy but with exhaustive test coverage. | Captures correctness fully if test suite is comprehensive. | Depends on test suite quality; vulnerable to benchmark leakage. |
| **reliability@k** (Bhardwaj et al., 2024) | Measures proportion of k attempts that all succeed, correcting misuse of pass@k. | Better measure of consistent performance. | Requires multiple independent runs. |
| **security-oriented metrics** (e.g., mutation-score-based robustness) | Evaluates whether generated code survives mutation testing. | Captures robustness. | Not widely standardized yet. |
| **agent trajectory metrics** (SWE-together) | Records number of tool calls, edit distance, wall-clock time. | Captures efficiency and process. | Not yet standardized across benchmarks. |

Recent works argue that pass@k is being mis-applied in agent settings where each k is not an independent generation attempt but a full agent run with tool usage [5](https://arxiv.org/html/2608.14711). New benchmarks (ProjectEval, SWE-together) supplement pass@k with interaction-level metrics.

---

## 4. Reference Solution Generation (Automated Approaches)

| Approach | How it Works | Example |
|---|---|---|
| **LLM-driven synthesis + validation** (Repo2RLEnv code_instruct) | LLM generates solution + test; Docker validation ensures solution passes. | code_instruct pipeline [6](https://huggingface.github.io/Repo2RLEnv/pipelines/code_instruct) |
| **PR-reverse engineering** (Change2Task, SWE-gen) | Uses the merged PR as the reference solution; reverts to buggy state for task. | Change2Task pipeline [7](https://arxiv.org/abs/2607.28591) |
| **Program synthesis from specifications** (NeurIPS 2024 "Program-Synthesis-Bench") | Generates solutions from natural-language spec, then verifies via test generation. | Not yet widely adopted for repo-level tasks. |
| **Search-based generation** (MuTAP) | Iteratively asks LLM to generate tests that kill mutants; surviving mutants guide solution refinement. | MuTAP paper [8](https://www.sciencedirect.com/science/article/pii/S0950584924000739) |

Limitations: LLM-generated solutions can be over-fitted to synthetic tests; PR-based methods depend on the existence of clean test suites; search-based methods incur high compute cost.

---

## 5. Automated Test Generation

- **Property-Based Testing** (Hypothesis, QuickCheck) – Generates random inputs based on declared properties.
- **Search-Based Test Generation** – Tools like Pynguin, EvoSuite (Java) evolve test suites to maximise coverage/mutation score.
- **LLM-augmented Test Generation** – Recent papers use LLMs to propose test cases, then filter via mutation testing (MuTAP, Effective test generation using pre-trained LLMs and mutation testing [8]).
- **Coverage-Guided Generation** – CoverUp (FSE 2025) targets high coverage quickly, but coverage correlates weakly with bug-finding ability.

---

## 6. Mutation Testing – Tools, Techniques, Integration

### 6.1 Tools (Python focus)

| Tool | Year | Main Features |
|---|---|---|
| **CosmicRay** | 2023-2024 | Wide mutator set, integrates with pytest, supports AST-level mutations. |
| **mutmut** | 2021-2024 | Fast incremental mutation, HTML reporting, caching. |
| **MutPy** | 2016-2024 | Classic mutation operators, supports unittest. |
| **MutMut** | 2023 | Hybrid of mutpy & cosmicray, focuses on speed. |
| **Mutatest** | 2024 | Emphasises statistical analysis of mutation score. |

Sources: SBQS 2024 comparison [9](https://dl.acm.org/doi/full/10.1145/3701625.3701659), IEEE analysis [10](https://reu.techconf.org/document/01-Publications/An_Analysis_and_Comparison_of_Mutation_Testing_Tools_for_Python.pdf).

### 6.2 Techniques

- **Mutation Score** – % of killed mutants; higher score implies stronger test suite.
- **Selective Mutation** – Sample a subset of mutants to reduce runtime (e.g., strongly subsuming mutants).
- **Dynamic Mutant Generation** – Generate mutants on-the-fly during test generation (MuTAP).

### 6.3 Integration into Task-Generation Pipelines

1. Generate Candidate Tests (LLM, Pynguin, EvoSuite).
2. Run Mutation Analyzer on the candidate test suite.
3. Select Surviving Mutants as hard cases.
4. Feed Surviving Mutants back to the LLM (augmented prompt) to generate additional tests that kill them (MuTAP approach).
5. Validate that the final test suite detects >70% of mutants before publishing the task.

This loop improves test quality and provides an intrinsic difficulty metric (mutation score) for the generated task.

---

## 7. Task Difficulty Measurement

| Metric | What it Captures |
|---|---|
| **Cyclomatic Complexity** (McCabe) | Number of independent control-flow paths; predicts required test count. |
| **Cognitive Complexity** (SonarSource) | Human understandability; penalises nesting depth. |
| **Halstead Effort/Difficulty** | Operands/operators statistics; correlates with mental effort. |
| **Mutation Score** (as generated above) | Empirical test strength; lower score → harder task. |
| **Size / LOC** | Rough proxy for effort but coarse. |

Empirical studies (IBM, SonarSource, Frontiers 2022) show that no single metric fully predicts perceived difficulty; a combined model (Cyclomatic + Cognitive + Halstead) yields the best prediction [11](https://repowise.dev/blog/guides/nested-vs-cyclomatic-complexity) [12](https://www.ibm.com/think/topics/code-complexity).

---

## 8. Benchmark Leakage / Contamination

- **Definition** – Training data contains exact or near-duplicate instances of benchmark tasks, inflating scores.
- **Detection Methods**
  - String / n-gram overlap – Simple exact match against public corpora.
  - DiffMIA – Measures performance drop after semantics-preserving transformations; significant drop indicates memorisation.
  - LLM-based guessing – Model tries to predict masked test code; high success suggests prior exposure.
- **Case Studies** – NAACL 2024 survey of contamination across LLM benchmarks [13](https://aclanthology.org/2024.naacl-long.482.pdf); arXiv taxonomy of contamination [14](https://arxiv.org/html/2608.29463).
- **Mitigations** – Create clean subsets (SWE-bench Verified), enforce environmental isolation, and use dynamic test generation (e.g., Mutation-guided) to reduce reliance on static test content.

---

## 9. Existing Open-Source Systems (End-to-End Pipelines)

| System | Repo / Paper | What it Provides |
|---|---|---|
| **Change2Task** | https://arxiv.org/abs/2607.28591 | PR-to-task conversion, verification pipeline. |
| **Repo2RLEnv (code_instruct)** | https://github.com/huggingface/Repo2RLEnv | LLM-driven task, solution, test generation with Docker validation. |
| **SWE-gen** | https://github.com/abundant-ai/SWE-gen | Scalable PR-reverse engineering for multiple languages. |
| **Mini-SWE-agent** | https://github.com/SWE-agent/mini-swe-agent | Minimal agent implementation; useful as a reference for task-execution harness. |
| **ProjectEval** | https://github.com/RyanLoil/ProjectEval | Project-level benchmark + automated evaluation harness. |
| **CoverUp** | https://dl.acm.org/doi/10.1145/3729398 | High-coverage test generation for Python. |
| **MuTAP** | https://www.sciencedirect.com/science/article/pii/S0950584924000739 | LLM + mutation feedback loop for test generation. |
| **CosmicRay** (mutation) | https://github.com/sixty-north/cosmic-ray | Comprehensive Python mutation testing tool. |
| **mutmut** | https://github.com/boxed/mutmut | Fast, incremental mutation testing with HTML reports. |
| **Harbor (task schema)** | https://github.com/meta-ai/harbor | Standardised JSON task format used by many pipelines. |

### Limitations Overview

| Limitation | Affected Systems |
|---|---|
| Scalability to large monorepos | Change2Task (needs reproducible build), SWE-gen (container build time) |
| Multi-language support | Repo2RLEnv (Python-centric), CoverUp (Python only) |
| Test oracle quality | LLM-only generation (MuTAP still struggles with complex assertions) |
| Benchmark leakage | Any system that re-uses public GitHub repos without sanitisation |
| Resource-intensive validation | Docker-based pipelines (Change2Task, Repo2RLEnv) |

---

## 10. Gap Analysis & Open Problems

| Gap | Why it Matters | Potential Research Direction |
|---|---|---|
| Unified multi-language task generation | Most pipelines are Python-first; real-world codebases are polyglot. | Build language-agnostic extraction layers (e.g., using tree-sitter + LLM) and container templates per language. |
| Dynamic, mutation-guided difficulty scoring | Current difficulty metrics are static and often mis-aligned with actual agent effort. | Use mutation score as a first-order difficulty signal; calibrate with human solve time. |
| Zero-leakage benchmark construction | Contamination remains a threat, especially for open-source models. | Generate synthetic tasks via LLM and mutation testing, never drawing directly from public repos; publish only the pipeline. |
| Resource-efficient validation | Docker builds for each task become a bottleneck. | Explore layered caching (reuse base images) and lightweight sandbox runtimes (e.g., Firecracker). |
| Rich oracle generation (assertion quality) | Many LLM-generated tests lack strong assertions, reducing bug-finding power. | Combine property-based specs with mutation feedback (MuTAP) to synthesize stronger oracles. |
| Agent-trajectory metrics | pass@k does not capture tool-use efficiency. | Standardise trajectory logs (tool calls, edit distances) as part of benchmark reporting (see SWE-together). |

---

## 11. Technical Depth: Mutation Testing Integration

1. **Pipeline Hook** – After the initial test suite is generated (LLM or search-based), invoke a mutation testing tool (e.g., CosmicRay) on the reference solution.
2. **Mutant Set Reduction** – Apply selective mutation (e.g., only arithmetic and conditional mutants) to keep runtime < 5 min per task.
3. **Scoring** – Compute mutation score = killed_mutants / total_mutants. Use this as a difficulty label (low score → hard).
4. **Feedback Loop** – Feed the list of surviving mutants back into the LLM prompt:
   ```text
   Generate additional test cases that would fail on the following mutated versions:
   - Mutant 1: replace `if x > 0` with `if x >= 0`
   - Mutant 2: replace `a + b` with `a - b`
   ```
5. **Re-validation** – Re-run mutation analysis with the expanded test suite. Accept the task only if mutation score ≥ 70% and the suite still passes the reference solution.
6. **Metadata Export** – Store the final mutation score, list of killed mutants, and the full mutator configuration in the task JSON (Harbor schema) for downstream benchmarking.

This approach yields (a) a high-quality, oracle-rich test suite, (b) an intrinsic difficulty metric, and (c) a safeguard against test triviality.

---

## 12. Conclusions

- The state-of-the-art for generating coding tasks from real repositories now centers on PR-reversal pipelines (Change2Task, SWE-gen) and LLM-guided synthesis (Repo2RLEnv).
- SWE-bench remains the primary benchmark ecosystem, with several curated subsets and emerging project-level benchmarks (ProjectEval).
- Evaluation is moving beyond pass@k toward execution-centric and trajectory-aware metrics, yet consistency across studies is still lacking.
- Mutation testing offers a robust bridge between test generation and difficulty quantification; integrating tools like CosmicRay into task pipelines is increasingly feasible.
- Significant gaps persist in multi-language support, scalable validation, leakage-free benchmark creation, and rich oracle generation—prime opportunities for future research.

---

*Prepared by the Coding-Task-Factory Research Specialist (Agent 1).*