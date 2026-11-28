"""Test suite for B-M3: Reference Solution Generation and Sandboxed Execution."""

import sys
import tempfile
from pathlib import Path
import pytest

from mutationgate.ingestion import RepositoryIngestor
from mutationgate.specification import TaskSpec, TaskSpecBuilder
from mutationgate.reference_solution import (
    GenerationMethod,
    ValidationStatus,
    ValidationResult,
    ReferenceSolution,
    SandboxExecutor,
    TemplateSolutionGenerator,
    ReferenceSolutionGenerator
)
from mutationgate.test_fixtures import create_calculator_test_repo, create_package_test_repo


def get_calculator_repo(calculator_repo_path=None) -> str:
    if calculator_repo_path:
        return calculator_repo_path
    return str(create_calculator_test_repo())


def get_package_repo(package_repo_path=None) -> str:
    if package_repo_path:
        return package_repo_path
    return str(create_package_test_repo())


def test_reference_solution_dataclass_and_serialization():
    """Verify ReferenceSolution data model and to_dict serialization."""
    val_res = ValidationResult(
        status=ValidationStatus.PASSED,
        passed=True,
        test_output="1 passed in 0.01s",
        error_output="",
        return_code=0,
        execution_time=0.015,
        tests_run=1,
        tests_passed=1,
        tests_failed=0
    )
    solution = ReferenceSolution(
        task_id="task_calc_1",
        solution_code={"calculator.py": "def add(a, b): return a + b\n"},
        generation_method=GenerationMethod.TEMPLATE,
        validation_result=val_res,
        generation_metadata={"source": "test"},
        attempts=1,
        generation_time=0.05
    )

    data = solution.to_dict()
    assert data["task_id"] == "task_calc_1"
    assert data["generation_method"] == "template"
    assert data["validation_result"]["status"] == "passed"
    assert data["validation_result"]["passed"] is True
    assert data["validation_result"]["tests_passed"] == 1
    assert data["attempts"] == 1
    assert "calculator.py" in data["solution_code"]


def test_template_generator_for_test_task(calculator_repo_path=None):
    """Verify template generator copies existing repo code for test tasks."""
    repo_path = Path(get_calculator_repo(calculator_repo_path))
    ingestor = RepositoryIngestor()
    metadata = ingestor.ingest_repository(str(repo_path))
    candidates = ingestor.extract_candidate_tasks(metadata)

    builder = TaskSpecBuilder(str(repo_path))
    spec = builder.build_from_candidate(candidates[0], metadata)

    generator = TemplateSolutionGenerator()
    solution = generator.generate_for_test_task(spec, metadata, repo_path)

    assert solution.task_id == spec.task_id
    assert solution.generation_method == GenerationMethod.TEMPLATE
    assert "calculator.py" in solution.solution_code
    assert "class Calculator:" in solution.solution_code["calculator.py"]
    assert solution.generation_metadata["source"] == "existing_repo_code"


def test_template_generator_minimal_implementation():
    """Verify minimal stub generator for feature tasks produces NotImplementedError."""
    spec = TaskSpec(
        task_id="feature_task_1",
        title="Add scientific math",
        repository_context="",
        repository_path="",
        repository_name="test_repo",
        problem_description="Missing power func",
        existing_behavior="",
        expected_behavior="",
        files_likely_involved=["math_utils.py"],
        functions_likely_involved=["power", "sqrt"],
        classes_likely_involved=["ScientificMath"],
        task_type="feature"
    )

    generator = TemplateSolutionGenerator()
    solution = generator.generate_minimal_implementation(spec, None)

    assert "math_utils.py" in solution.solution_code
    code = solution.solution_code["math_utils.py"]
    assert "def power(*args, **kwargs):" in code
    assert "raise NotImplementedError('power not implemented')" in code
    assert "class ScientificMath:" in code


def test_sandbox_executor_passing_run(package_repo_path=None):
    """Verify SandboxExecutor executes tests and parses output in an isolated directory."""
    repo_path = Path(get_package_repo(package_repo_path))
    executor = SandboxExecutor(timeout=30)

    # Run tests on existing package repo
    res = executor.run_in_sandbox(
        repo_path=repo_path,
        solution_files={},
        test_command=["python", "-m", "pytest", "-v"]
    )

    assert res.status == ValidationStatus.PASSED
    assert res.passed is True
    assert res.return_code == 0
    assert res.tests_passed >= 2


def test_sandbox_executor_failing_run(package_repo_path=None):
    """Verify SandboxExecutor handles and flags failing tests when solution breaks code."""
    repo_path = Path(get_package_repo(package_repo_path))
    executor = SandboxExecutor(timeout=30)

    # Injected solution that breaks test_validate_input
    broken_solution = {
        "main.py": "def process_data(data): return data\ndef validate_input(val): return False\n"
    }

    res = executor.run_in_sandbox(
        repo_path=repo_path,
        solution_files=broken_solution,
        test_command=["python", "-m", "pytest", "-v"]
    )

    assert res.status == ValidationStatus.FAILED
    assert res.passed is False
    assert res.return_code != 0
    assert res.tests_failed >= 1


def test_sandbox_executor_timeout_handling(package_repo_path=None):
    """Verify SandboxExecutor cleanly handles timeouts without hanging."""
    repo_path = Path(get_package_repo(package_repo_path))
    executor = SandboxExecutor(timeout=1)

    # Run a command that takes longer than 1 second
    res = executor.run_in_sandbox(
        repo_path=repo_path,
        solution_files={},
        test_command=["python", "-c", "import time; time.sleep(3)"]
    )

    assert res.status == ValidationStatus.TIMEOUT
    assert res.passed is False
    assert "timed out" in res.error_output


def test_sandbox_executor_output_parsing():
    """Verify pytest and unittest output parsing logic."""
    executor = SandboxExecutor()

    # Pytest output
    pytest_out = "=== 5 passed, 2 failed in 0.23s ==="
    total, passed, failed = executor._parse_test_output(pytest_out, "pytest")
    assert passed == 5
    assert failed == 2
    assert total == 7

    # Unittest output
    unittest_ok = "Ran 4 tests in 0.05s\n\nOK"
    total_u, passed_u, failed_u = executor._parse_test_output(unittest_ok, "unittest")
    assert total_u == 4
    assert passed_u == 4
    assert failed_u == 0


def test_reference_solution_generator_flow(calculator_repo_path=None):
    """Verify full ReferenceSolutionGenerator coordination flow."""
    repo_path = get_calculator_repo(calculator_repo_path)
    ingestor = RepositoryIngestor()
    metadata = ingestor.ingest_repository(repo_path)
    candidates = ingestor.extract_candidate_tasks(metadata)

    builder = TaskSpecBuilder(repo_path)
    spec = builder.build_from_candidate(candidates[0], metadata)

    gen = ReferenceSolutionGenerator(repo_path)
    # Validate solution for calculator test task with python compilation check
    sol = gen.generate_and_validate(
        spec,
        metadata,
        test_command=["python", "-c", "import calculator; calc = calculator.Calculator(); assert calc.add(1, 2) == 3"]
    )

    assert sol.task_id == spec.task_id
    assert sol.validation_result is not None
    assert sol.validation_result.passed is True
    assert sol.validation_result.status == ValidationStatus.PASSED


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
