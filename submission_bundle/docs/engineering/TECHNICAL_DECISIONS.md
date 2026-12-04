# Technical Decisions Log

1. **Selected `pallets/click` (`8.5.1`) over `zod` / `jsoncpp`:** MutationGate's AST analysis, `pytest` runner, and `MutationRunner` are Python-native, enabling deep repository grounding without rewriting the entire stack.
2. **Subprocess Pytest Plugin Isolation (`PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`):** Added to `scrubbed_env()` in `mutationgate/sandbox.py` after diagnosing `test_b_m5.py` 3s timeout caused by third-party `pytest11` plugin autoloading. Cut full-suite runtime by >2x with zero assertion changes.
3. **Re-scoping Candidate 4 to `click.help_json_option`:** Upstream inspection of `repos/click/src/click/core.py` revealed `to_info_dict()` already exists; scoped Task 4 to an eager CLI decorator with lazy `import json` to pass `tests/test_imports.py::test_light_imports`.
4. **Harbor 0.25.0 `shared` Verifier Mode & LF Line Endings:** Explicitly enforced `\n` on `solve.sh` and `test.sh` (preventing Windows CRLF `/bin/bash^M` errors in Linux containers) and `pytest==9.2.0` pinning per `harbor lint`.
5. **OracleShield AST Scoping for `pass`-only Bodies:** Scoped `check_suspicious_behavior()` pass-only detection to `def test_*` functions so `@click.group() def cli(): pass` helpers in Click tests do not trigger false positives.
6. **Honest AgentProbe Telemetry:** Separated `naive_baseline_stub` from `reference_solution_sanity_check_not_live_llm` and live `llm` (`not_run_no_api_key` when offline).
