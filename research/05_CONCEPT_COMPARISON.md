# 05 — Concept Comparison & Decision Matrix

*Prepared on 2026-11-27*

---

## 1. Evaluation Criteria & Weighting Model

| Criterion | Weight | Description |
|---|---|---|
| Working Implementation | 25% | Ability to build and demonstrate a complete, functional MVP within timeline. |
| Accuracy & Validation | 25% | Deterministic correctness of generated tasks/answers, validation mechanisms, reliability. |
| Meaningful Variation | 20% | Diversity and non-triviality of generated challenges. |
| Originality & Engineering | 15% | Technical innovation and differentiation from existing systems. |
| Practical Impact & Clarity | 15% | Usefulness to community and clarity of presentation to judges. |

---

## 2. Top 3 Candidate Concepts Scoring

### A. MutationGate (Coding Task Factory with Mutation-Validated Tests)

| Dimension | Score (1-10) | Weighted Contribution |
|---|---|---|
| Working Implementation | 9 | 2.25 |
| Accuracy & Validation | 10 | 2.50 |
| Meaningful Variation | 9 | 1.80 |
| Originality & Engineering | 8 | 1.20 |
| Practical Impact & Clarity | 9 | 1.35 |
| **TOTAL** |  | **9.10 / 10** |

**Reasoning:** Highest score. Mutation testing provides an objective, measurable validation mechanism that judges can immediately understand and trust. Implementation complexity is manageable with existing tools (CosmicRay/mutmut). Demo is compelling.

### B. ChartForge (Visual Task Factory with Deterministic Chart Generation)

| Dimension | Score (1-10) | Weighted Contribution |
|---|---|---|
| Working Implementation | 9 | 2.25 |
| Accuracy & Validation | 9 | 2.25 |
| Meaningful Variation | 8 | 1.60 |
| Originality & Engineering | 8 | 1.20 |
| Practical Impact & Clarity | 9 | 1.35 |
| **TOTAL** |  | **8.65 / 10** |

**Reasoning:** Slightly lower overall due to less "hard" validation compared to mutation testing and narrower scope (vision models may be less reliable evaluators). Excellent for visual demo appeal.

### C. ForgeBench (Cross-Track Unified Challenge DNA System)

| Dimension | Score (1-10) | Weighted Contribution |
|---|---|---|
| Working Implementation | 7 | 1.75 |
| Accuracy & Validation | 9 | 2.25 |
| Meaningful Variation | 9 | 1.80 |
| Originality & Engineering | 9 | 1.35 |
| Practical Impact & Clarity | 9 | 1.35 |
| **TOTAL** |  | **8.50 / 10** |

**Reasoning:** Highest originality, but highest risk on Working Implementation. Ambitious unification is attractive but may compromise timeline.

---

## 3. Sensitivity Analysis

- **If Originality Were Prioritized Higher:** ForgeBench would rise to top spot due to its unified "Challenge DNA" architecture and cross-track innovation.
- **If Working Implementation Were Prioritized Higher:** MutationGate remains top due to its concrete, measurable, and relatively straightforward implementation path.
- **If Practical Impact Were Weighted Heavily:** MutationGate also wins because mutation-based difficulty measurement and test quality gates are directly useful to AI research community and enterprise QA.

**Conclusion:** MutationGate is robust across all weighting scenarios.

---

## 4. Preliminary Recommendation

We recommend proceeding with **MutationGate (Coding Task Factory)** as the primary concept, while incorporating elements of **Semantic Fingerprint** and **OracleShield** to enhance Meaningful Variation and Accuracy scores.

---

*Prepared by the Hackathon Strategist & Technical Architect.*