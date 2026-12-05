"""Tests for Phases 1-4 upgrades: Pre-flight, FLAGGED, Planner, Generator cache, Security, API."""

import json
import tempfile
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from mutationgate.agent_probe import AgentProbe, AgentProbeConfig
from mutationgate.api import app
from mutationgate.generators import LLMGenerator, TemplateGenerator
from mutationgate.ingestion import RepositoryIngestor
from mutationgate.mutation import MutationConfig
from mutationgate.planner import TaskPlanner, TASK_TYPES
from mutationgate.quality_gate import QualityGate, QualityGateConfig, TriadGateDecision
from mutationgate.specification import TaskSpec
from mutationgate.test_fixtures import create_calculator_test_repo


def _spec(task_id: str = "t1", prompt: str = "Add two numbers", req: str = "Add two numbers") -> TaskSpec:
    return TaskSpec(
        task_id=task_id,
        title=task_id,
        repository_context="",
        repository_path="",
        repository_name="repo",
        problem_description=prompt,
        existing_behavior="",
        expected_behavior=req,
        requirements=[req],
        acceptance_criteria=[req],
        task_type="feature",
    )


def test_preflight_rejects_starter_passes_flaky_and_leak():
    gate = QualityGate(QualityGateConfig(min_mutation_score=0.0))

    # 1. Starter already passes -> REJECTED
    res_starter = gate.evaluate(
        _spec("pf_starter"),
        solution_code="def add(a, b):\n    return a + b\n",
        test_code="from solution import add\ndef test_a():\n    x, y = 2, 3\n    assert add(x, y) == x + y\n",
        starter_code="def add(a, b):\n    return a + b\n",
    )
    assert res_starter.decision == TriadGateDecision.REJECTED
    assert res_starter.decision_branch == "DT_PREFLIGHT_FAIL"
    assert res_starter.preflight_result is not None
    assert res_starter.preflight_result.fail_to_pass_ok is False

    # 2. Flaky test -> REJECTED (toggles pass/fail across invocations via a local counter)
    res_flaky = gate.evaluate(
        _spec("pf_flaky"),
        solution_code="def one():\n    return 1\n",
        test_code=(
            "from pathlib import Path\n"
            "from solution import one\n"
            "def test_f():\n"
            "    p = Path('flaky_count.txt')\n"
            "    n = int(p.read_text()) + 1 if p.exists() else 1\n"
            "    p.write_text(str(n))\n"
            "    assert one() == (1 if n % 2 == 1 else 2)\n"
        ),
    )
    assert res_flaky.decision == TriadGateDecision.REJECTED
    assert res_flaky.preflight_result is not None
    assert res_flaky.preflight_result.flakiness_ok is False

    # 3. Solution leaked in prompt -> REJECTED
    sol = "def clamp(x, lo, hi):\n    if x < lo:\n        return lo\n    if x > hi:\n        return hi\n    return x\n"
    res_leak = gate.evaluate(
        _spec("pf_leak", prompt=f"Implement:\n{sol}"),
        solution_code=sol,
        test_code="from solution import clamp\ndef test_c():\n    assert clamp(5, 0, 10) == 5\n",
    )
    assert res_leak.decision == TriadGateDecision.REJECTED
    assert res_leak.preflight_result is not None
    assert res_leak.preflight_result.leak_check_ok is False


def test_flagged_decision_branches():
    # 1. Oracle keyword mismatch warning when strict_oracle=False -> FLAGGED
    gate = QualityGate(QualityGateConfig(min_mutation_score=0.0, strict_oracle=False))
    res_warn = gate.evaluate(
        TaskSpec(
            task_id="flag_warn",
            title="Flag Warn",
            repository_context="",
            repository_path="",
            repository_name="repo",
            problem_description="Compute sum",
            existing_behavior="",
            expected_behavior="Compute sum",
            requirements=["Returns integer addition"],
            acceptance_criteria=["Outputs numeric total"],
            task_type="feature",
        ),
        solution_code="def add(a, b):\n    return a + b\n",
        test_code="from solution import add\ndef test_add():\n    x, y = 2, 3\n    assert add(x, y) == x + y\n",
    )
    assert res_warn.decision == TriadGateDecision.FLAGGED
    assert res_warn.decision_branch == "DT_FLAGGED_ORACLE_WARNING"

    # 2. Borderline mutation score within flag_margin -> FLAGGED
    gate_border = QualityGate(QualityGateConfig(min_mutation_score=0.45, flag_margin=0.10, mutation_config=MutationConfig(max_mutants=5, seed=42)))
    res_border = gate_border.evaluate(
        _spec("flag_border", req="Add numbers"),
        solution_code="def add(a, b):\n    return a + b\n",
        test_code="from solution import add\ndef test_add():\n    assert add(1, 2) is not None\n",
    )
    # 1 of 2 mutants killed = 0.50, which is in [0.45, 0.55) -> FLAGGED
    assert res_border.mutation_result.mutation_score == 0.5
    assert res_border.decision == TriadGateDecision.FLAGGED
    assert res_border.decision_branch == "DT_FLAGGED_BORDERLINE_MUTATION"


def test_planner_determinism_and_diversity():
    repo = create_calculator_test_repo()
    meta = RepositoryIngestor().ingest_repository(str(repo))
    p1 = TaskPlanner(seed=42).plan(meta, max_tasks=6)
    p2 = TaskPlanner(seed=42).plan(meta, max_tasks=6)
    assert [x.plan_id for x in p1] == [x.plan_id for x in p2]
    assert len({(x.file_path, x.target_symbol, x.task_type) for x in p1}) == len(p1)
    assert all(x.task_type in TASK_TYPES for x in p1)


def test_llm_generator_cache_replay_offline():
    repo = create_calculator_test_repo()
    meta = RepositoryIngestor().ingest_repository(str(repo))
    plan = TaskPlanner(seed=42).plan(meta, max_tasks=1)[0]

    with tempfile.TemporaryDirectory() as tmpdir:
        gen = LLMGenerator(cache_dir=Path(tmpdir))
        prompt = (
            f"Generate JSON with keys starter_code, reference_solution, test_code, title, requirement "
            f"for repo={meta.name} file={plan.file_path} symbol={plan.target_symbol} "
            f"task_type={plan.task_type} seed={plan.seed}."
        )
        key = gen._cache_key(prompt)
        (Path(tmpdir) / f"{key}.json").write_text(
            json.dumps({
                "title": "Cached Task",
                "requirement": "Return sum",
                "starter_code": "def f(a, b): pass\n",
                "reference_solution": "def f(a, b): return a + b\n",
                "test_code": "from solution import f\ndef test_f(): assert f(1, 2) == 3\n",
            }),
            encoding="utf-8",
        )
        bundle = gen.generate(plan, meta)
        assert bundle.cache_hit is True
        assert bundle.spec.title == "Cached Task"


def test_agent_probe_naive_vs_template_runner():
    spec = _spec("probe_cmp")
    sol = "def add(a, b):\n    return a + b\n"
    tst = "from solution import add\ndef test_add():\n    assert add(2, 3) == 5\n"

    res_tmpl = AgentProbe(AgentProbeConfig(runner_name="template-only")).run(spec, sol, tst)
    res_naive = AgentProbe(AgentProbeConfig(runner_name="naive_baseline")).run(spec, sol, tst)
    assert res_tmpl.pass_fail == "pass"
    assert res_naive.pass_fail == "fail"


def test_git_url_allowlist_rejects_non_https():
    ing = RepositoryIngestor()
    with pytest.raises(ValueError, match="https://"):
        ing.ingest_repository("file:///etc/passwd", is_remote=True)
    with pytest.raises(ValueError, match="https://"):
        ing.ingest_repository("ssh://git@github.com/user/repo.git", is_remote=True)


def test_openapi_and_new_benchmark_endpoints():
    client = TestClient(app)
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200
    assert client.get("/api/redteam/summary").status_code == 200
    assert client.get("/api/variation/summary").status_code == 200
    assert client.get("/api/repeatability/run").status_code == 200
