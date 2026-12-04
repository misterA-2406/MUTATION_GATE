"""Regression tests for MutationGate evidence-first refinements."""

import tempfile
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from mutationgate.calibration import CalibrationRunner, BenchmarkTaskItem
from mutationgate.oracleshield import OracleShield
from mutationgate.mutation import MutationRunner, MutationConfig
from mutationgate.quality_gate import QualityGate, QualityGateConfig, TriadGateDecision, QualityGateResult
from mutationgate.specification import TaskSpec
from mutationgate.ingestion import RepositoryIngestor
from mutationgate.test_fixtures import create_calculator_test_repo
from mutationgate.api import app


def test_calibration_constant_outcome_handled_honestly():
    """Constant binary outcomes must yield valid=False, None in dict, and tie-aware Spearman 0.0."""
    # Tie-aware Spearman on constant y must be 0.0 (not -0.6)
    x = [1.0, 1.0, 1.0, 0.8, 0.5]
    y_const = [1.0, 1.0, 1.0, 1.0, 1.0]
    assert CalibrationRunner._compute_spearman_rho(x, y_const) == 0.0

    runner = CalibrationRunner()
    report = runner.run_pilot()
    d = report.to_dict()

    assert report.total_tasks == 5
    if d["variation"]["y_unique_values"] < 2:
        assert d["pearson_valid"] is False
        assert d["spearman_valid"] is False
        assert d["pearson_r"] is None
        assert d["spearman_rho"] is None
        assert "proves" not in d["correlation_interpretation"].lower()
        assert any("constant" in lim.lower() for lim in d["statistical_limitations"])


def test_oracleshield_explainability_and_contradiction_distinction():
    """OracleShield must report line/AST findings and distinguish genuine contradictions from keyword mismatches."""
    shield = OracleShield()

    # Line + AST node on suspicious assert True
    res_susp = shield.check_suspicious_behavior("def test_x():\n    assert True\n")
    assert res_susp.status == "fail"
    assert len(res_susp.findings) >= 1
    f0 = res_susp.findings[0]
    assert f0["rule_id"] == OracleShield.CHECK_SUSPICIOUS_BEHAVIOR
    assert f0["line"] == 2
    assert f0["ast_node"] == "Assert"

    # Genuine contradiction vs keyword mismatch
    res_contra = shield.check_contradictions(
        test_code="def test_div():\n    assert divide(1, 0) is None\n",
        acceptance_criteria=["Must not raise errors on division"],
        requirements=["Raise ValueError on division by zero"],
    )
    assert res_contra.status == "fail"
    categories = {f["category"] for f in res_contra.findings}
    assert "genuine_contradiction" in categories
    assert any(f.get("requirement") and f.get("acceptance_criterion") for f in res_contra.findings)

    # Pure vocabulary difference without negation conflict -> keyword_mismatch only
    res_kw = shield.check_contradictions(
        test_code="def test_ok():\n    assert fn(1) == expected\n",
        acceptance_criteria=["Outputs formatted string"],
        requirements=["Returns serialized text"],
    )
    assert res_kw.status == "fail"
    categories_kw = {f["category"] for f in res_kw.findings}
    assert "keyword_mismatch" in categories_kw
    assert "genuine_contradiction" not in categories_kw


def test_mutation_records_and_evidence_inspection():
    """MutationRunner must record individual mutant outcomes including line and status."""
    runner = MutationRunner(MutationConfig(max_mutants=5, seed=42))
    solution = "def add(a, b):\n    return a + b\n"
    tests = "from solution import add\ndef test_add():\n    x = 2\n    y = 3\n    assert add(x, y) == x + y\n"
    res = runner.run_mutation(solution, tests, module_name="solution")

    assert res.mutants_executed > 0
    assert len(res.mutant_records) == res.mutants_executed
    rec = res.mutant_records[0]
    assert rec["status"] in ("killed", "survived", "timed_out", "error")
    assert isinstance(rec["line"], int) and rec["line"] >= 1
    assert "original_line" in rec and "mutated_line" in rec


def test_export_integrity_blocks_rejected_harbor_export():
    """Rejected tasks must never be exported as verified Harbor tasks."""
    spec = TaskSpec(
        task_id="reject_export_test",
        title="Broken Task",
        repository_context="",
        repository_path="",
        repository_name="repo",
        problem_description="Add two numbers",
        existing_behavior="",
        expected_behavior="",
        requirements=["Add numbers"],
        acceptance_criteria=["Add numbers"],
        task_type="feature",
    )
    gate = QualityGate(QualityGateConfig(min_mutation_score=0.0))
    res = gate.evaluate(
        spec,
        solution_code="def add(a, b): return a - b\n",
        test_code="from solution import add\ndef test_add():\n    a, b = 2, 3\n    assert add(a, b) == a + b\n",
        module_name="solution",
    )
    assert res.decision == TriadGateDecision.REJECTED

    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tf:
        out_path = tf.name
    try:
        with pytest.raises(ValueError, match="Export blocked"):
            res.export_harbor_task(out_path, task_spec=spec)
    finally:
        Path(out_path).unlink(missing_ok=True)


def test_task_repair_versioning_and_harbor_gating_api():
    """Editing and re-evaluating a task must increment versions, preserve history, and gate Harbor export."""
    client = TestClient(app)
    task_id = "repair_flow_test_001"

    # 1. Initial failing evaluation (broken test with assert True)
    r1 = client.post("/api/quality-gate/evaluate", json={
        "task_id": task_id,
        "title": "Add numbers",
        "problem_description": "Implement add(a, b)",
        "requirements": ["Return sum of a and b"],
        "acceptance_criteria": ["Return sum of a and b"],
        "solution_code": "def add(a, b):\n    return a + b\n",
        "test_code": "def test_trivial():\n    assert True\n",
        "min_mutation_score": 0.4,
    })
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["result"]["decision"] == "REJECTED"
    assert d1["harbor_export_allowed"] is False
    v1 = d1["evaluation_version"]

    # 2. Repair test_code and re-evaluate
    r2 = client.post("/api/quality-gate/evaluate", json={
        "task_id": task_id,
        "title": "Add numbers",
        "problem_description": "Implement add(a, b)",
        "requirements": ["Return sum of a and b"],
        "acceptance_criteria": ["Return sum of a and b"],
        "solution_code": "def add(a, b):\n    return a + b\n",
        "test_code": "from solution import add\ndef test_sum():\n    x, y = 4, 5\n    assert add(x, y) == x + y\n",
        "min_mutation_score": 0.4,
        "edited_fields": ["test_code"],
    })
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["evaluation_version"] == v1 + 1
    assert d2["result"]["decision"] == "ACCEPTED"
    assert d2["harbor_export_allowed"] is True
    assert d2["harbor_validation"]["valid"] is True

    # 3. Verify history preserves both versions
    hist = client.get(f"/api/quality-gate/history/{task_id}").json()
    assert hist["versions_count"] >= 2
    assert hist["versions"][-2]["decision"] == "REJECTED"
    assert hist["versions"][-1]["decision"] == "ACCEPTED"


def test_candidate_task_quality_and_traceability():
    """Candidate tasks must reference concrete symbols/files and carry lifecycle_stage='generated'."""
    repo_path = create_calculator_test_repo()
    ingestor = RepositoryIngestor()
    meta = ingestor.ingest_repository(str(repo_path), is_remote=False)
    candidates = ingestor.extract_candidate_tasks(meta)

    assert len(candidates) >= 1
    c = candidates[0]
    assert c.metadata.get("lifecycle_stage") == "generated"
    assert len(c.files_involved) >= 1
    assert any(fn in c.description for fn in c.functions_involved)


def test_workbench_ui_and_workspace_endpoints():
    """Verify redesigned workbench HTML, workspace summary, safe repo file preview, and evidence vault."""
    client = TestClient(app)

    # 1. Redesigned workbench HTML contains all 7 sections and UX primitives
    html_res = client.get("/")
    assert html_res.status_code == 200
    html = html_res.text
    for expected in (
        "Overview Command Centre",
        "Repository Intelligence",
        "Task Engineering Studio",
        "Triad Quality Gate",
        "Empirical Calibration Lab",
        "Evidence Vault",
        "Workbench Settings",
        "Ctrl+K",
        "Verification Pipeline Timeline",
    ):
        assert expected in html

    # 2. Ingest preset repo and preview its source file safely
    ing = client.post("/api/ingest", json={"repo_path": "preset_calculator", "is_remote": False})
    assert ing.status_code == 200
    repo_data = ing.json()["repository"]
    assert len(repo_data["python_files"]) >= 1
    first_file = repo_data["python_files"][0]

    file_res = client.get("/api/repo/file", params={"repo_path": repo_data["path"], "file_path": first_file})
    assert file_res.status_code == 200
    assert "def " in file_res.json()["content"]

    # Path traversal must be blocked with 403
    trav = client.get("/api/repo/file", params={"repo_path": repo_data["path"], "file_path": "../../etc/passwd"})
    assert trav.status_code == 403

    # 3. Workspace summary and evidence vault reflect genuine backend state
    summary = client.get("/api/workspace/summary").json()
    assert summary["repos_analyzed"] >= 1
    assert summary["candidates_generated"] >= 1

    vault = client.get("/api/evidence/vault").json()
    assert "items" in vault
