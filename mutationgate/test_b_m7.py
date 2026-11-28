"""Test suite for B-M7: Agent Probe Evaluation Loop."""

import sys
import pytest
from mutationgate.specification import TaskSpec
from mutationgate.agent_probe import (
    AgentModel,
    AgentProbe,
    AgentProbeConfig,
    AgentProbeResult
)


def create_sample_task_spec() -> TaskSpec:
    """Create a minimal task spec for probing."""
    return TaskSpec(
        task_id="probe_task_1",
        title="Add string formatter",
        repository_context="context",
        repository_path="",
        repository_name="test_repo",
        problem_description="Format string uppercase",
        existing_behavior="",
        expected_behavior="",
        requirements=["Return uppercase string"],
        acceptance_criteria=["Output is uppercase"],
        task_type="feature"
    )


def test_agent_probe_passing_run():
    """Verify AgentProbe executes and reports pass when solution satisfies test suite."""
    spec = create_sample_task_spec()
    solution_code = "def format_text(s: str) -> str:\n    return s.upper()\n"
    test_code = "from solution import format_text\ndef test_upper():\n    assert format_text('hello') == 'HELLO'\n"

    config = AgentProbeConfig(timeout_seconds=10)
    probe = AgentProbe(config)
    result = probe.run(spec, solution_code, test_code)

    assert result.task_id == spec.task_id
    assert result.pass_fail == "pass"
    assert result.attempts == 1
    assert result.execution_time > 0
    assert result.token_info is not None
    assert "total_estimated_tokens" in result.token_info
    assert result.reproducibility_metadata["agent_model"] == config.agent_model.value


def test_agent_probe_failing_run():
    """Verify AgentProbe reports fail when solution fails test suite assertions."""
    spec = create_sample_task_spec()
    broken_solution = "def format_text(s: str) -> str:\n    return s.lower()\n"
    test_code = "from solution import format_text\ndef test_upper():\n    assert format_text('hello') == 'HELLO'\n"

    probe = AgentProbe()
    result = probe.run(spec, broken_solution, test_code)

    assert result.pass_fail == "fail"
    assert "AssertionError" in result.test_results or "FAILED" in result.test_results


def test_agent_probe_timeout_handling():
    """Verify AgentProbe times out and captures failure when agent execution hangs."""
    spec = create_sample_task_spec()
    hanging_solution = "import time\ndef format_text(s):\n    time.sleep(5)\n    return s\n"
    test_code = "from solution import format_text\ndef test_hang():\n    assert format_text('a') == 'a'\n"

    # Set 1 second timeout
    config = AgentProbeConfig(timeout_seconds=1)
    probe = AgentProbe(config)
    result = probe.run(spec, hanging_solution, test_code)

    assert result.pass_fail == "timeout"
    assert "timed out" in result.test_results


def test_agent_probe_quota_guard():
    """Verify AgentProbe increments internal run_count on each invocation."""
    probe = AgentProbe()
    assert probe.run_count == 0

    spec = create_sample_task_spec()
    code = "def f(): return True\n"
    test = "from solution import f\ndef test_f(): assert f()\n"

    probe.run(spec, code, test)
    assert probe.run_count == 1
    probe.run(spec, code, test)
    assert probe.run_count == 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
