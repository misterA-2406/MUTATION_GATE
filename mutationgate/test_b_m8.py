"""Test suite for B-M8: Triad Quality Gate Orchestrator."""

import sys
import json
import tempfile
from pathlib import Path
import pytest

from mutationgate.specification import TaskSpec
from mutationgate.mutation import MutationConfig
from mutationgate.quality_gate import (
    TriadGateDecision,
    QualityGateConfig,
    QualityGateResult,
    QualityGate
)


def create_sample_spec() -> TaskSpec:
    """Create a sample TaskSpec for quality gate testing."""
    return TaskSpec(
        task_id="triad_task_1",
        title="Arithmetic Processor",
        repository_context="context",
        repository_path="",
        repository_name="test_repo",
        problem_description="Implement arithmetic calculator functions",
        existing_behavior="",
        expected_behavior="Return sum, product, and boundary checks",
        requirements=["Compute sum and product of numbers", "Check bounds properly"],
        acceptance_criteria=["Compute sum and product of numbers", "Check bounds properly"],
        files_likely_involved=["solution.py"],
        task_type="feature"
    )


def test_quality_gate_accepts_valid_task():
    """Verify QualityGate returns ACCEPTED when all three signals pass."""
    spec = create_sample_spec()

    # Solution with clear operations
    solution_code = """def calc_ops(a, b):
    total = a + b
    if total > 5:
        return total * 2
    return total
"""

    # Comprehensive tests with dynamic computed values (no literal assert constants)
    test_code = """from solution import calc_ops

def test_small():
    a, b = 1, 2
    expected = 3
    assert calc_ops(a, b) == a + b

def test_large():
    a, b = 4, 4
    assert calc_ops(a, b) == (a + b) * 2

def test_boundary():
    a, b = 2, 3
    assert calc_ops(a, b) == 5
"""

    config = QualityGateConfig(
        min_mutation_score=0.2,  # reachable threshold
        mutation_config=MutationConfig(max_mutants=10, seed=42)
    )
    gate = QualityGate(config)
    result = gate.evaluate(spec, solution_code, test_code, module_name="solution")

    assert result.decision == TriadGateDecision.ACCEPTED
    assert result.passed is True
    assert len(result.rejection_reasons) == 0
    assert result.evidence_package["triad_verdict"] == "ACCEPTED"
    assert result.evidence_package["criteria_evaluated"]["mutation_threshold_met"] is True
    assert result.evidence_package["criteria_evaluated"]["oracle_checks_passed"] is True
    assert result.evidence_package["criteria_evaluated"]["agent_probe_passed"] is True


def test_quality_gate_rejects_on_low_mutation_score():
    """Verify QualityGate returns REJECTED when test suite has poor fault-detection (Signal 1)."""
    spec = create_sample_spec()
    solution_code = "def calc_ops(a, b): return a + b\n"
    # Weak test that asserts something trivial or only 1 test with high threshold
    test_code = "from solution import calc_ops\ndef test_weak(): assert calc_ops(1, 2) is not None\n"

    # Require 1.0 mutation score which weak test cannot achieve
    config = QualityGateConfig(
        min_mutation_score=1.0,
        mutation_config=MutationConfig(max_mutants=5)
    )
    gate = QualityGate(config)
    result = gate.evaluate(spec, solution_code, test_code, module_name="solution")

    assert result.decision == TriadGateDecision.REJECTED
    assert result.passed is False
    assert any("Signal 1 (Mutation Diagnostics)" in r for r in result.rejection_reasons)


def test_quality_gate_rejects_on_oracle_violation():
    """Verify QualityGate returns REJECTED when anti-cheating check fails (Signal 2)."""
    spec = create_sample_spec()
    solution_code = "def calc_ops(a, b): return a + b\n"

    # Test violates OracleShield by using monkeypatching
    cheating_test = """from solution import calc_ops
from unittest.mock import patch

def test_cheating():
    with patch('solution.calc_ops', return_value=10):
        assert calc_ops(1, 2) == 10
"""
    config = QualityGateConfig(
        min_mutation_score=0.0  # pass mutation check to isolate oracle
    )
    gate = QualityGate(config)
    result = gate.evaluate(spec, solution_code, cheating_test, module_name="solution")

    assert result.decision == TriadGateDecision.REJECTED
    assert result.passed is False
    assert any("Signal 2 (OracleShield)" in r for r in result.rejection_reasons)


def test_quality_gate_rejects_on_agent_probe_failure():
    """Verify QualityGate returns REJECTED when solution fails test suite in agent sandbox (Signal 3)."""
    spec = create_sample_spec()
    # Broken solution
    broken_solution = "def calc_ops(a, b): return a - b\n"
    test_code = "from solution import calc_ops\ndef test_add(): assert calc_ops(2, 3) == 5\n"

    config = QualityGateConfig(min_mutation_score=0.0)
    gate = QualityGate(config)
    result = gate.evaluate(spec, broken_solution, test_code, module_name="solution")

    assert result.decision == TriadGateDecision.REJECTED
    assert result.passed is False
    assert any("Signal 3 (Agent Probe)" in r for r in result.rejection_reasons)


def test_evidence_package_export():
    """Verify export_evidence serializes full JSON evidence package."""
    spec = create_sample_spec()
    solution_code = "def calc_ops(a, b): return a + b\n"
    test_code = "from solution import calc_ops\ndef test_add(): assert calc_ops(2, 3) == 5\n"

    gate = QualityGate(QualityGateConfig(min_mutation_score=0.0))
    result = gate.evaluate(spec, solution_code, test_code, module_name="solution")

    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tf:
        out_path = tf.name

    try:
        exported = result.export_evidence(out_path)
        assert exported.exists()

        data = json.loads(exported.read_text(encoding="utf-8"))
        assert data["task_id"] == spec.task_id
        assert "signals" in data
        assert "mutation_diagnostics" in data["signals"]
        assert "oracleshield_checks" in data["signals"]
        assert "agent_probe" in data["signals"]
        assert "evidence_package" in data
    finally:
        Path(out_path).unlink(missing_ok=True)


def test_harbor_task_export():
    """Verify export_harbor_task generates Harbor / Terminal-Bench compatible specification."""
    spec = create_sample_spec()
    solution_code = "def calc_ops(a, b): return a + b\n"
    test_code = "from solution import calc_ops\ndef test_add(): assert calc_ops(2, 3) == 5\n"

    gate = QualityGate(QualityGateConfig(min_mutation_score=0.0))
    result = gate.evaluate(spec, solution_code, test_code, module_name="solution")

    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tf:
        out_path = tf.name

    try:
        exported = result.export_harbor_task(out_path, task_spec=spec)
        assert exported.exists()

        harbor_data = json.loads(exported.read_text(encoding="utf-8"))
        assert harbor_data["schema_version"] == "harbor-task-v1"
        assert harbor_data["id"] == spec.task_id
        assert harbor_data["name"] == spec.title
        assert "specification" in harbor_data
        assert "environment" in harbor_data
        assert "quality_gate" in harbor_data
        assert harbor_data["quality_gate"]["decision"] in ["ACCEPTED", "REJECTED"]
    finally:
        Path(out_path).unlink(missing_ok=True)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
