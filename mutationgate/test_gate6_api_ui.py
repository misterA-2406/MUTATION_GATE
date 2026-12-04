"""Gate 6 tests: real Track 1 API endpoints, environment health checks, and Workbench UI."""

from fastapi.testclient import TestClient

from mutationgate.api import app


client = TestClient(app)


def test_health_includes_real_environment_checks():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert "environment_checks" in data
    env = data["environment_checks"]
    assert "docker_daemon_running" in env
    assert "harbor_cli_available" in env
    assert "approved_click_repo_present" in env


def test_track1_overview_and_task_inspector():
    ov = client.get("/api/track1/overview")
    assert ov.status_code == 200
    data = ov.json()
    assert data["repository"] == "pallets/click"
    assert data["total_tasks"] == 5
    assert data["harbor_all_passed"] is True
    assert data["triad_accepted_count"] == 5

    first_id = data["tasks"][0]["task_id"]
    detail = client.get(f"/api/track1/tasks/{first_id}")
    assert detail.status_code == 200
    d = detail.json()
    assert d["task_id"] == first_id
    assert "instruction_md" in d["package_files"]
    assert "fix_patch" in d["package_files"]
    assert "task_toml" in d["package_files"]
    assert d["harbor_logs"]["nop_cli_log"] is not None
    assert d["harbor_logs"]["oracle_cli_log"] is not None
    assert d["triad_evidence"]["verdict"] == "ACCEPTED"

    bad = client.get("/api/track1/tasks/..evil")
    assert bad.status_code == 400


def test_workbench_ui_includes_track1_harbor_panel():
    resp = client.get("/")
    assert resp.status_code == 200
    html = resp.text
    assert "Track 1 Harbor 0.25.0 Task Factory" in html
    assert "/api/track1/overview" in html
    assert "preset_click" in html
