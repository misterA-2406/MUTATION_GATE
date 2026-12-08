"""Phase 2.1 automated verification tests: Harbor resolver, graph/live separation, auth, and UI safety."""

import json
from pathlib import Path

from fastapi.testclient import TestClient

from mutationgate.api import STATE_STORE, app
from mutationgate.harbor_artifacts import resolve_harbor_mode, resolve_harbor_validation


client = TestClient(app)


def test_harbor_artifact_resolver_on_real_archived_tasks():
    """Verify Harbor artifact resolver discovers timestamped runs, result.json, rewards, and verifier logs."""
    task_id = "track1_core_cli_option_rule_143"
    res = resolve_harbor_validation(task_id)
    assert res["passed"] is True, res["failures"]
    assert res["nop"]["status"] == "valid"
    assert res["nop"]["reward"] == 0.0
    assert res["nop"]["result_json_path"] is not None
    assert res["nop"]["finished_at"] is not None
    assert len(res["nop"]["verifier_files"]) >= 4

    assert res["oracle"]["status"] == "valid"
    assert res["oracle"]["reward"] == 1.0
    assert res["oracle"]["result_json_path"] is not None
    assert "test-stdout.txt" in res["oracle"]["verifier_outputs"]


def test_harbor_artifact_resolver_missing_and_malformed(tmp_path):
    """Verify missing directories, malformed result.json, bad reward.txt, and wrong rewards fail explicitly."""
    # 1. Missing task
    missing = resolve_harbor_validation("nonexistent_task", validation_root=tmp_path)
    assert missing["passed"] is False
    assert missing["nop"]["status"] == "missing"
    assert missing["oracle"]["status"] == "missing"

    # 2. Malformed result.json
    tid = "bad_task"
    run_nop = tmp_path / tid / "nop" / "2026-12-05__10-00-00"
    run_nop.mkdir(parents=True)
    (run_nop / "result.json").write_text("{not-valid-json", encoding="utf-8")
    mal = resolve_harbor_mode(tid, "nop", validation_root=tmp_path)
    assert mal["status"] == "malformed"
    assert "Malformed result.json" in (mal["error"] or "")

    # 3. Wrong reward values (nop=1.0, oracle=0.0)
    run_nop2 = tmp_path / "wrong_rw" / "nop" / "2026-12-05__10-00-00"
    (run_nop2 / "t__1" / "verifier").mkdir(parents=True)
    (run_nop2 / "result.json").write_text(json.dumps({"stats": {"n_errored_trials": 0}}), encoding="utf-8")
    (run_nop2 / "t__1" / "verifier" / "reward.txt").write_text("1.0\n", encoding="utf-8")

    run_ora2 = tmp_path / "wrong_rw" / "oracle" / "2026-12-05__10-01-00"
    (run_ora2 / "t__2" / "verifier").mkdir(parents=True)
    (run_ora2 / "result.json").write_text(json.dumps({"stats": {"n_errored_trials": 0}}), encoding="utf-8")
    (run_ora2 / "t__2" / "verifier" / "reward.txt").write_text("0.0\n", encoding="utf-8")

    wrong = resolve_harbor_validation("wrong_rw", validation_root=tmp_path)
    assert wrong["passed"] is False
    assert any("expected reward 0.0" in f for f in wrong["failures"])
    assert any("expected reward 1.0" in f for f in wrong["failures"])


def test_task_detail_exposes_real_harbor_artifacts_and_files():
    """Verify /api/track1/tasks/{task_id} returns real resolved Harbor artifacts and existing_files."""
    r = client.get("/api/track1/tasks/track1_core_cli_option_rule_143")
    assert r.status_code == 200
    d = r.json()
    assert "harbor_artifacts" in d
    assert d["harbor_artifacts"]["passed"] is True
    assert d["harbor_artifacts"]["nop"]["reward"] == 0.0
    assert d["harbor_artifacts"]["oracle"]["reward"] == 1.0
    assert "instruction.md" in d["existing_files"]
    assert "solution/solve.sh" in d["existing_files"]
    assert "tests/run_eval.py" in d["existing_files"]


def test_live_track1_endpoint_and_sqlite_visibility():
    """Verify /api/track1/live separates persisted live SQLite records from static archived overview."""
    STATE_STORE.save_track1_task(
        task_id="live_test_task_999",
        base_commit="c" * 40,
        patch_sha256="d" * 64,
        triad_verdict="ACCEPTED",
        harbor_passed=None,
        payload={
            "task_id": "live_test_task_999",
            "agent_mode": "naive_baseline",
            "mutation_score": 0.75,
            "mutants_killed": 3,
            "mutants_executed": 4,
            "verdict": "ACCEPTED",
        },
    )
    r = client.get("/api/track1/live")
    assert r.status_code == 200
    data = r.json()
    assert data["source"] == "sqlite_live"
    found = next((t for t in data["tasks"] if t["task_id"] == "live_test_task_999"), None)
    assert found is not None
    assert found["harbor_passed"] is None  # Must NOT be falsely marked passed before Harbor validation


def test_api_authentication_consistency(monkeypatch):
    """Verify all sensitive read and write endpoints enforce MUTATIONGATE_API_TOKEN when configured."""
    monkeypatch.setenv("MUTATIONGATE_API_TOKEN", "phase21-secret-tok")
    protected_gets = [
        "/api/workspace/summary",
        "/api/evidence/vault",
        "/api/track1/overview",
        "/api/track1/live",
        "/api/manifest",
        "/api/track1/tasks/track1_core_cli_option_rule_143",
        "/api/jobs",
    ]
    for path in protected_gets:
        assert client.get(path).status_code == 401, f"Expected 401 without token on {path}"
        assert (
            client.get(path, headers={"X-MutationGate-Token": "phase21-secret-tok"}).status_code == 200
        ), f"Expected 200 with token on {path}"
        assert (
            client.get(path, headers={"Authorization": "Bearer phase21-secret-tok"}).status_code == 200
        ), f"Expected 200 with Bearer token on {path}"

    # Public health & calibration remain reachable
    assert client.get("/api/health").status_code == 200
    assert client.get("/").status_code == 200
    monkeypatch.delenv("MUTATIONGATE_API_TOKEN", raising=False)


def test_workbench_ui_security_a11y_polling_and_graph_guards():
    """Verify UI avoids inline JSON onclick, supports SVG keyboard a11y, polling timeouts, and token headers."""
    html = client.get("/").text
    # Priority 5: no inline JSON.stringify inside onclick for candidates
    assert "selectCandidate(${JSON.stringify" not in html
    assert "selectCandidateByIndex" in html
    assert "dataset.candidateIndex" in html

    # Priority 2: Live Mode must not mark Harbor Run (idx 7) completed just because Track 1 job completed
    assert "harborLivePassed" in html
    assert "Harbor validation remains pending until run" in html

    # Priority 5: SVG keyboard accessibility & focus styles
    assert "e.key === 'Enter' || e.key === ' '" in html
    assert ".vg-node:focus-visible" in html

    # Priority 5: Polling timeout & error handling
    assert "maxAttempts" in html
    assert "Polling error:" in html

    # Priority 6: API token header forwarding
    assert "X-MutationGate-Token" in html
    assert "settingApiToken" in html


def test_public_mode_exposes_readonly_evidence_but_protects_execution(monkeypatch):
    """Under MUTATIONGATE_PUBLIC_MODE=1 with MUTATIONGATE_API_TOKEN set, Evidence GETs work without a token while POST/job routes return 401."""
    monkeypatch.setenv("MUTATIONGATE_PUBLIC_MODE", "1")
    monkeypatch.setenv("MUTATIONGATE_API_TOKEN", "render-public-secret")

    readonly_evidence_gets = [
        "/api/health",
        "/",
        "/api/profiles",
        "/api/calibration/summary",
        "/api/workspace/summary",
        "/api/evidence/vault",
        "/api/track1/overview",
        "/api/track1/live",
        "/api/manifest",
        "/api/track1/tasks/track1_core_cli_option_rule_143",
    ]
    for path in readonly_evidence_gets:
        assert client.get(path).status_code == 200, f"Expected public 200 without token on {path}"

    protected_routes = [
        ("GET", "/api/jobs", None),
        ("POST", "/api/ingest", {"repo_path": "preset_click"}),
        ("POST", "/api/track1/plan", {"repo_path": "preset_click"}),
        ("POST", "/api/track1/run", {"repo_path": "preset_click"}),
        ("POST", "/api/track1/tasks/track1_core_cli_option_rule_143/validate-harbor", None),
        (
            "POST",
            "/api/quality-gate/evaluate",
            {
                "task_id": "auth_check",
                "title": "auth check",
                "problem_description": "auth check",
                "requirements": ["r1"],
                "acceptance_criteria": ["a1"],
                "solution_code": "def f(): return 1",
                "test_code": "def test_f(): assert True",
            },
        ),
    ]
    for method, path, payload in protected_routes:
        resp = client.request(method, path, json=payload) if payload is not None else client.request(method, path)
        assert resp.status_code == 401, f"Expected 401 without token on {method} {path}, got {resp.status_code}"
