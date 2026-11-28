# 03 — Existing Solutions and Benchmarks Catalog

## 1. Comprehensive Systems Inventory

This document consolidates the most relevant existing systems, research papers, GitHub projects, and benchmarks identified during our deep research across both tracks.

### A. Coding Task Factory Ecosystem

| System Name | Type | Source / Citation | Core Functionality | Hackathon Relevance |
|---|---|---|---|---|
| **SWE-bench** | Benchmark | [GitHub](https://github.com/SWE-bench/SWE-bench) | Real-world GitHub issue resolution (Python). Includes Lite & Verified subsets. | Gold standard for evaluation; our target evaluation benchmark. |
| **Change2Task** | Paper + Pipeline | [arXiv](https://arxiv.org/abs/2607.28591) | Converts merged PRs into executable tasks via Patch Reversal, Code Mapping, or Agent Reconstruction. | Direct competitor/prior art; our mechanism must differentiate (e.g., mutation testing loop). |
| **SWE-gen** | Tool / Open Source | [GitHub](https://github.com/abundant-ai/SWE-gen) | Automated PR reversal to generate multi-language coding tasks in Docker environments. | Baseline for PR-reversal approach; we can improve on mutation validation. |
| **Repo2RLEnv (code_instruct)** | Framework | [GitHub](https://github.com/huggingface/Repo2RLEnv) | LLM-driven synthesis of tasks, solutions, and tests with Docker validation. | Shows feasibility of LLM synthesis; we add mutation testing for robustness. |
| **Harbor** | Schema / Framework | [GitHub](https://github.com/meta-ai/harbor) | Standardized JSON task schema and validation toolset. | Use their schema for output format compatibility. |
| **CosmicRay / mutmut** | Mutation Tools | [CosmicRay](https://github.com/sixty-north/cosmic-ray), [mutmut](https://github.com/boxed/mutmut) | AST-based mutation testing for Python test suites. | Core dependency for our mutation validation gate. |
| **MuTAP** | Research Paper | [ScienceDirect](https://www.sciencedirect.com/science/article/pii/S0950584924000739) | LLM + mutation feedback loop to iteratively improve test suites. | Technical foundation for our test quality assurance. |
| **ProjectEval** | Benchmark | [GitHub](https://github.com/RyanLoil/ProjectEval) | Project-level code generation benchmark (20 projects). | Reference for project-level vs function-level task scope. |
| **Mini-SWE-agent** | Reference Agent | [GitHub](https://github.com/SWE-agent/mini-swe-agent) | Minimal 100-line agent for SWE-bench tasks. | Lightweight evaluation agent we can adapt. |

### B. Visual Task Factory Ecosystem

| System Name | Type | Source / Citation | Core Functionality | Hackathon Relevance |
|---|---|---|---|---|
| **ChartQA** | Benchmark | [ACL](https://aclanthology.org/2022.findings-acl.177/), [GitHub](https://github.com/vis-nlp/chartqa) | Real-world chart reasoning with human + machine questions. | Baseline visual reasoning benchmark. |
| **FigureQA / DVQA** | Synthetic Benchmarks | [Microsoft](https://www.microsoft.com/en-us/research/project/figureqa-dataset/), [GitHub DVQA](https://github.com/kushalkafle/DVQA_dataset) | Programmatically generated bar charts with relational questions. | Proof that code-generated charts work for evaluation. |
| **PlotQA** | Synthetic Benchmark | [GitHub](https://github.com/iitmnlp/PlotQA), [WACV 2020](https://openaccess.thecvf.com/content_WACV_2020/html/Methani_PlotQA_Reasoning_over_Scientific_Plots_WACV_2020_paper.html) | Large-scale scientific plot reasoning. | Shows scalability of synthetic chart generation. |
| **CLEVR / Kubric** | Synthetic 3D Benchmarks | [Stanford](https://cs.stanford.edu/people/jcjohns/clevr/), [CVPR 2022](https://openaccess.thecvf.com/content/CVPR2022/papers/Greff_Kubric_A_Scalable_Dataset_Generator_CVPR_2022_paper.pdf) | Programmatic 3D scene generation with compositional questions. | Reference for deterministic scene generation. |
| **UniChart** | Model + Benchmark | [ACL](https://aclanthology.org/2023.emnlp-main.906), [GitHub](https://github.com/vis-nlp/UniChart) | Unified chart understanding model and evaluation. | Target model for our visual evaluation. |
| **ChartX / ChartVLM** | Benchmark | [GitHub](https://github.com/InternScience/ChartVLM), [arXiv](https://arxiv.org/html/2402.12185v5) | 18 chart types, code-grounded QA. | Diversity target for our chart generator. |
| **ChartM3** | Generation Pipeline | [arXiv](https://arxiv.org/html/2511.02415) | Multi-stage code-driven pipeline for complex chart reasoning data. | Direct competitor for synthetic chart generation. |
| **GQA / NLVR2** | Real-World Reasoning | [Stanford GQA](https://cs.stanford.edu/people/dorarad/gqa/), [Cornell NLVR](https://lil.nlp.cornell.edu/nlvr) | Compositional visual reasoning benchmarks. | Reference for compositional question complexity. |
| **DocVQA / InfoVQA** | Document VQA | [WACV 2022](https://openaccess.thecvf.com/content/WACV2022/papers/Mathew_InfographicVQA_WACV_2022_paper) | Infographic and document understanding. | Edge case coverage for layout-heavy tasks. |

---

## 2. Summary of Competitive Gaps

1. **Coding Track Gap:** No existing system combines mutation-tested oracle validation with semantic diversity scoring in a single pipeline.
2. **Visual Track Gap:** Most synthetic visual benchmarks use simple templates; no system dynamically generates adversarial multi-step reasoning chains with guaranteed ground truth.
3. **Cross-Track Gap:** No unified framework exists that applies the same "Challenge DNA" + mutation verification philosophy across both code and visual domains.