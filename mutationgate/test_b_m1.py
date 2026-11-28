"""Test suite for B-M1: Repository Ingestion."""

import sys
import json
from pathlib import Path
import pytest
from mutationgate.ingestion import RepositoryIngestor, CandidateTask
from mutationgate.test_fixtures import create_calculator_test_repo, create_package_test_repo


def get_calculator_repo(calculator_repo_path=None) -> str:
    if calculator_repo_path:
        return calculator_repo_path
    return str(create_calculator_test_repo())


def get_package_repo(package_repo_path=None) -> str:
    if package_repo_path:
        return package_repo_path
    return str(create_package_test_repo())


def test_calculator_repo(calculator_repo_path=None):
    """Test ingestion of calculator test repo."""
    repo_path = get_calculator_repo(calculator_repo_path)
    ingestor = RepositoryIngestor()
    metadata = ingestor.ingest_repository(repo_path)

    # Verify metadata
    assert metadata.name == "test_python_repo"
    assert metadata.language == "python"
    assert metadata.has_tests is False
    assert "calculator.py" in metadata.python_files
    assert len(metadata.modules) == 1
    assert metadata.modules[0] == "calculator.py"
    assert len(metadata.functions) == 5  # calculate + 4 methods
    assert len(metadata.classes) == 1
    assert metadata.classes[0]["name"] == "Calculator"

    # Verify candidates
    candidates = ingestor.extract_candidate_tasks(metadata)
    assert len(candidates) >= 1

    # Check test candidate
    test_candidates = [c for c in candidates if c.task_type == "test"]
    assert len(test_candidates) == 1
    test_candidate = test_candidates[0]
    assert "calculator" in test_candidate.title.lower()
    assert test_candidate.complexity_estimate == "low"
    assert "calculator.py" in test_candidate.files_involved
    assert len(test_candidate.functions_involved) == 5
    assert len(test_candidate.acceptance_criteria) >= 3

    # Check feature candidate from README
    feature_candidates = [c for c in candidates if c.task_type == "feature"]
    assert len(feature_candidates) == 1
    feature_candidate = feature_candidates[0]
    assert "planned" in feature_candidate.title.lower() or "feature" in feature_candidate.title.lower()


def test_package_repo(package_repo_path=None):
    """Test ingestion of package test repo with existing tests."""
    repo_path = get_package_repo(package_repo_path)
    ingestor = RepositoryIngestor()
    metadata = ingestor.ingest_repository(repo_path)

    # Verify metadata
    assert metadata.name == "test_python_repo2"
    assert metadata.has_tests is True
    assert len(metadata.test_files) == 2
    assert "test_main.py" in metadata.test_files
    assert "test_utils.py" in metadata.test_files
    assert len(metadata.modules) == 3
    assert len(metadata.functions) == 8

    # Since repo has tests, should not generate test candidates for tested modules
    candidates = ingestor.extract_candidate_tasks(metadata)
    test_candidates = [c for c in candidates if c.task_type == "test"]
    assert len(test_candidates) == 0

    # Should still have feature candidate from README
    feature_candidates = [c for c in candidates if c.task_type == "feature"]
    assert len(feature_candidates) == 1


def test_candidate_structure(calculator_repo_path=None):
    """Verify CandidateTask structure is correct."""
    repo_path = get_calculator_repo(calculator_repo_path)
    ingestor = RepositoryIngestor()
    metadata = ingestor.ingest_repository(repo_path)
    candidates = ingestor.extract_candidate_tasks(metadata)

    for candidate in candidates:
        # Verify all required fields
        assert hasattr(candidate, 'id')
        assert hasattr(candidate, 'title')
        assert hasattr(candidate, 'description')
        assert hasattr(candidate, 'problem_statement')
        assert hasattr(candidate, 'expected_behavior')
        assert hasattr(candidate, 'files_involved')
        assert hasattr(candidate, 'functions_involved')
        assert hasattr(candidate, 'complexity_estimate')
        assert hasattr(candidate, 'task_type')
        assert hasattr(candidate, 'repo_context')
        assert hasattr(candidate, 'acceptance_criteria')
        assert hasattr(candidate, 'constraints')

        # Verify types
        assert isinstance(candidate.id, str)
        assert isinstance(candidate.title, str)
        assert isinstance(candidate.complexity_estimate, str)
        assert candidate.complexity_estimate in ["low", "medium", "high"]
        assert candidate.task_type in ["feature", "bugfix", "refactor", "test"]
        assert isinstance(candidate.files_involved, list)
        assert isinstance(candidate.functions_involved, list)
        assert isinstance(candidate.acceptance_criteria, list)
        assert isinstance(candidate.constraints, list)


def test_invalid_repo():
    """Test handling of invalid repository paths."""
    ingestor = RepositoryIngestor()

    with pytest.raises(ValueError, match="does not exist"):
        ingestor.ingest_repository('/nonexistent/path/that/does/not/exist')


def test_output_serialization(calculator_repo_path=None):
    """Test that output can be serialized to JSON."""
    repo_path = get_calculator_repo(calculator_repo_path)
    ingestor = RepositoryIngestor()
    metadata = ingestor.ingest_repository(repo_path)
    candidates = ingestor.extract_candidate_tasks(metadata)

    output = {
        "metadata": {
            "name": metadata.name,
            "path": metadata.path,
            "type": metadata.type.value,
            "language": metadata.language,
            "has_tests": metadata.has_tests,
            "python_files": metadata.python_files,
            "test_files": metadata.test_files,
            "modules": metadata.modules,
            "functions": metadata.functions,
            "classes": metadata.classes
        },
        "candidates": [
            {
                "id": c.id,
                "title": c.title,
                "description": c.description,
                "problem_statement": c.problem_statement,
                "expected_behavior": c.expected_behavior,
                "files_involved": c.files_involved,
                "functions_involved": c.functions_involved,
                "complexity_estimate": c.complexity_estimate,
                "task_type": c.task_type,
                "repo_context": c.repo_context,
                "acceptance_criteria": c.acceptance_criteria,
                "constraints": c.constraints
            }
            for c in candidates
        ]
    }

    # Should serialize without error
    json_str = json.dumps(output, indent=2)
    assert len(json_str) > 0

    # Verify can deserialize
    parsed = json.loads(json_str)
    assert parsed["metadata"]["name"] == "test_python_repo"
    assert len(parsed["candidates"]) == 2


if __name__ == "__main__":
    print("Running B-M1 tests...\n")

    tests = [
        test_calculator_repo,
        test_package_repo,
        test_candidate_structure,
        test_invalid_repo,
        test_output_serialization,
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
        print("All B-M1 tests PASSED!")
        sys.exit(0)
    else:
        sys.exit(1)
