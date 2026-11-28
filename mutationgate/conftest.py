"""Pytest fixtures for MutationGate."""

import pytest
import shutil
from pathlib import Path
from mutationgate.test_fixtures import create_calculator_test_repo, create_package_test_repo


@pytest.fixture(scope="session")
def calculator_repo_path(tmp_path_factory) -> str:
    """Fixture providing a temporary calculator repository path."""
    temp_dir = tmp_path_factory.mktemp("repos")
    repo = create_calculator_test_repo(str(temp_dir))
    return str(repo)


@pytest.fixture(scope="session")
def package_repo_path(tmp_path_factory) -> str:
    """Fixture providing a temporary package repository path with existing tests."""
    temp_dir = tmp_path_factory.mktemp("repos2")
    repo = create_package_test_repo(str(temp_dir))
    return str(repo)
