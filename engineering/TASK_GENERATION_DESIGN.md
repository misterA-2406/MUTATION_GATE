# Task Generation Design (`mutationgate/planner.py` & `mutationgate/generators/repo_factory.py`)

## 1. Track 1 Feature Planning (`TaskPlanner.plan_track1_features`)
- **Prohibited Types Excluded:** `fix_bug` and standalone `write_tests` are blocked in `track1_mode=True`.
- **Distinctness Guardrails:** Enforces unique `subsystem`, unique `public_interface`, and `token_jaccard <= 0.65` across `behavioral_requirement`s so reworded/renamed duplicates are rejected.
- **Grounding:** Maps each planned blueprint to actual AST-indexed modules and classes/symbols in `RepoMetadata`.

## 2. Repository-Grounded Patch & Test Generation (`RepoTaskFactory`)
- **Upstream Novelty Check (`check_upstream_novelty`):** Scans `src/` for proposed new public symbols before generation.
- **Isolated Working Copy:** Copies canonical `repos/click` into `tempfile.TemporaryDirectory`, applies changes, and extracts unified `git diff` (`fix.patch`), then resets (`git checkout -- .`) before validation.
- **Pre-Flight Matrix (on isolated copy with `PYTHONPATH=<work_repo>/src`):**
  1. `git apply --check` succeeds on `base_commit`.
  2. New feature tests (`tests/test_feature_<id>.py`) **FAIL** on untouched `base_commit`.
  3. Selected existing Click regression tests **PASS** on untouched `base_commit`.
  4. After `git apply`, feature tests **PASS** and regression tests **PASS**.
  5. `instruction.md` passes `check_instruction_leak()` (no added patch hunks or test code verbatim).
- **Bounded Retries:** Retries up to `max_retries` and raises `RuntimeError` if any pre-flight check fails (never silently accepts invalid tasks).
