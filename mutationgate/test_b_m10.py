"""Tests for B-M10: FastAPI Backend and Web Dashboard Endpoints.

Validates:
- GET /api/health (service health and milestone verification)
- POST /api/ingest (repo parsing and candidate extraction with preset aliases)
- POST /api/ingest invalid inputs (returns HTTP 400 error)
- POST /api/quality-gate/evaluate (triad quality gate evaluation and Harbor task export)
- GET /api/calibration/summary (pilot stats, correlation metrics, task records)
- GET /api/calibration/chart (PNG scatter plot serving)
- GET / (interactive SPA dashboard HTML delivery)
"""

import pytest
from fastapi.testclient import TestClient
from mutationgate.api import app

client = TestClient(app)


def test_api_health():
    """Verify that /api/health returns 200 and all milestone statuses."""
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "milestones_verified" in data
    assert data["milestones_verified"]["B-M10_dashboard"] is True
    assert data["milestones_verified"]["B-M8_quality_gate"] is True


def test_api_ingest_preset():
    """Verify that ingesting a preset repo extracts metadata and candidate tasks."""
    response = client.post("/api/ingest", json={"repo_path": "preset_calculator", "is_remote": False})
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "repository" in data
    assert data["candidates_count"] > 0
    assert len(data["candidates"]) == data["candidates_count"]

    first_cand = data["candidates"][0]
    assert "id" in first_cand
    assert "title" in first_cand
    assert "functions_involved" in first_cand


def test_api_ingest_invalid():
    """Verify that ingesting a non-existent path raises 400."""
    response = client.post("/api/ingest", json={"repo_path": "/non/existent/path/999", "is_remote": False})
    assert response.status_code == 400
    assert "detail" in response.json()


def test_api_quality_gate_evaluate():
    """Verify that /api/quality-gate/evaluate executes the triad gate and returns Harbor task schema."""
    solution_code = '''def is_even(n: int) -> bool:
    return n % 2 == 0
'''
    test_code = '''import pytest
from solution import is_even

def test_even_numbers():
    assert is_even(2) is True
    assert is_even(0) is True
    assert is_even(-4) is True

def test_odd_numbers():
    assert is_even(1) is False
    assert is_even(-3) is False
'''
    payload = {
        "task_id": "api_test_001",
        "title": "Even Number Checker",
        "problem_description": "Implement is_even returning True for even integers and False otherwise.",
        "requirements": ["Return True for even integers", "Return False for odd integers"],
        "acceptance_criteria": ["Handles 0", "Handles negative integers"],
        "solution_code": solution_code,
        "test_code": test_code,
        "min_mutation_score": 0.3,
        "module_name": "solution"
    }

    response = client.post("/api/quality-gate/evaluate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "result" in data
    assert "decision" in data["result"]
    assert "harbor_task" in data
    assert data["harbor_task"]["schema_version"] == "harbor-task-v1"
    assert data["harbor_task"]["name"] == "Even Number Checker"
    assert "quality_gate" in data["harbor_task"]
    assert data["harbor_task"]["quality_gate"]["decision"] in ["ACCEPTED", "REJECTED", "FLAGGED"]


def test_api_calibration_summary():
    """Verify that /api/calibration/summary returns pilot metrics and task pool records."""
    response = client.get("/api/calibration/summary")
    assert response.status_code == 200
    data = response.json()
    assert "total_tasks" in data
    assert "mean_mutation_score" in data
    assert "pearson_r" in data
    assert "spearman_rho" in data
    assert "data_points" in data
    assert len(data["data_points"]) >= 5


def test_api_calibration_chart():
    """Verify that /api/calibration/chart returns image/png bytes."""
    response = client.get("/api/calibration/chart")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert len(response.content) > 1000  # Valid PNG image size


def test_api_dashboard_html():
    """Verify that / serves the interactive SPA dashboard HTML."""
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    text = response.text
    assert "MutationGate" in text
    assert "Triad Quality Gate" in text
    assert "Evaluate Triad Quality Gate" in text
    assert "harbor-task-v1" in text
    assert "Terminal-Bench Ready" in text
    assert "Harbor Task JSON" in text
