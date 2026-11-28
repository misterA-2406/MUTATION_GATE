# 08 — Risks & Kill Criteria

*Prepared on 2026-11-27*

---

## 1. Risk Matrix

| Risk | Probability | Impact | Mitigation |
|---|---|---|---|
| **Docker sandbox failures** (build issues, dependency conflicts) | High | High | Use minimal base images; pre-build base images; fall back to local venv execution. |
| **LLM-generated reference solutions fail tests** | Medium | High | Implement iterative refinement loop: LLM fix → re-test until pass or max retries. |
| **Mutation testing too slow** (>10 min per task) | High | Medium | Use selective mutation (arithmetic + conditional only); sample mutants. |
| **Benchmark contamination** (repos contain training data overlap) | Medium | Medium | Sanitize repos; avoid well-known SWE-bench repos; document sources. |
| **API rate limits / token exhaustion** | Medium | High | Use FreeLLMAPI routing; batch requests; cache responses; fallback to smaller models. |
| **Visual track demo failure** (if we pivot) | N/A | N/A | Not applicable if Coding Track chosen. |
| **Agent evaluation not reproducible** | Medium | Medium | Fix seeds; record exact model versions; log all telemetry. |

---

## 2. Kill Criteria (Do Not Proceed Without These)

We will **abandon** or **pivot away from** the MutationGate concept if any of the following occur:

1. **Cannot generate reference implementations** that pass tests in >70% of attempts after 3 LLM refinement iterations.
2. **Mutation testing runtime** exceeds 15 minutes per task after selective optimization.
3. **No correlation** found between mutation score and agent difficulty after testing 20 tasks.
4. **Core pipeline** cannot be demonstrated end-to-end (task → test → mutation → agent run) in a live demo without manual intervention.
5. **Token budget** exceeded such that >50% of 1M token allocation consumed before MVP completion.

---

## 3. Pivot Options

If MutationGate fails kill criteria:

| Pivot Target | Reason |
|---|---|
| **ChartForge** (Visual Task Factory) | Deterministic rendering is more reliable than code execution sandbox. |
| **ForgeBench** (Cross-Track) | If both code and visual sub-components partially work, unify them. |

---

*Prepared by the Hackathon Strategist & Technical Architect.*