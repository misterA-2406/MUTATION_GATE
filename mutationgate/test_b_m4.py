"""Test suite for B-M4: Test Factory."""

import sys
sys.path.insert(0, '.')

import json
import os
from mutationgate.ingestion import RepositoryIngestor
from mutationgate.specification import TaskSpecBuilder
from mutationgate.test_factory import TestFactory, TestFactoryConfig
# TestValidator is defined inline in test_factory.py; import functions directly
import sys
sys.path.insert(0, '.')
from mutationgate.test_factory import TestFactory, TestCase, TestSuite, TestFactoryConfig, TestValidator


def create_minimal_spec() -> Tuple[TaskSpec, RepositoryIngestor]:
    """Create a minimal valid TaskSpec for testing."""
    ingestor = RepositoryIngestor()
    metadata = ingestor.ingest_repository('/tmp/test_python_repo')
    candidates = ingestor.extract_candidate_tasks(metadata)

    builder = TaskSpecBuilder('/tmp/test_python_repo')
    spec = builder.build_from_candidate(candidates[0], metadata)
    return spec, metadata


def test_valid_spec_generation():
    """A well-formed spec should generate a test suite."""
    spec, metadata = create_minimal_spec()

    factory = TestFactory()
    test_suite = factory.generate_from_spec(spec, metadata)

    assert len(test_suite.test_cases) > 0, "Should generate at least one test case"
    assert test_suite.task_id == spec.task_id
    assert test_suite.suite_name is not None
    assert test_suite.generation_method == "rule_based"
    assert len(test_suite.generation_metadata) > 0

    print("✓ Test suite generation works")


def test_feature_task_generation():
    """Feature tasks should generate different tests than test tasks."""
    ingestor = RepositoryIngestor()
    metadata = ingestor.ingest_repository('/tmp/test_python_repo')
    candidates = ingestor.extract_candidate_tasks(metadata)

    builder = TaskSpecBuilder('/tmp/test_python_repo')
    # Use feature candidate (index 1)
    spec = builder.build_from_candidate(candidates[1], metadata)

    factory = TestFactory()
    test_suite = factory.generate_from_spec(spec, metadata)

    # Feature tasks should have regression test + feature tests
    test_types = [tc.name for tc in test_suite.test_cases]
    assert len(test_suite.test_cases) >= 2, "Feature tasks should generate multiple tests"
    print("✓ Feature task generation works")


def test_test_task_generation():
    """Test tasks should generate tests for module functions."""
    ingestor = RepositoryIngestor()
    metadata = ingestor.ingest_repository('/tmp/test_python_repo')
    candidates = ingestor.extract_candidate_tasks(metadata)

    builder = TaskSpecBuilder('/tmp/test_python_repo')
    # Test task candidate (index 0)
    spec = builder.build_from_candidate(candidates[0], metadata)

    factory = TestFactory()
    test_suite = factory.generate_from_spec(spec, metadata)

    # Test tasks should have function-specific tests
    test_names = [tc.name for tc in test_suite.test_cases]
    # Should have tests named after functions (calculate, add, etc.)
    func_test_names = [tn for tn in test_names if any(f in tn for f in ["calculate", "add", "subtract", "multiply", "divide"])]
    assert len(func_test_names) > 0, "Test tasks should have function-specific tests"
    print(f"✓ Test task generation: {len(func_test_names)} function-specific tests")


def test_test_validator():
    """Test the TestValidator."""
    spec, metadata = create_minimal_spec()

    factory = TestFactory()
    test_suite = factory.generate_from_spec(spec, metadata)

    validator = TestValidator()
    results = validator.validate(test_suite)

    assert "total_tests" in results
    assert "passed" in results
    assert "failed" in results
    assert "errors" in results
    assert "quality_issues" in results
    assert "detailed_results" in results

    print(f"✓ Test validator works: {results['total_tests']} tests, {results['passed']} passed")


def test_requirements_mapping():
    """Test that generated tests map to requirements."""
    spec, metadata = create_minimal_spec()

    factory = TestFactory(config=TestFactoryConfig(map_to_requirements=True))
    test_suite = factory.generate_from_spec(spec, metadata)

    # Check that some tests have requirements mapped
    mapped_count = sum(1 for tc in test_suite.test_cases if tc.requirements_mapped)
    assert mapped_count > 0, "Some tests should have requirements mapped"

    print(f"✓ Requirements mapping: {mapped_count}/{len(test_suite.test_cases)} tests mapped")


def test_validator_with_reference():
    """Test validator with reference code."""
    spec, metadata = create_minimal_spec()

    factory = TestFactory()
    test_suite = factory.generate_from_spec(spec, metadata)

    validator = TestValidator()
    # Provide simple reference code
    ref_code = open('/tmp/test_python_repo/calculator.py').read()
    results = validator.validate(test_suite, reference_code=ref_code)

    assert "detailed_results" in results
    assert len(results["detailed_results"]) == len(test_suite.test_cases)

    # Check that detailed results have status
    for dr in results["detailed_results"]:
        assert "status" in dr
        assert dr["status"] in ["passed", "failed", "error", "skipped"]

    print(f"✓ Validator with reference: {len(results['detailed_results'])} detailed results")


def test_config_options():
    """Test different TestFactory config options."""
    ingestor = RepositoryIngestor()
    metadata = ingestor.ingest_repository('/tmp/test_python_repo')
    candidates = ingestor.extract_candidate_tasks(metadata)

    builder = TaskSpecBuilder('/tmp/test_python_repo')
    spec = builder.build_from_candidate(candidates[0], metadata)

    # Test with require_assertions=False
    factory_no_assertions = TestFactory(config=TestFactoryConfig(require_assertions=False))
    suite_no_assertions = factory_no_assertions.generate_from_spec(spec, metadata)
    # Should still have tests
    assert len(suite_no_assertions.test_cases) > 0

    # Test with map_to_requirements=False
    factory_no_mapping = TestFactory(config=TestFactoryConfig(map_to_requirements=False))
    suite_no_mapping = factory_no_mapping.generate_from_spec(spec, metadata)
    # Check that some tests DON'T have requirements mapped
    unmapped = sum(1 for tc in suite_no_mapping.test_cases if not tc.requirements_mapped)
    assert unmapped > 0, "Some tests should be unmapped when config is set"

    print("✓ Config options work")


def test_json_export():
    """Test JSON export of test suite."""
    ingestor = RepositoryIngestor()
    metadata = ingestor.ingest_repository('/tmp/test_python_repo')
    candidates = ingestor.extract_candidate_tasks(metadata)

    builder = TaskSpecBuilder('/tmp/test_python_repo')
    spec = builder.build_from_candidate(candidates[0], metadata)

    factory = TestFactory()
    test_suite = factory.generate_from_spec(spec, metadata)

    validator = TestValidator()
    results = validator.validate(test_suite)

    # Export
    output = {
        "test_suite": {
            "task_id": test_suite.task_id,
            "suite_name": test_suite.suite_name,
            "generation_method": test_suite.generation_method.value,
            "total_tests": len(test_suite.test_cases),
            "test_cases": [
                {
                    "test_id": tc.test_id,
                    "name": tc.name,
                    "problem_description": tc.problem_description,
                    "expected_behavior": tc.expected_behavior,
                    "requirements_mapped": tc.requirements_mapped,
                    "fixtures": tc.fixtures,
                    "setup_code": tc.setup_code,
                    "test_code": tc.test_code
                }
                for tc in test_suite.test_cases
            ]
        },
        "validation": results
    }

    output_path = "/tmp/test_factory_output.json"
    with open(output_path, "w") as f:
        json.dump(output, f, indent=2)

    assert os.path.exists(output_path)

    with open(output_path) as f:
        loaded = json.load(f)

    assert "test_suite" in loaded
    assert "validation" in loaded
    assert loaded["test_suite"]["total_tests"] > 0

    print("✓ JSON export works")


def test_feature_vs_test_task():
    """Verify test factory differentiates between feature and test tasks."""
    ingestor = RepositoryIngestor()
    metadata = ingestor.ingest_repository('/tmp/test_python_repo')
    candidates = ingestor.extract_candidate_tasks(metadata)

    factory = TestFactory()

    # Test task (index 0)
    spec_test = builder.build_from_candidate if (builder := TaskSpecBuilder('/tmp/test_python_repo')) else None
    # Feature task (index 1)
    spec_feature = builder.build_from_candidate if (builder := TaskSpecBuilder('/tmp/test_python_repo')) else None

    if spec_test and spec_feature:
        suite_test = factory.generate_from_spec(spec_test, metadata)
        suite_feature = factory.generate_from_spec(spec_feature, metadata)

        test_names = [tc.name for tc in suite_test.test_cases]
        feature_names = [tc.name for tc in suite_feature.test_cases]

        # Test tasks should have function-specific names
        # Feature tasks should have regression + feature names
        regression_names = [n for n in feature_names if "regression" in n.lower()]
        assert len(regression_names) > 0, "Feature tasks should have regression tests"

        print(f"✓ Test vs feature differentiation: test={len(test_names)} tests, feature={len(feature_names)} tests")


if __name__ == "__main__":
    print("Running B-M4 tests...\n")

    tests = [
        test_valid_spec_generation,
        test_feature_task_generation,
        test_test_task_generation,
        test_test_validator,
        test_requirements_mapping,
        test_validator_with_reference,
        test_config_options,
        test_json_export,
        test_feature_vs_test_task,
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            print(f"✗ {test.__name__} FAILED: {e}")
            import traceback
            traceback.print_exc()
            failed += 1

    print(f"\n=== Results: {passed} passed, {failed} failed ===")

    if failed == 0:
        print("All B-M4 tests PASSED!")
        sys.exit(0)
    else:
        sys.exit(1)