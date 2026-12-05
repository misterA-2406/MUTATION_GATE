"""Gate 5 tests: repo-aware mutation diagnostics, calibrated OracleShield, and AgentProbe."""

from pathlib import Path

from mutationgate.agent_probe import AgentProbe, AgentProbeConfig
from mutationgate.mutation import MutationConfig, MutationRunner
from mutationgate.oracleshield import OracleShield
from mutationgate.specification import TaskSpec


CLICK_REPO = Path("repos/click")
TASK1_DIR = Path("artifacts/generated_tasks/track1_types_new_param_type_42")


def test_oracleshield_allows_click_group_pass_helper_and_catches_empty_test():
    """Verify @click.group() pass helper is allowed while pass-only test_* is caught."""
    shield = OracleShield()
    valid_click_test = (
        "import click\n"
        "from click.testing import CliRunner\n\n"
        "def test_group_hook():\n"
        "    @click.group()\n"
        "    def cli():\n"
        "        pass\n"
        "    res = CliRunner().invoke(cli, ['--help'])\n"
        "    assert res.exit_code == 0\n"
    )
    res_valid = shield.check_suspicious_behavior(valid_click_test, module_name="click")
    assert res_valid.status == "pass", res_valid.evidence

    empty_test = (
        "import click\n"
        "def test_fake():\n"
        "    pass\n"
        "def test_other():\n"
        "    assert 1 == 1\n"
    )
    res_empty = shield.check_suspicious_behavior(empty_test, module_name="click")
    assert res_empty.status == "fail"


def test_agent_probe_honest_telemetry_and_naive_baseline():
    """Verify naive_baseline fails and live llm without API key reports unavailable honestly."""
    spec = TaskSpec(
        task_id="t_probe",
        title="ByteSize",
        repository_context="pallets/click",
        repository_path=str(CLICK_REPO),
        repository_name="click",
        problem_description="Add ByteSize",
        existing_behavior="",
        expected_behavior="",
    )
    test_code = "from solution import ByteSize\ndef test_bs():\n    assert ByteSize().convert('2KB', None, None) == 2000\n"

    naive = AgentProbe(AgentProbeConfig(runner_name="naive_baseline")).run(spec, "def x(): pass", test_code)
    assert naive.pass_fail == "fail"
    assert naive.token_info["telemetry_mode"] == "naive_baseline_stub"

    llm_probe = AgentProbe(AgentProbeConfig(runner_name="llm")).run(spec, "def x(): pass", test_code)
    # Without an API key in scrubbed test env, must not fake a pass
    if llm_probe.reproducibility_metadata.get("live_llm") is False:
        assert llm_probe.pass_fail == "error"


def test_agent_probe_llm_mode_uses_generated_code_not_reference(monkeypatch):
    """Verify runner_name='llm' with an API key executes LLM-generated code, never reference solution_code."""
    import io
    import json
    from unittest.mock import patch

    monkeypatch.setenv("MUTATIONGATE_LLM_API_KEY", "sk-test-dummy-key")
    spec = TaskSpec(
        task_id="t_llm_mock",
        title="Double",
        repository_context="test",
        repository_path="",
        repository_name="test",
        problem_description="Return 2 * x",
        existing_behavior="",
        expected_behavior="",
    )
    ref_solution = "def double(x): return x * 2\n"
    test_code = "from solution import double\ndef test_d():\n    assert double(3) == 6\n"

    # Case 1: LLM generates WRONG code -> must FAIL even though ref_solution passes!
    wrong_payload = json.dumps({
        "model": "gpt-4o-mini-test",
        "choices": [{"message": {"content": "```python\ndef double(x): return x + 1\n```"}}],
        "usage": {"prompt_tokens": 12, "completion_tokens": 8, "total_tokens": 20},
    }).encode("utf-8")

    class _FakeResp:
        def __init__(self, data: bytes):
            self._buf = io.BytesIO(data)
        def read(self):
            return self._buf.read()
        def __enter__(self):
            return self
        def __exit__(self, *args):
            pass

    with patch("urllib.request.urlopen", return_value=_FakeResp(wrong_payload)):
        res = AgentProbe(AgentProbeConfig(runner_name="llm", timeout_seconds=10)).run(spec, ref_solution, test_code)
    assert res.pass_fail == "fail"
    assert res.token_info_estimated is False
    assert res.token_info["total_tokens"] == 20
    assert res.reproducibility_metadata["live_llm"] is True
    assert res.reproducibility_metadata["model_identity"] if "model_identity" in res.reproducibility_metadata else res.reproducibility_metadata["agent_model"] == "gpt-4o-mini-test"


def test_repo_patch_mutation_runs_on_click_task():
    """Verify MutationRunner mutates patched Click files and kills mutants."""
    patch = (TASK1_DIR / "solution" / "fix.patch").read_text(encoding="utf-8")
    feat_file = next((TASK1_DIR / "tests").glob("test_feature_*.py"))
    feat_code = feat_file.read_text(encoding="utf-8")

    runner = MutationRunner(MutationConfig(max_mutants=4, timeout_per_mutant=10, seed=42))
    res = runner.run_repo_patch_mutation(
        repo_path=CLICK_REPO,
        git_patch=patch,
        feature_test_filename=feat_file.name,
        feature_test_code=feat_code,
    )
    assert res.mutants_executed > 0
    assert res.mutants_killed > 0
    assert res.mutation_score > 0.0
