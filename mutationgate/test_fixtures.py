"""Reusable cross-platform test fixtures and mock repositories for MutationGate tests."""

import tempfile
import shutil
from pathlib import Path


def create_calculator_test_repo(base_dir: str = None) -> Path:
    """Create a minimal calculator repo matching B-M1/B-M2/B-M4 expectations.

    Contains:
    - calculator.py: 1 class (Calculator) with 4 methods + 1 top-level function (calculate) = 5 functions
    - README.md: mentions planned features / TODO
    - No test files
    """
    if base_dir:
        repo_dir = Path(base_dir) / "test_python_repo"
    else:
        temp_parent = Path(tempfile.mkdtemp(prefix="mg_fixture_"))
        repo_dir = temp_parent / "test_python_repo"

    repo_dir.mkdir(parents=True, exist_ok=True)

    calculator_code = '''"""Calculator module for basic arithmetic operations."""

class Calculator:
    """Basic calculator class."""

    def add(self, a: float, b: float) -> float:
        """Add two numbers."""
        return a + b

    def subtract(self, a: float, b: float) -> float:
        """Subtract b from a."""
        return a - b

    def multiply(self, a: float, b: float) -> float:
        """Multiply two numbers."""
        return a * b

    def divide(self, a: float, b: float) -> float:
        """Divide a by b."""
        if b == 0:
            raise ValueError("Cannot divide by zero")
        return a / b


def calculate(op: str, a: float, b: float) -> float:
    """Perform a calculation based on operator."""
    calc = Calculator()
    if op == "add":
        return calc.add(a, b)
    elif op == "sub":
        return calc.subtract(a, b)
    elif op == "mul":
        return calc.multiply(a, b)
    elif op == "div":
        return calc.divide(a, b)
    raise ValueError(f"Unknown operation: {op}")
'''
    (repo_dir / "calculator.py").write_text(calculator_code, encoding="utf-8")

    readme_content = """# Calculator Repository

A simple python arithmetic library.

## Planned Features
- Implement scientific calculation features (power, square root, logarithms).
- Add support for trigonometric functions.
"""
    (repo_dir / "README.md").write_text(readme_content, encoding="utf-8")

    return repo_dir


def create_package_test_repo(base_dir: str = None) -> Path:
    """Create a package repo with existing tests matching B-M1 expectations.

    Contains:
    - main.py (2 functions)
    - subpkg/utils.py (2 functions)
    - subpkg/__init__.py (empty module)
    - test_main.py (2 test functions)
    - test_utils.py (2 test functions)
    - Total: 3 modules, 8 functions (4 app + 4 test), has_tests=True
    - README.md: mentions planned features
    """
    if base_dir:
        repo_dir = Path(base_dir) / "test_python_repo2"
    else:
        temp_parent = Path(tempfile.mkdtemp(prefix="mg_fixture_"))
        repo_dir = temp_parent / "test_python_repo2"

    repo_dir.mkdir(parents=True, exist_ok=True)
    subpkg_dir = repo_dir / "subpkg"
    subpkg_dir.mkdir(parents=True, exist_ok=True)

    main_code = '''"""Main entry point module."""

def process_data(data: list) -> list:
    """Process a list of data items."""
    return [x * 2 for x in data]

def validate_input(val: int) -> bool:
    """Validate numeric input."""
    return val > 0
'''
    (repo_dir / "main.py").write_text(main_code, encoding="utf-8")

    utils_code = '''"""Utility helper functions."""

def helper_function(name: str) -> str:
    """Format a name string."""
    return f"Hello, {name}"

def internal_helper(x: int, y: int) -> int:
    """Compute product."""
    return x * y
'''
    (subpkg_dir / "utils.py").write_text(utils_code, encoding="utf-8")
    (subpkg_dir / "__init__.py").write_text('"""Subpackage init."""\n', encoding="utf-8")

    test_main_code = '''"""Tests for main module."""
from main import process_data, validate_input

def test_process_data():
    assert process_data([1, 2]) == [2, 4]

def test_validate_input():
    assert validate_input(10) is True
'''
    (repo_dir / "test_main.py").write_text(test_main_code, encoding="utf-8")

    test_utils_code = '''"""Tests for utils module."""
from subpkg.utils import helper_function, internal_helper

def test_helper_function():
    assert helper_function("World") == "Hello, World"

def test_internal_helper():
    assert internal_helper(3, 4) == 12
'''
    (repo_dir / "test_utils.py").write_text(test_utils_code, encoding="utf-8")

    readme_code = """# Package Repo 2

A modular Python utility package.

## Planned Features
- Implement async processing queue.
"""
    (repo_dir / "README.md").write_text(readme_code, encoding="utf-8")

    return repo_dir
