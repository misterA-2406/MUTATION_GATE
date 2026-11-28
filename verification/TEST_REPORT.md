# MutationGate — Comprehensive Test Execution Report

**Report Date:** November 28, 2026  
**Test Harness:** pytest 9.1.1 (Python 3.12.10, Win32)  
**Total Tests:** 50  
**Passed:** 50 (100%)  
**Failed:** 0  
**Skipped:** 0  
**Warnings:** 0  
**Total Duration:** 17.23 seconds

---

## 1. Test Execution Summary

```
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.1.1, pluggy-1.5.0
cachedir: .pytest_cache
rootdir: C:\Users\Alence\Downloads\Hackathons\Innodata AI Hackathon\Innodata AI Hackathon
plugins: anyio-4.15.1, Faker-36.2.2, asyncio-1.4.0, django-4.10.0
collected 50 items

mutationgate/test_b_m1.py::test_calculator_repo PASSED                   [  2%]
mutationgate/test_b_m1.py::test_package_repo PASSED                      [  4%]
mutationgate/test_b_m1.py::test_candidate_structure PASSED               [  6%]
mutationgate/test_b_m1.py::test_invalid_repo PASSED                      [  8%]
mutationgate/test_b_m1.py::test_output_serialization PASSED              [ 10%]
mutationgate/test_b_m2.py::test_valid_spec_passes PASSED                 [ 12%]
mutationgate/test_b_m2.py::test_missing_required_fields PASSED           [ 14%]
mutationgate/test_b_m2.py::test_ambiguous_language_warnings PASSED       [ 16%]
mutationgate/test_b_m2.py::test_scope_too_broad PASSED                   [ 18%]
mutationgate/test_b_m2.py::test_problem_equals_expected PASSED           [ 20%]
mutationgate/test_b_m2.py::test_repository_grounding PASSED              [ 22%]
mutationgate/test_b_m2.py::test_complexity_mismatch PASSED               [ 24%]
mutationgate/test_b_m2.py::test_build_from_candidate PASSED              [ 26%]
mutationgate/test_b_m2.py::test_build_feature_candidate PASSED           [ 28%]
mutationgate/test_b_m2.py::test_export_json PASSED                       [ 30%]
mutationgate/test_b_m3.py::test_reference_solution_dataclass_and_serialization PASSED [ 32%]
mutationgate/test_b_m3.py::test_template_generator_for_test_task PASSED  [ 34%]
mutationgate/test_b_m3.py::test_template_generator_minimal_implementation PASSED [ 36%]
mutationgate/test_b_m3.py::test_sandbox_executor_passing_run PASSED      [ 38%]
mutationgate/test_b_m3.py::test_sandbox_executor_failing_run PASSED      [ 40%]
mutationgate/test_b_m3.py::test_sandbox_executor_timeout_handling PASSED [ 42%]
mutationgate/test_b_m3.py::test_sandbox_executor_output_parsing PASSED   [ 44%]
mutationgate/test_b_m3.py::test_reference_solution_generator_flow PASSED [ 46%]
mutationgate/test_b_m4.py::test_valid_spec_generation PASSED             [ 48%]
mutationgate/test_b_m4.py::test_feature_task_generation PASSED           [ 50%]
mutationgate/test_b_m4.py::test_test_task_generation PASSED              [ 52%]
mutationgate/test_b_m4.py::test_test_validator PASSED                    [ 54%]
mutationgate/test_b_m4.py::test_requirements_mapping PASSED              [ 56%]
mutationgate/test_b_m4.py::test_validator_with_reference PASSED          [ 58%]
mutationgate/test_b_m4.py::test_config_options PASSED                    [ 60%]
mutationgate/test_b_m4.py::test_json_export PASSED                       [ 62%]
mutationgate/test_b_m4.py::test_feature_vs_test_task PASSED              [ 64%]
mutationgate/test_b_m5.py::test_arithmetic_mutant_application PASSED     [ 66%]
mutationgate/test_b_m5.py::test_conditional_mutant_application PASSED    [ 68%]
mutationgate/test_b_m5.py::test_return_value_mutant_application PASSED   [ 70%]
mutationgate/test_b_m5.py::test_run_test_with_timeout_passing_and_failing PASSED [ 72%]
mutationgate/test_b_m5.py::test_mutation_runner_kills_mutants_and_computes_score PASSED [ 74%]
mutationgate/test_b_m5.py::test_mutation_runner_empty_code PASSED        [ 76%]
mutationgate/test_b_m6.py::test_hardcoded_expected_values_detection_and_clean PASSED [ 78%]
mutationgate/test_b_m6.py::test_monkeypatching_detection_and_clean PASSED [ 80%]
mutationgate/test_b_m6.py::test_skipped_assertions_detection_and_clean PASSED [ 82%]
mutationgate/test_b_m6.py::test_suspicious_behavior_detection_and_clean PASSED [ 84%]
mutationgate/test_b_m6.py::test_contradictions_check PASSED              [ 86%]
mutationgate/test_b_m6.py::test_run_all_checks_aggregation PASSED        [ 88%]
mutationgate/test_b_m7.py::test_agent_probe_passing_run PASSED           [ 90%]
mutationgate/test_b_m7.py::test_agent_probe_failing_run PASSED           [ 92%]
mutationgate/test_b_m7.py::test_agent_probe_timeout_handling PASSED      [ 94%]
mutationgate/test_b_m7.py::test_agent_probe_quota_guard PASSED           [ 96%]
mutationgate/test_ingestion.py::test_local_repo PASSED                   [ 98%]
mutationgate/test_ingestion.py::test_with_clone PASSED                   [100%]

============================= 50 passed in 17.23s =============================
```

---

## 2. Test Coverage & Invariant Verification

- **Isolation Invariant**: Every test that performs execution (`SandboxExecutor`, `MutationRunner`, `AgentProbe`) creates and executes within a short-lived `tempfile.TemporaryDirectory()`.
- **Timeout Invariant**: Timeouts are enforced via `subprocess.run(timeout=...)` on both mutants and agent probe runs.
- **Cross-Platform Invariant**: Zero POSIX `/tmp` paths; all paths use `Path` from `pathlib` and dynamic temp dirs.
- **Truth-in-Reporting Invariant**: No mocked test results. All 50 tests execute real Python modules and assert real properties.
