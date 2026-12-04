# 07 — Triad Innovation Review

MutationGate's core technical differentiator is the **Adaptive Triad Quality Gate** (`mutationgate/quality_gate.py`), which combines three orthogonal verification signals rather than relying on circular LLM-as-a-judge scoring. Below is an honest, source-code-level evaluation of each component and how it must integrate with mandatory **Harbor 0.25.x** validation.

---

## 1. Component-by-Component Assessment

### Signal 1: Mutation Diagnostics (`mutationgate/mutation.py`)
- **Is it functional?** **Yes** (for single-file Python modules). `MutationRunner` generates bounded arithmetic, conditional, and return-value mutants, deduplicates via `ast.dump`, runs each mutant in a scrubbed `pytest` subprocess with process-group timeout cleanup, and computes both raw `mutation_score` and `adjusted_mutation_score`.
- **Correctly integrated?** Integrated into `QualityGate.evaluate()`. However, `_run_mutant_subprocess()` writes a single `solution.py` / `{module_name}.py` to a temp dir, so it **cannot currently mutate files inside an installed multi-file repository like `pallets/click`**.
- **Measurable & Reproducible?** Yes — supports `seed`, `max_mutants`, `operator_mix`, and per-mutant records.
- **Competition Relevance:** **High.** The official guide (`PDF p. 3`) explicitly states: *"Mutation testing (proving tests detect deliberately broken implementations) is strongly recommended."*
- **Action:** **RETAIN & UPGRADE.** Extend `MutationRunner` to mutate the *target patched lines/files* inside a copy of the `pallets/click` working tree and run the task's `fail_to_pass` tests against each mutant.

### Signal 2: OracleShield (`mutationgate/oracleshield.py`)
- **Is it functional?** **Yes.** Runs 5 static checks (`HARDCODED_EXPECTED`, `MONKEYPATCHING`, `SKIPPED_ASSERTIONS`, `SUSPICIOUS_BEHAVIOR`, `CONTRADICTIONS`) and returns line-numbered AST findings.
- **Correctly integrated?** Integrated into `QualityGate.evaluate()`, with `CONTRADICTIONS` keyword-mismatch downgraded to `FLAGGED` unless `strict_oracle=True`.
- **Limitations / False-Positive Risks:**
  1. `check_hardcoded_expected_values()` flags `assert var == "str"` or `assert var == 42`. In real `pallets/click` tests (`result = runner.invoke(...); assert result.exit_code == 2`), this regex can trigger false positives on legitimate CLI output/exit-code assertions.
  2. `check_suspicious_behavior()` checks for `from <module_name> import ...`, which assumes a single flat module name rather than `import click` / `from click.testing import CliRunner`.
- **Action:** **RETAIN & CALIBRATE.** Adapt import/assertion patterns for real repository packages (`click.*`, `CliRunner`) and ensure zero false positives on valid `pallets/click` feature tests while preserving anti-cheat detection (`assert True`, `except: pass`, monkeypatching the unit under test).

### Signal 3: Agent Probe (`mutationgate/agent_probe.py`)
- **Is it functional?** **Partially — misleading in default mode.** When `runner_name="template-only"` (the default), `_execute_agent_probe()` writes the **reference `solution_code` itself** to `solution.py`, runs `pytest`, and fabricates `token_info` from character counts (`len(solution_code) + len(test_code)`).
- **Independently useful as currently built?** **No.** Testing the reference solution against its own tests is redundant with `PreFlight` (`fail_to_pass_ok`) and does not measure AI agent solvability. Only `runner_name="naive_baseline"` provides a useful negative sanity check (confirming a trivial stub fails).
- **Reproducible & Competition Relevant?** Only if connected to a real single-agent solver (or Harbor agent run) with real API telemetry, **or** clearly scoped as a `naive_baseline` + `oracle_sanity` check when offline.
- **Action:** **REFACTOR & HONESTLY LABEL.**
  1. Rename/separate `oracle_sanity` (reference solution check) from `llm_agent_probe` (real LLM solver given only `instruction.md` + base repo).
  2. Never report character-count estimates as real LLM token usage without an explicit `estimated_offline_stub` label, or wire `AgentProbe` to optionally execute a real single-agent Harbor run (`harbor run -a <agent>`) when API keys are configured.

---

## 2. How the Triad Operates Alongside Harbor (Never Replacing It)

**Core Rule:** Harbor `nop` (reward `0.0`) and `oracle` (reward `1.0`) in Docker are **mandatory competition gates**. The Triad Quality Gate is an **upstream & complementary quality filter**, not a substitute for Harbor.

Recommended two-tier verification architecture:

```text
Generated Task Candidate (pallets/click @ base_commit + fix.patch + feature tests)
   │
   ▼  TIER 1: MutationGate Triad Pre-Export Gate (Fast, Repo-Grounded)
      ├─ Pre-Flight: FAIL->PASS on base_commit vs patched repo + 3x flakiness + instruction leak check
      ├─ Signal 1 (Mutation Diagnostics): Mutate patched hunks -> verify feature tests kill >= 60% mutants
      ├─ Signal 2 (OracleShield): Verify no anti-cheat patterns, no monkeypatching, no skipped assertions
      └─ Signal 3 (Agent Probe): Verify naive_baseline fails (0% pass) & optional live LLM agent probe
   │
   ▼  EXPORT: Harbor 0.25.x Task Package Directory
   │
   ▼  TIER 2: Mandatory Harbor 0.25.x Docker Validation (Authoritative Gate)
      ├─ harbor run -p <task_dir> -a nop    -k 1 -o <out> --no-delete -y  ==> MUST be reward 0.0
      └─ harbor run -p <task_dir> -a oracle -k 1 -o <out> --no-delete -y  ==> MUST be reward 1.0
```

This preserves MutationGate's genuine innovation (proving test suites catch deliberately broken mutants and anti-cheat patterns, directly addressing the PDF's *"Mutation testing (proving tests detect deliberately broken implementations) is strongly recommended"*) while strictly obeying Harbor 0.25.x grading.
