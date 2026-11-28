# MutationGate — Comprehensive Test Execution Report

**Report Date:** November 28, 2026  
**Test Harness:** pytest 9.1.1 (Python 3.12.10, Win32)  
**Total Tests:** 56  
**Passed:** 56 (100%)  
**Failed:** 0  
**Skipped:** 0  
**Warnings:** 0  
**Total Duration:** 42.14 seconds

---

## 1. Test Execution Summary

```
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.1.1, pluggy-1.5.0
cachedir: .pytest_cache
rootdir: C:\Users\Alence\Downloads\Hackathons\Innodata AI Hackathon\Innodata AI Hackathon
plugins: anyio-4.15.1, Faker-36.2.2, asyncio-1.4.0, django-4.10.0
collected 56 items

mutationgate/test_b_m1.py::test_calculator_repo PASSED                   [  1%]
mutationgate/test_b_m1.py::test_package_repo PASSED                      [  3%]
mutationgate/test_b_m1.py::test_candidate_structure PASSED               [  5%]
mutationgate/test_b_m1.py::test_invalid_repo PASSED                      [  7%]
mutationgate/test_b_m1.py::test_output_serialization PASSED              [  8%]
mutationgate/test_b_m2.py::test_valid_spec_passes PASSED                 [ 10%]
mutationgate/test_b_m2.py::test_missing_required_fields PASSED           [ 12%]
mutationgate/test_b_m2.py::test_ambiguous_language_warnings PASSED       [ 14%]
mutationgate/test_b_m2.py::test_scope_too_broad PASSED                   [ 16%]
mutationgate/test_b_m2.py::test_problem_equals_expected PASSED           [ 17%]
mutationgate/test_b_m2.py::test_repository_grounding PASSED              [ 19%]
mutationgate/test_b_m2.py::test_complexity_mismatch PASSED               [ 21%]
mutationgate/test_b_m2.py::test_build_from_candidate PASSED              [ 23%]
mutationgate/test_b_m2.py::test_build_feature_candidate PASSED           [ 25%]
mutationgate/test_b_m2.py::test_export_json PASSED                       [ 26%]
mutationgate/test_b_m3.py::test_reference_solution_dataclass_and_serialization PASSED [ 28%]
mutationgate/test_b_m3.py::test_template_generator_for_test_task PASSED  [ 30%]
mutationgate/test_b_m3.py::test_template_generator_minimal_implementation PASSED [ 32%]
mutationgate/test_b_m3.py::test_sandbox_executor_passing_run PASSED      [ 33%]
mutationgate/test_b_m3.py::test_sandbox_executor_failing_run PASSED      [ 35%]
mutationgate/test_b_m3.py::test_sandbox_executor_timeout_handling PASSED [ 37%]
mutationgate/test_b_m3.py::test_sandbox_executor_output_parsing PASSED   [ 39%]
mutationgate/test_b_m3.py::test_reference_solution_generator_flow PASSED [ 41%]
mutationgate/test_b_m4.py::test_valid_spec_generation PASSED             [ 42%]
mutationgate/test_b_m4.py::test_feature_task_generation PASSED           [ 44%]
mutationgate/test_b_m4.py::test_test_task_generation PASSED              [ 46%]
mutationgate/test_b_m4.py::test_test_validator PASSED                    [ 48%]
mutationgate/test_b_m4.py::test_requirements_mapping PASSED              [ 50%]
mutationgate/test_b_m4.py::test_validator_with_reference PASSED          [ 51%]
mutationgate/test_b_m4.py::test_config_options PASSED                    [ 53%]
mutationgate/test_b_m4.py::test_json_export PASSED                       [ 55%]
mutationgate/test_b_m4.py::test_feature_vs_test_task PASSED              [ 57%]
mutationgate/test_b_m5.py::test_arithmetic_mutant_application PASSED     [ 58%]
mutationgate/test_b_m5.py::test_conditional_mutant_application PASSED    [ 60%]
mutationgate/test_b_m5.py::test_return_value_mutant_application PASSED   [ 62%]
mutationgate/test_b_m5.py::test_run_test_with_timeout_passing_and_failing PASSED [ 64%]
mutationgate/test_b_m5.py::test_mutation_runner_kills_mutants_and_computes_score PASSED [ 66%]
mutationgate/test_b_m5.py::test_mutation_runner_empty_code PASSED        [ 67%]
mutationgate/test_b_m6.py::test_hardcoded_expected_values_detection_and_clean PASSED [ 69%]
mutationgate/test_b_m6.py::test_monkeypatching_detection_and_clean PASSED [ 71%]
mutationgate/test_b_m6.py::test_skipped_assertions_detection_and_clean PASSED [ 73%]
mutationgate/test_b_m6.py::test_suspicious_behavior_detection_and_clean PASSED [ 75%]
mutationgate/test_b_m6.py::test_contradictions_check PASSED              [ 76%]
mutationgate/test_b_m6.py::test_run_all_checks_aggregation PASSED        [ 78%]
mutationgate/test_b_m7.py::test_agent_probe_passing_run PASSED           [ 80%]
mutationgate/test_b_m7.py::test_agent_probe_failing_run PASSED           [ 82%]
mutationgate/test_b_m7.py::test_agent_probe_timeout_handling PASSED      [ 83%]
mutationgate/test_b_m7.py::test_agent_probe_quota_guard PASSED           [ 85%]
mutationgate/test_b_m8.py::test_quality_gate_accepts_valid_task PASSED   [ 87%]
mutationgate/test_b_m8.py::test_quality_gate_rejects_on_low_mutation_score PASSED [ 89%]
mutationgate/test_b_m8.py::test_quality_gate_rejects_on_oracle_violation PASSED [ 91%]
mutationgate/test_b_m8.py::test_quality_gate_rejects_on_agent_probe_failure PASSED [ 92%]
mutationgate/test_b_m8.py::test_evidence_package_export PASSED           [ 94%]
mutationgate/test_b_m8.py::test_harbor_task_export PASSED                [ 96%]
mutationgate/test_ingestion.py::test_local_repo PASSED                   [ 98%]
mutationgate/test_ingestion.py::test_with_clone PASSED                   [100%]

============================= 56 passed in 42.14s =============================
```

---

## 2. Milestone Test Breakdown

| Milestone | Implementation Module | Test File | Test Count | Status |
|---|---|---|:---:|:---:|
| **B-M1: Repository Ingestion** | `ingestion.py` | `test_b_m1.py` | 5 | **5/5 PASSED** |
| **B-M2: Task Specification** | `specification.py` | `test_b_m2.py` | 10 | **10/10 PASSED** |
| **B-M3: Reference Solution** | `reference_solution.py` | `test_b_m3.py` | 8 | **8/8 PASSED** |
| **B-M4: Test Factory** | `test_factory.py` | `test_b_m4.py` | 9 | **9/9 PASSED** |
| **B-M5: Mutation Diagnostics** | `mutation.py` | `test_b_m5.py` | 6 | **6/6 PASSED** |
| **B-M6: OracleShield Checks** | `oracleshield.py` | `test_b_m6.py` | 6 | **6/6 PASSED** |
| **B-M7: Agent Probe** | `agent_probe.py` | `test_b_m7.py` | 4 | **4/4 PASSED** |
| **B-M8: Quality Gate (Triad)** | `quality_gate.py` | `test_b_m8.py` | 6 | **6/6 PASSED** |
| **Repository Ingestion Smokes** | `ingestion.py` | `test_ingestion.py` | 2 | **2/2 PASSED** |
| **Total Verified** | **All Core Modules** | **8 Test Suites** | **56** | **56/56 (100%) PASSED** |
