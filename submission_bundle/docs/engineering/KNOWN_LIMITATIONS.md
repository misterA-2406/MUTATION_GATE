# MutationGate — Known Limitations & Honest Competition Claims

1. **Curated Track 1 Blueprints vs. Arbitrary Repo Generation:**
   - The 5 validated `pallets/click` Track 1 tasks are synthesized from curated, repository-specific feature blueprints in `mutationgate/generators/repo_factory.py` and verified against the real `repos/click` codebase via `git diff` and `pytest`. General-purpose task generation (`TemplateGenerator` / `LLMGenerator`) is separate and operates on standalone snippet bundles rather than arbitrary multi-file repositories.
2. **AST Repository Analysis Scope:**
   - `RepositoryIngestor` uses Python `ast.parse` to extract modules, classes, functions, signatures, and syntax errors. It provides syntactic structure indexing, not full runtime or cross-file type-inference semantics.
3. **Live LLM AgentProbe Execution:**
   - `AgentProbe(runner_name="llm")` makes a real OpenAI-compatible HTTP call and executes the generated code in `scrubbed_env()` without falling back to `solution_code`. However, without `MUTATIONGATE_LLM_API_KEY` or `OPENAI_API_KEY` configured, live LLM evaluation is unavailable and returns `pass_fail="error"` (`live_llm=False`). All 5 archived Track 1 Triad runs used `naive_baseline` + Harbor `nop`/`oracle` as empirical bounds.
4. **Calibration Sample Size:**
   - The `CalibrationPool` pilot (`n=5` default, `n=20` expanded) is exploratory and uses `template-only` / `naive_baseline` runners rather than a large-scale live LLM benchmark; statistical correlations must not be overclaimed as universal task-difficulty laws.
5. **OracleShield Static Checks:**
   - `OracleShield` detects specific demonstrable patterns (hardcoded literal assertions/tables, monkeypatching, skipped assertions, empty/pass-only tests, and heuristic contradictions). Heuristic `check_contradictions` can produce false positives on negated acceptance criteria (e.g., `"Do not ..."`), so Track 1 Triad runs scope `OracleShield` to the patch-touched AST definitions and feature test code. Static checks are not proof against all possible forms of cheating.
6. **Subprocess Sandbox Isolation:**
   - `mutationgate/sandbox.py` scrubs sensitive env vars, disables pytest plugin autoload, kills process trees on timeout, and applies POSIX `RLIMIT_CPU`/`RLIMIT_AS` on Linux/macOS. On Windows, OS-level memory/CPU/network isolation is not enforced by `subprocess.Popen`—strong container isolation is provided by Harbor Docker execution, not local Windows subprocesses.
7. **Host Deployment Boundary:**
   - Default configuration binds to `127.0.0.1` for local demonstration. Exposed deployments must set `MUTATIONGATE_API_TOKEN` and `MUTATIONGATE_PUBLIC_MODE=1`.
