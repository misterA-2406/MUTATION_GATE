"""Test suite for B-M5: Mutation Diagnostics."""

import sys
import pytest
from mutationgate.mutation import (
    MutantSelector,
    MutationConfig,
    MutationResult,
    MutationRunner,
    _apply_arithmetic_mutant,
    _apply_conditional_mutant,
    _apply_return_value_mutant,
    _run_test_with_timeout
)


def test_arithmetic_mutant_application():
    """Verify arithmetic mutation flips + to -, * to /, etc."""
    code = "def calc(a, b):\n    return a + b\n"
    mutated = _apply_arithmetic_mutant(code, 1)
    assert mutated is not None
    assert "return a - b" in mutated


def test_conditional_mutant_application():
    """Verify conditional mutation alters comparison operators."""
    code = "def check(x, y):\n    if x > y:\n        return True\n    return False\n"
    mutated = _apply_conditional_mutant(code, 1)
    assert mutated is not None
    assert "if x <= y:" in mutated


def test_return_value_mutant_application():
    """Verify return value mutation alters return expressions."""
    code = "def get_flag():\n    return True\n"
    mutated = _apply_return_value_mutant(code, 1)
    assert mutated is not None
    assert "return False" in mutated


def test_run_test_with_timeout_passing_and_failing():
    """Verify test execution detects working code vs broken code."""
    good_ref = "def add(a, b): return a + b\n"
    bad_ref = "def add(a, b): return a - b\n"
    test_code = "from calculator import add\ndef test_add(): assert add(2, 3) == 5\n"

    # Good code passes test
    assert _run_test_with_timeout(test_code, good_ref, timeout=3, module_name="calculator") is True
    # Bad code fails test
    assert _run_test_with_timeout(test_code, bad_ref, timeout=3, module_name="calculator") is False


def test_mutation_runner_kills_mutants_and_computes_score():
    """Verify MutationRunner executes mutants and kills them with a strict test suite."""
    solution = """def compute(a, b):
    total = a + b
    if total > 10:
        return total * 2
    return total
"""
    # Thorough test suite that checks boundaries and operations
    test_code = """from calculator import compute
def test_small():
    assert compute(2, 3) == 5

def test_large():
    assert compute(6, 6) == 24

def test_boundary():
    assert compute(5, 5) == 10
"""
    config = MutationConfig(max_mutants=10, seed=42)
    runner = MutationRunner(config)
    result = runner.run_mutation(solution, test_code, module_name="calculator")

    assert result.mutants_generated > 0
    assert result.mutants_executed > 0
    # Strict tests should kill at least one mutant
    assert result.mutants_killed > 0
    assert 0.0 < result.mutation_score <= 1.0
    assert result.disclaimer is not None
    assert "NOT task difficulty" in result.disclaimer


def test_mutation_runner_empty_code():
    """Verify handling when no executable lines exist."""
    solution = "# Just a comment\n# Another comment\n"
    test_code = "def test_dummy(): assert True\n"

    runner = MutationRunner()
    result = runner.run_mutation(solution, test_code)

    assert result.mutants_generated == 0
    assert result.mutants_executed == 0
    assert result.mutation_score == 0.0
    assert len(result.errors) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
