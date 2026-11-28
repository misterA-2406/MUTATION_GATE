"""Test suite for B-M4: Test Factory."""

import sys
import json
import os
import tempfile
from pathlib import Path
from typing import Tuple, Any
import pytest

from mutationgate.ingestion import RepositoryIngestor
from mutationgate.specification import TaskSpec, TaskSpecBuilder
from mutationgate.test_factory import TestFactory, TestCase, TestSuite, TestFactoryConfig, TestValidator
from mutationgate.test_fixtures import create_calculator_test_repo


def get_calculator_repo(calculator_repo_path=None) -> str:
    if calculator_repo_path:
        return calculator_repo_path
    return str(create_calculator_test_repo())


def create_minimal_spec(calculator_repo_path=None) -> Tuple[TaskSpec, Any]:
    """Create a minimal valid TaskSpec for testing."""
    repo_path = get_calculator_repo(calculator_repo_path)
    ingestor = RepositoryIngestor()
    metadata = ingestor.ingest_repository(repo_path)
    candidates = ingestor.extract_candidate_tasks(metadata)

    builder = TaskSpecBuilder(repo_path)
    spec = builder.build_from_candidate(candidates[0], metadata)
    return spec, metadata


def test_valid_spec_generation(calculator_repo_path=None):
    """A well-formed spec should generate a test suite."""
    spec, metadata = create_minimal_spec(calculator_repo_path)

    factory = TestFactory()
    test_suite = factory.generate_from_spec(spec, metadata)

    assert len(test_suite.test_cases) > 0, "Should generate at least one test case"
    assert test_suite.task_id == spec.task_id
    assert test_suite.suite_name is not None
    assert test_suite.generation_method.value == "rule_based"
    assert len(test_suite.generation_metadata) > 0


def test_feature_task_generation(calculator_repo_path=None):
    """Feature tasks should generate different tests than test tasks."""
    repo_path = get_calculator_repo(calculator_repo_path)
    ingestor = RepositoryIngestor()
    metadata = ingestor.ingest_repository(repo_path)
    candidates = ingestor.extract_candidate_tasks(metadata)

    builder = TaskSpecBuilder(repo_path)
    # Use feature candidate (index 1)
    spec = builder.build_from_candidate(candidates[1], metadata)

    factory = TestFactory()
    test_suite = factory.generate_from_spec(spec, metadata)

    # Feature tasks should have regression test + feature tests
    assert len(test_suite.test_cases) >= 2, "Feature tasks should generate multiple tests"


def test_test_task_generation(calculator_repo_path=None):
    """Test tasks should generate tests for module functions."""
    repo_path = get_calculator_repo(calculator_repo_path)
    ingestor = RepositoryIngestor()
    metadata = ingestor.ingest_repository(repo_path)
    candidates = ingestor.extract_candidate_tasks(metadata)

    builder = TaskSpecBuilder(repo_path)
    # Test task candidate (index 0)
    spec = builder.build_from_candidate(candidates[0], metadata)

    factory = TestFactory()
    test_suite = factory.generate_from_spec(spec, metadata)

    # Test tasks should have function-specific tests
    test_names = [tc.name for tc in test_suite.test_cases]
    # Should have tests named after functions (calculate, add, etc.)
    func_test_names = [tn for tn in test_names if any(f in tn for f in ["calculate", "add", "subtract", "multiply", "divide"])]
    assert len(func_test_names) > 0, "Test tasks should have function-specific tests"


def test_test_validator(calculator_repo_path=None):
    """Test the TestValidator."""
    spec, metadata = create_minimal_spec(calculator_repo_path)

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


def test_requirements_mapping(calculator_repo_path=None):
    """Test that generated tests map to requirements."""
    spec, metadata = create_minimal_spec(calculator_repo_path)

    factory = TestFactory(config=TestFactoryConfig(map_to_requirements=True))
    test_suite = factory.generate_from_spec(spec, metadata)

    # Check that some tests have requirements mapped
    mapped_count = sum(1 for tc in test_suite.test_cases if tc.requirements_mapped)
    assert mapped_count > 0, "Some tests should have requirements mapped"


def test_validator_with_reference(calculator_repo_path=None):
    """Test validator with reference code."""
    repo_path = get_calculator_repo(calculator_repo_path)
    spec, metadata = create_minimal_spec(repo_path)

    factory = TestFactory()
    test_suite = factory.generate_from_spec(spec, metadata)

    validator = TestValidator()
    ref_code = (Path(repo_path) / "calculator.py").read_text(encoding="utf-8")
    results = validator.validate(test_suite, reference_code=ref_code)

    assert "detailed_results" in results
    assert len(results["detailed_results"]) == len(test_suite.test_cases)

    # Check that detailed results have status
    for dr in results["detailed_results"]:
        assert "status" in dr
        assert dr["status"] in ["passed", "failed", "error", "skipped"]


def test_config_options(calculator_repo_path=None):
    """Test different TestFactory config options."""
    repo_path = get_calculator_repo(calculator_repo_path)
    ingestor = RepositoryIngestor()
    metadata = ingestor.ingest_repository(repo_path)
    candidates = ingestor.extract_candidate_tasks(metadata)

    builder = TaskSpecBuilder(repo_path)
    spec = builder.build_from_candidate(candidates[0], metadata)

    # Test with require_assertions=False
    factory_no_assertions = TestFactory(config=TestFactoryConfig(require_assertions=False))
    suite_no_assertions = factory_no_assertions.generate_from_spec(spec, metadata)
    assert len(suite_no_assertions.test_cases) > 0

    # Test with map_to_requirements=False
    factory_no_mapping = TestFactory(config=TestFactoryConfig(map_to_requirements=False))
    suite_no_mapping = factory_no_mapping.generate_from_spec(spec, metadata)
    unmapped = sum(1 for tc in suite_no_mapping.test_cases if not tc.requirements_mapped)
    assert unmapped > 0, "Some tests should be unmapped when config is set"


def test_json_export(calculator_repo_path=None):
    """Test JSON export of test suite."""
    repo_path = get_calculator_repo(calculator_repo_path)
    ingestor = RepositoryIngestor()
    metadata = ingestor.ingest_repository(repo_path)
    candidates = ingestor.extract_candidate_tasks(metadata)

    builder = TaskSpecBuilder(repo_path)
    spec = builder.build_from_candidate(candidates[0], metadata)

    factory = TestFactory()
    test_suite = factory.generate_from_spec(spec, metadata)

    validator = TestValidator()
    results = validator.validate(test_suite)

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

    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tf:
        output_path = tf.name

    try:
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(output, f, indent=2)

        assert os.path.exists(output_path)

        with open(output_path, encoding="utf-8") as f:
            loaded = json.load(f)

        assert "test_suite" in loaded
        assert "validation" in loaded
        assert loaded["test_suite"]["total_tests"] > 0
    finally:
        Path(output_path).unlink(missing_ok=True)


def test_feature_vs_test_task(calculator_repo_path=None):
    """Verify test factory differentiates between feature and test tasks."""
    repo_path = get_calculator_repo(calculator_repo_path)
    ingestor = RepositoryIngestor()
    metadata = ingestor.ingest_repository(repo_path)
    candidates = ingestor.extract_candidate_tasks(metadata)

    factory = TestFactory()
    builder = TaskSpecBuilder(repo_path)

    # Test task (index 0)
    spec_test = builder.build_from_candidate(candidates[0], metadata)
    # Feature task (index 1)
    spec_feature = builder.build_from_candidate(candidates[1], metadata)

    suite_test = factory.generate_from_spec(spec_test, metadata)
    suite_feature = factory.generate_from_spec(spec_feature, metadata)

    test_names = [tc.name for tc in suite_test.test_cases]
    feature_names = [tc.name for tc in suite_feature.test_cases]

    regression_names = [n for n in feature_names if "regression" in n.lower()]
    assert len(regression_names) > 0, "Feature tasks should have regression tests"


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
            print(f"✓ {test.__name__} passed")
        except Exception as e:
            print(f"✗ {test.__name__} FAILED: {e}")
            failed += 1

    print(f"\n=== Results: {passed} passed, {failed} failed ===")
    if failed == 0:
        print("All B-M4 tests PASSED!")
        sys.exit(0)
    else:
        sys.exit(1)
