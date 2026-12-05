"""Phase 3 tests: RepoProfile, Python/TypeScript adapters, general synthesis, Harbor export, and Render config."""

import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from mutationgate.adapters import PythonAdapter, TypeScriptAdapter, get_adapter
from mutationgate.api import app
from mutationgate.generators.repo_factory import RepoPreflightReport, RepoTaskPackage
from mutationgate.generators.repo_grounded import RepoGroundedGenerator
from mutationgate.harbor_exporter import export_harbor_package, validate_harbor_package_structure
from mutationgate.ingestion import RepositoryIngestor
from mutationgate.planner import TaskPlanner
from mutationgate.profiles import REPO_PROFILES, UnsupportedRepositoryError, detect_repo_profile
from mutationgate.sandbox import scrubbed_env
from mutationgate.security import validate_remote_git_url
from mutationgate.specification import TaskSpec


client = TestClient(app)


def _init_git_repo(path: Path, remote_url: str) -> str:
    subprocess.run(["git", "init", str(path)], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(path), "config", "user.email", "test@local"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(path), "config", "user.name", "Test"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(path), "remote", "add", "origin", remote_url], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(path), "add", "."], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(path), "commit", "-m", "init"], check=True, capture_output=True)
    return subprocess.run(["git", "-C", str(path), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()


def test_repo_profiles_and_unsupported_rejection(tmp_path):
    """Verify supported RepoProfiles and explicit rejection of Rust/Go/C++ repositories."""
    for repo_id in ("pallets/click", "fastapi/fastapi", "pydantic/pydantic", "colinhacks/zod"):
        assert repo_id in REPO_PROFILES

    for marker in ("Cargo.toml", "go.mod", "CMakeLists.txt"):
        d = tmp_path / marker.replace(".", "_")
        d.mkdir()
        (d / marker).write_text("placeholder\n", encoding="utf-8")
        with pytest.raises(UnsupportedRepositoryError):
            detect_repo_profile(d)


def test_python_adapter_fastapi_layout_and_general_planner(tmp_path):
    """Verify PythonAdapter handles root-layout repos (source_root='.') and general planner ranks tested modules."""
    repo = tmp_path / "mini_fastapi"
    (repo / "fastapi").mkdir(parents=True)
    (repo / "tests").mkdir()
    (repo / "fastapi" / "__init__.py").write_text("", encoding="utf-8")
    (repo / "fastapi" / "routing.py").write_text(
        "def normalize_path(path: str) -> str:\n    return '/' + path.lstrip('/')\n",
        encoding="utf-8",
    )
    (repo / "tests" / "test_routing.py").write_text(
        "from fastapi.routing import normalize_path\n\ndef test_norm():\n    assert normalize_path('items') == '/items'\n",
        encoding="utf-8",
    )
    _init_git_repo(repo, "https://github.com/fastapi/fastapi.git")

    meta = RepositoryIngestor().ingest_repository(str(repo), is_remote=False)
    assert meta.approved_repo_id == "fastapi/fastapi"
    assert meta.language == "python"
    plans = TaskPlanner(seed=7).plan_general_features(meta, max_tasks=3)
    assert len(plans) >= 1
    assert plans[0].target_symbol == "normalize_path"

    prof = REPO_PROFILES["fastapi/fastapi"]
    adapter = get_adapter(prof)
    assert isinstance(adapter, PythonAdapter)
    tr = adapter.run_tests(repo, ["tests/test_routing.py"], prof, timeout=15)
    assert tr.status == "pass"


def test_typescript_adapter_zod_experiment(tmp_path):
    """Verify TypeScriptAdapter indexes TS exports, mutates TS lines, and reports unavailable without node_modules."""
    repo = tmp_path / "mini_zod"
    (repo / "src").mkdir(parents=True)
    (repo / "src" / "types.ts").write_text(
        "export function isNonEmpty(s: string): boolean {\n  return s.length > 0;\n}\n",
        encoding="utf-8",
    )
    (repo / "src" / "types.test.ts").write_text(
        "import { isNonEmpty } from './types';\ntest('ok', () => expect(isNonEmpty('a')).toBe(true));\n",
        encoding="utf-8",
    )
    _init_git_repo(repo, "https://github.com/colinhacks/zod.git")

    meta = RepositoryIngestor().ingest_repository(str(repo), is_remote=False)
    assert meta.language == "typescript"
    assert meta.approved_repo_id == "colinhacks/zod"
    assert any(f["name"] == "isNonEmpty" for f in meta.functions)

    prof = REPO_PROFILES["colinhacks/zod"]
    adapter = TypeScriptAdapter()
    tr = adapter.run_tests(repo, ["src/types.test.ts"], prof, timeout=10)
    assert tr.status == "unavailable"
    assert adapter._mutate_ts_line("  if (a === b) return true;") is not None


def test_repo_grounded_generator_honest_no_key_and_isolated_preflight(tmp_path, monkeypatch):
    """Verify RepoGroundedGenerator refuses fabrication without API key and verifies patches in isolation."""
    repo = tmp_path / "mini_pydantic"
    (repo / "pydantic").mkdir(parents=True)
    (repo / "tests").mkdir()
    (repo / "pydantic" / "__init__.py").write_text("", encoding="utf-8")
    (repo / "pydantic" / "validators.py").write_text(
        "def parse_port(val: int) -> int:\n    return int(val)\n",
        encoding="utf-8",
    )
    (repo / "tests" / "test_validators.py").write_text(
        "from pydantic.validators import parse_port\n\ndef test_port():\n    assert parse_port(8080) == 8080\n",
        encoding="utf-8",
    )
    sha = _init_git_repo(repo, "https://github.com/pydantic/pydantic.git")

    meta = RepositoryIngestor().ingest_repository(str(repo), is_remote=False)
    plan = TaskPlanner(seed=11).plan_general_features(meta, max_tasks=1)[0]

    monkeypatch.delenv("MUTATIONGATE_LLM_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    gen = RepoGroundedGenerator(test_timeout=20)
    with pytest.raises(RuntimeError, match="requires MUTATIONGATE_LLM_API_KEY"):
        gen.generate_task(plan, meta)

    # Now supply a real unified diff payload and verify full isolated preflight passes
    patch = (
        "diff --git a/pydantic/validators.py b/pydantic/validators.py\n"
        "--- a/pydantic/validators.py\n"
        "+++ b/pydantic/validators.py\n"
        "@@ -1,2 +1,4 @@\n"
        " def parse_port(val: int) -> int:\n"
        "+    if isinstance(val, bool) or int(val) < 1 or int(val) > 65535:\n"
        "+        raise ValueError('invalid port')\n"
        "     return int(val)\n"
    )
    pkg = gen.generate_task(
        plan,
        meta,
        profile=REPO_PROFILES["pydantic/pydantic"],
        synthesized_payload={
            "title": "Validate port bounds in parse_port",
            "instruction_md": "# Validate port\nReject out-of-range ports with ValueError.",
            "git_patch": patch,
            "feature_test_filename": "test_feature_port_bounds.py",
            "feature_test_code": (
                "import pytest\nfrom pydantic.validators import parse_port\n\n"
                "def test_rejects_bad_port():\n"
                "    with pytest.raises(ValueError):\n        parse_port(0)\n"
            ),
            "regression_tests": ["tests/test_validators.py"],
            "changed_files": ["pydantic/validators.py"],
            "novel_symbols": [],
        },
    )
    assert pkg.preflight.passed is True, pkg.preflight.errors
    assert pkg.base_commit == sha


def test_parameterized_harbor_exporter_for_fastapi_and_zod(tmp_path):
    """Verify Harbor exporter parameterizes Dockerfile and task.toml per RepoProfile."""
    for repo_id, expected_img in (("fastapi/fastapi", "python:3.12-slim"), ("colinhacks/zod", "node:20-slim")):
        prof = REPO_PROFILES[repo_id]
        spec = TaskSpec(
            task_id=f"test_{prof.language}_task",
            title="Test",
            repository_context=repo_id,
            repository_path="",
            repository_name=repo_id.split("/")[-1],
            problem_description="desc",
            existing_behavior="",
            expected_behavior="exp",
        )
        pkg = RepoTaskPackage(
            task_id=spec.task_id,
            spec=spec,
            instruction_md="# Task\nImplement feature.",
            git_patch="diff --git a/a b/a\n",
            feature_test_filename="test_feature_demo.py",
            feature_test_code="def test_ok():\n    assert True\n",
            regression_tests=[],
            changed_files=["a"],
            base_commit="a" * 40,
            approved_repo_id=repo_id,
            preflight=RepoPreflightReport(True, True, True, True, True, True, True, True),
        )
        out = export_harbor_package(pkg, tmp_path, profile=prof)
        ok, errs = validate_harbor_package_structure(out)
        assert ok is True, errs
        df = (out / "environment" / "Dockerfile").read_text(encoding="utf-8")
        assert expected_img in df
        assert repo_id in df


def test_security_sandbox_render_scrubbing_and_api_profiles(monkeypatch):
    """Verify RENDER_*/DATABASE_URL scrubbing, GitHub allowlist for fastapi/pydantic, and /api/profiles."""
    monkeypatch.setenv("RENDER_API_KEY", "rnd_secret")
    monkeypatch.setenv("DATABASE_URL", "postgres://user:pass@host/db")
    env = scrubbed_env()
    assert "RENDER_API_KEY" not in env
    assert "DATABASE_URL" not in env

    import socket
    from unittest.mock import patch

    with patch("socket.getaddrinfo", return_value=[(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("140.82.121.4", 443))]):
        url, host = validate_remote_git_url("https://github.com/fastapi/fastapi.git", enforce_allowlist=True)
    assert host == "github.com"

    r_prof = client.get("/api/profiles")
    assert r_prof.status_code == 200
    ids = {p["repo_id"] for p in r_prof.json()["profiles"]}
    assert {"pallets/click", "fastapi/fastapi", "pydantic/pydantic", "colinhacks/zod"} <= ids

    r_health = client.get("/api/health")
    assert r_health.status_code == 200
