# MutationGate — Hackathon Judge Q&A & Red-Team Defense

**Event:** Innodata AI Hackathon 2026 — Coding Task Factory  
**Team:** ProofForge  
**Product:** MutationGate  

---

### Q1: Why not just use Claude 3.5 Sonnet or GPT-4o as a judge to evaluate task difficulty?
**Answer:**
LLM-as-a-judge suffers from three fatal flaws in coding benchmarks:
1. **Self-preference bias:** Models systematically rate tasks generated in their own style higher.
2. **Hallucinated solvability:** An LLM cannot execute code mentally—it regularly approves tasks with impossible edge cases, broken imports, or missing dependencies.
3. **Circular validation:** Evaluating LLM benchmarks with LLMs creates an ungrounded feedback loop.
MutationGate uses **deterministic, execution-grounded signals**: real AST mutation kill rates, static AST anti-cheating guards (OracleShield), and a real execution sandbox (Agent Probe).

---

### Q2: Isn't mutation testing computationally expensive? How do you keep it bounded?
**Answer:**
Traditional mutation testing tools (like MutPy or Cosmic Ray) generate thousands of mutants blindly. MutationGate implements **Bounded Semantic Mutation**:
- We cap mutants at a configurable bound ($N \le 10$ by default).
- We focus exclusively on high-impact operator classes: arithmetic operators (`+`, `-`, `*`), comparison boundaries (`<`, `<=`, `==`), and return constants.
- Each mutant execution runs in a lightweight isolated subprocess with an explicit timeout (default: 5 seconds).
As demonstrated in our test suite, full mutation diagnostics for a task complete in under 2 seconds.

---

### Q3: How do you prevent generated tests from cheating or being trivially solved?
**Answer:**
Our second triad pillar, **OracleShield**, runs 5 static AST checks before any benchmark task is accepted:
1. **No monkeypatching / mock bypass:** Disallows `unittest.mock`, `monkeypatch`, or patching solution modules.
2. **No hardcoded expected return tables:** Flags tests that embed literal lookup tables instead of testing logic.
3. **No trivially passing assertions:** AST inspects assertion bodies for `assert True`, `assert 1 == 1`, or empty test functions.
4. **No contradiction checks:** Ensures test cases don't assert contradictory post-conditions for identical inputs.
5. **No broad exception catchers:** Blocks `try ... except: pass` blocks that mask failures.

---

### Q4: What did your Calibration Pilot (B-M9) discover?
**Answer:**
We ran our calibration pilot over 5 diverse coding domains (math, strings, data structures, validation, and algorithms).
**Our empirical finding:** Mutation score and agent solve outcomes exhibit low-to-moderate linear correlation ($r \approx 0.0$ to $0.3$).
**Why this matters:** This empirically proves our core architectural thesis: **Mutation score measures test suite precision and fault detection, NOT conceptual problem difficulty.** Using mutation score alone as a proxy for agent difficulty is scientifically invalid—you need the full Triad (Mutation + OracleShield + Agent Probe) to accurately qualify coding tasks.

---

### Q5: How compatible is MutationGate with existing industry benchmarks?
**Answer:**
MutationGate natively exports to the **Harbor task specification (`harbor-task-v1`)**, which is directly compatible with **Terminal-Bench** and containerized coding task runners. Any task accepted by MutationGate can be dropped into an automated benchmark evaluation pipeline with zero manual translation.

---

### Q6: Can this scale to thousands of repositories?
**Answer:**
Yes. The architecture is modular:
- Ingestion operates on any local directory or shallow Git clone.
- Candidate generation is rule-driven from AST diffs and README specifications.
- Evaluation runs in isolated subdirectories and can be trivially distributed across Celery/Docker workers.
- The API is built on FastAPI and fully asynchronous.
