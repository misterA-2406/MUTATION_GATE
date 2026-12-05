"""Phase 3-7 regression tests: security, SQLite persistence, Track 1 API orchestration, and evidence integrity."""

import json
import time
from pathlib import Path

from fastapi.testclient import TestClient

from mutationgate.api import app
from mutationgate.security import redact_secrets, validate_local_repo_path, validate_remote_git_url
from mutationgate.storage import StateStore


client = TestClient(app)


def test_remote_git_url_ssrf_and_allowlist_guards():
    """Verify non-HTTPS, credentials, loopback, and unlisted remotes are blocked."""
    for bad_url in (
        "http://github.com/pallets/click.git",
        "file:///etc/passwd",
        "https://user:pass@github.com/pallets/click.git",
        "https://localhost/pallets/click.git",
        "https://127.0.0.1/pallets/click.git",
        "https://192.168.1.10/org/repo.git",
        "https://github.com/unlisted-org/unlisted-repo.git",
    ):
        try:
            validate_remote_git_url(bad_url, enforce_allowlist=True)
            raise AssertionError(f"Expected ValueError for {bad_url}")
        except ValueError:
            pass


def test_local_repo_path_and_secret_redaction(tmp_path, monkeypatch):
    """Verify public-mode path restrictions and secret redaction."""
    monkeypatch.setenv("MUTATIONGATE_PUBLIC_MODE", "1")
    try:
        validate_local_repo_path(str(tmp_path))
        raise AssertionError("Expected ValueError in public mode for path outside repos/")
    except ValueError:
        pass
    monkeypatch.delenv("MUTATIONGATE_PUBLIC_MODE", raising=False)

    redacted = redact_secrets("Error calling API with sk-abc1234567890xyz and Bearer tok_1234567890abcd")
    assert "sk-abc1234567890xyz" not in redacted
    assert "tok_1234567890abcd" not in redacted


def test_sqlite_state_store_persistence(tmp_path):
    """Verify repos, evaluations, jobs, and track1 tasks survive StateStore reload."""
    db_path = tmp_path / "test_state.db"
    s1 = StateStore(db_path=db_path)
    s1.save_repo("/tmp/r1", {"name": "r1", "commit_sha": "a" * 40}, [{"id": "c1"}])
    s1.save_evaluation("t1", 1, "ACCEPTED", {"task_id": "t1", "decision": "ACCEPTED"})
    s1.create_job("job_1", "track1_pipeline", progress="queued")
    s1.update_job("job_1", status="completed", progress="done", result={"ok": True})
    s1.save_track1_task("t1", "a" * 40, "b" * 64, "ACCEPTED", True, {"task_id": "t1"})

    s2 = StateStore(db_path=db_path)
    assert "/tmp/r1" in s2.list_repos()
    assert len(s2.get_evaluations("t1")) == 1
    job = s2.get_job("job_1")
    assert job is not None and job["status"] == "completed" and job["result"] == {"ok": True}


def test_api_token_enforcement_and_track1_plan(monkeypatch):
    """Verify optional MUTATIONGATE_API_TOKEN guard and /api/track1/plan endpoint."""
    monkeypatch.setenv("MUTATIONGATE_API_TOKEN", "secret-demo-token")
    r_unauth = client.post("/api/track1/plan", json={"repo_path": "preset_click"})
    assert r_unauth.status_code == 401

    r_auth = client.post(
        "/api/track1/plan",
        json={"repo_path": "preset_click", "seed": 42, "max_tasks": 5},
        headers={"X-MutationGate-Token": "secret-demo-token"},
    )
    assert r_auth.status_code == 200
    data = r_auth.json()
    assert data["repository"] == "pallets/click"
    assert data["plans_count"] == 5
    monkeypatch.delenv("MUTATIONGATE_API_TOKEN", raising=False)


def test_api_track1_run_job_single_task(tmp_path):
    """Verify /api/track1/run executes real Track 1 pipeline and /api/jobs/{job_id} tracks completion."""
    out_dir = Path("artifacts/test_api_run_tmp")
    resp = client.post(
        "/api/track1/run",
        json={
            "repo_path": "preset_click",
            "seed": 42,
            "task_ids": ["track1_core_cli_option_rule_143"],
            "agent_mode": "naive_baseline",
            "export_harbor": True,
            "output_dir": str(out_dir),
        },
    )
    assert resp.status_code == 200
    job_id = resp.json()["job_id"]

    deadline = time.time() + 120
    job = None
    while time.time() < deadline:
        jr = client.get(f"/api/jobs/{job_id}")
        assert jr.status_code == 200
        job = jr.json()
        if job["status"] in ("completed", "failed"):
            break
        time.sleep(0.5)

    assert job is not None and job["status"] == "completed", job
    assert job["result"]["tasks_processed"] == 1
    task_row = job["result"]["tasks"][0]
    assert task_row["verdict"] == "ACCEPTED"
    assert task_row["agent_pass_fail"] == "fail"
    assert (out_dir / "track1_core_cli_option_rule_143" / "task.toml").exists()

    import shutil
    shutil.rmtree(out_dir, ignore_errors=True)


def test_evidence_portability_and_consistency():
    """Verify canonical Harbor summary uses POSIX paths and variation report is reconciled."""
    hsum = json.loads(Path("artifacts/harbor_validation/summary.json").read_text(encoding="utf-8"))
    assert hsum["all_passed"] is True
    for t in hsum["tasks"]:
        assert "\\" not in t["task_dir"]
        assert "\\" not in t["nop"]["result_json"]
        assert "\\" not in t["oracle"]["result_json"]

    vrep = json.loads(Path("artifacts/task_variation_report.json").read_text(encoding="utf-8"))
    for t in vrep["tasks"]:
        assert not any("pending" in lim.lower() for lim in t.get("remaining_limitations", []))
