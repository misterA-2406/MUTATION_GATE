# 00 — INNODATA AI HACKATHON 2026: INTELLIGENCE & CRITERIA STRATEGY

## 1. OFFICIAL HACKATHON TIMELINE & CONSTRAINTS

| Event / Milestone | Date | Strategic Takeaway |
|---|---|---|
| Registration Opened | 10 November 2026 | Early competition phase underway |
| Explainer Session | 19 November 2026 | Challenge scope clarified |
| AMA Session | 02 December 2026 | Final technical clarification window |
| **Submission Deadline** | **06 December 2026 (11:59 PM IST)** | Hard stop for code, docs, and demo video |
| Evaluation Phase | 07–14 December 2026 | Automated & human evaluation by Innodata jury |
| Mentor Connect | 15 December 2026 | Finalists prepped for stage demo |
| **Grand Finale** | **20 December 2026 (New Delhi)** | Live physical presentation and evaluation |

---

## 2. EVALUATION CRITERIA DECONSTRUCTION & STRATEGIC SCORING LEVERS

To achieve top placement, our architecture must directly align with the judging rubric weightings:

### A. Working Implementation (25%)
- **What Judges Look For:** End-to-end operational pipeline, real execution, working CLI/UI, clean logs, functional generation and evaluation loop.
- **Key Risk:** Building a slide deck or speculative architecture that fails on live or un-seeded inputs.
- **Strategic Imperative:** The MVP must be completely functional out of the box with zero manual intervention needed to run a benchmark cycle.

### B. Accuracy & Validation (25%)
- **What Judges Look For:** Independent verification of ground truth, automated test execution, rejection of invalid tasks, zero reliance on unverified LLM assertions.
- **Key Risk:** "LLM evaluating LLM" without deterministic ground truth (circular reasoning bug).
- **Strategic Imperative:** Implement deterministic verification (e.g. mutation testing for code, programmatically rendered SVG/Canvas coordinates for vision).

### C. Meaningful Variation (20%)
- **What Judges Look For:** Non-trivial challenge diversity across complexity, architecture, edge cases, visual patterns, domain logic.
- **Key Risk:** Generating superficial variations (e.g. changing variable names or color hex codes).
- **Strategic Imperative:** Build explicit "Variation Fingerprinting" / "Challenge DNA" metrics that quantify semantic diversity across generated tasks.

### D. Originality & Engineering Depth (15%)
- **What Judges Look For:** Architectural innovation beyond basic prompt engineering or thin wrappers over SWE-bench/Vision APIs.
- **Key Risk:** Building a standard wrapper over open-source benchmark generators.
- **Strategic Imperative:** Introduce novel engineering mechanisms (e.g. AST-driven mutation-validated test quality gates, programmatic multi-layered visual challenge generation).

### E. Practical Impact & Clarity (15%)
- **What Judges Look For:** Clear real-world utility for AI evaluation, benchmark creation, enterprise QA, and clear presentation/demonstration.
- **Key Risk:** Overly academic complexity without clean visualization or practical usefulness.
- **Strategic Imperative:** High-impact UI dashboard showing live agent execution, scorecard, benchmark analytics, and downloadable task suites.

---

## 3. TRACK COMPARISON SUMMARY

| Track Feature | Challenge A: Coding Task Factory | Challenge B: Visual Task Factory |
|---|---|---|
| **Core Objective** | Generate realistic software tasks, reference implementations, automated tests, and evaluate coding agents. | Generate synthetic visual challenges/charts, questions, deterministic ground truth, and evaluate vision models. |
| **Ground Truth Method** | Automated test suites (pytest/unittest) + execution sandbox + mutation coverage. | Programmatic rendering engines (Matplotlib, D3, SVG, Cairo) + exact coordinate/value metadata. |
| **Verification Overhead** | High (requires sandbox code execution, environment setup, dependency management). | Moderate (requires vision model API inference, image rendering, deterministic string/number matching). |
| **Deterministic Guarantee** | High (tests pass or fail on actual code execution). | 100% Deterministic (values known prior to image generation). |
| **Demo Appeal** | High (seeing an AI agent try and fail/pass real bug fixes). | High (visual split-screen showing generated chart vs vision model output). |

---

## 4. TEAM CAPABILITIES & RESOURCE CONSTRAINTS

- **Core Stack:** Python 3.11+, FastAPI, React, SQLite/PostgreSQL, Docker.
- **AI Infrastructure:** Claude Code, Anthropic API, FreeLLMAPI routing for multi-model evaluation (Claude, OpenAI, Gemini, Llama).
- **Compute / Token Allocation:** ~1 Million tokens available. Token efficiency is critical; execution sandboxes and visual renderers must run locally without unnecessary LLM overhead.
