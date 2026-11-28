"""Test suite for B-M2: Task Specification."""

import sys
sys.path.insert(0, '.')

import json
from mutationgate.ingestion import RepositoryIngestor
from mutationgate.specification import TaskSpec, TaskSpecValidator, TaskSpecBuilder, ValidationSeverity


def create_test_spec() -> TaskSpec:
    """Create a minimal valid TaskSpec for testing."""
    return TaskSpec(
        task_id="test_1",
        title="Test Task",
        repository_context="Test repo context",
        repository_path="/tmp/test",
        repository_name="test_repo",
        problem_description="This is a test problem description that is sufficiently long.",
        existing_behavior="Current behavior description.",
        expected_behavior="Expected behavior that is different from problem.",
        requirements=["Requirement 1", "Requirement 2"],
        acceptance_criteria=["Test passes", "Output matches expected"],
        files_likely_involved=["main.py"],
        functions_likely_involved=["process_data"],
        constraints=["Use pytest"],
        validation_requirements=["Tests pass"],
        task_type="feature",
        complexity_estimate="medium"
    )


def test_valid_spec_passes():
    """A well-formed spec should pass validation."""
    spec = create_test_spec()
    validator = TaskSpecValidator()
    result = validator.validate(spec)

    assert result.is_validated == True
    assert result.validation_passed == True
    assert len(result.get_errors()) == 0
    print("✓ Valid spec passes validation")


def test_missing_required_fields():
    """Spec with missing required fields should fail."""
    spec = TaskSpec(
        task_id="",  # Missing
        title="Test",
        repository_context="ctx",
        repository_path="/tmp",
        repository_name="test",
        problem_description="",  # Missing
        existing_behavior="current",
        expected_behavior="expected",
        requirements=[],
        acceptance_criteria=[],
        files_likely_involved=[],
    )

    validator = TaskSpecValidator()
    result = validator.validate(spec)

    assert result.is_validated == True
    assert result.validation_passed == False
    errors = result.get_errors()
    assert len(errors) >= 2  # task_id and problem_description
    error_fields = [e.field for e in errors]
    assert "task_id" in error_fields
    assert "problem_description" in error_fields
    print("✓ Missing required fields detected")


def test_ambiguous_language_warnings():
    """Ambiguous language should generate warnings."""
    spec = create_test_spec()
    spec.problem_description = "Make the code better and more efficient for users."
    spec.requirements = ["Make it faster", "Improve user experience"]
    spec.acceptance_criteria = ["Code is better", "Performance improved"]

    validator = TaskSpecValidator()
    result = validator.validate(spec)

    assert result.is_validated == True
    # Should have warnings for ambiguous language
    warnings = result.get_warnings()
    ambiguous_warnings = [w for w in warnings if w.code == "AMBIGUOUS_LANGUAGE"]
    assert len(ambiguous_warnings) > 0
    print(f"✓ Ambiguous language warnings: {len(ambiguous_warnings)}")


def test_scope_too_broad():
    """Too many files/requirements should generate warning."""
    spec = create_test_spec()
    spec.files_likely_involved = [f"file_{i}.py" for i in range(15)]
    spec.requirements = [f"Req {i}" for i in range(20)]

    validator = TaskSpecValidator()
    result = validator.validate(spec)

    warnings = result.get_warnings()
    scope_warnings = [w for w in warnings if w.code in ["SCOPE_TOO_BROAD", "TOO_MANY_REQUIREMENTS"]]
    assert len(scope_warnings) >= 1
    print(f"✓ Scope warnings: {[w.code for w in scope_warnings]}")


def test_problem_equals_expected():
    """Problem description matching expected behavior should be an error."""
    spec = create_test_spec()
    spec.expected_behavior = spec.problem_description  # Same text

    validator = TaskSpecValidator()
    result = validator.validate(spec)

    assert result.validation_passed == False
    errors = result.get_errors()
    problem_eq_errors = [e for e in errors if e.code == "PROBLEM_EQUALS_EXPECTED"]
    assert len(problem_eq_errors) == 1
    print("✓ Problem=Expected detected as error")


def test_repository_grounding():
    """Files not in repo should be errors."""
    spec = create_test_spec()
    spec.files_likely_involved = ["nonexistent.py", "also_missing.py"]

    validator = TaskSpecValidator(repo_path="/tmp/test_python_repo")  # Has calculator.py only
    result = validator.validate(spec)

    errors = result.get_errors()
    file_errors = [e for e in errors if e.code == "FILE_NOT_FOUND"]
    assert len(file_errors) == 2
    print("✓ Missing files detected as errors")


def test_complexity_mismatch():
    """Complexity estimate mismatch with scope should warn."""
    spec = create_test_spec()
    spec.complexity_estimate = "low"
    spec.files_likely_involved = [f"file_{i}.py" for i in range(5)]

    validator = TaskSpecValidator(repo_path="/tmp/test_python_repo")
    result = validator.validate(spec)

    warnings = result.get_warnings()
    complexity_warnings = [w for w in warnings if w.code == "COMPLEXITY_MISMATCH"]
    assert len(complexity_warnings) >= 1
    print("✓ Complexity mismatch warning")


def test_build_from_candidate():
    """Test TaskSpecBuilder with real candidate."""
    ingestor = RepositoryIngestor()
    metadata = ingestor.ingest_repository('/tmp/test_python_repo')
    candidates = ingestor.extract_candidate_tasks(metadata)

    builder = TaskSpecBuilder('/tmp/test_python_repo')
    spec = builder.build_from_candidate(candidates[0], metadata)

    assert spec.task_id == candidates[0].id
    assert spec.title == candidates[0].title
    assert spec.task_type == candidates[0].task_type
    assert spec.is_validated == True
    assert spec.validation_passed == True
    assert len(spec.files_likely_involved) > 0
    assert len(spec.requirements) > 0
    assert len(spec.acceptance_criteria) > 0
    print("✓ Builder creates valid spec from candidate")


def test_build_feature_candidate():
    """Test TaskSpecBuilder with feature candidate."""
    ingestor = RepositoryIngestor()
    metadata = ingestor.ingest_repository('/tmp/test_python_repo')
    candidates = ingestor.extract_candidate_tasks(metadata)

    builder = TaskSpecBuilder('/tmp/test_python_repo')
    spec = builder.build_from_candidate(candidates[1], metadata)

    assert spec.task_type == "feature"
    assert spec.is_validated == True
    assert spec.validation_passed == True
    print("✓ Feature candidate builds valid spec")


def test_export_json():
    """Test JSON export of spec."""
    ingestor = RepositoryIngestor()
    metadata = ingestor.ingest_repository('/tmp/test_python_repo')
    candidates = ingestor.extract_candidate_tasks(metadata)

    builder = TaskSpecBuilder('/tmp/test_python_repo')
    spec = builder.build_and_export(candidates[0], metadata, "/tmp/test_spec_output.json")

    # Verify file exists and is valid JSON
    import os
    assert os.path.exists("/tmp/test_spec_output.json")

    with open("/tmp/test_spec_output.json") as f:
        data = json.load(f)

    assert "task_spec" in data
    assert data["task_spec"]["task_id"] == spec.task_id
    assert data["task_spec"]["validation"]["validation_passed"] == True
    print("✓ JSON export works")


if __name__ == "__main__":
    print("Running B-M2 tests...\n")

    tests = [
        test_valid_spec_passes,
        test_missing_required_fields,
        test_ambiguous_language_warnings,
        test_scope_too_broad,
        test_problem_equals_expected,
        test_repository_grounding,
        test_complexity_mismatch,
        test_build_from_candidate,
        test_build_feature_candidate,
        test_export_json,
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
        print("All B-M2 tests PASSED!")
        sys.exit(0)
    else:
        sys.exit(1)