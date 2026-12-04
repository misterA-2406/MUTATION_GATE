"""Gate 2 tests: AST indexing, approved repo validation, Track 1 planner, and Click vertical slice."""

from pathlib import Path
import subprocess
import tempfile

import pytest

from mutationgate.generators import RepoTaskFactory
from mutationgate.ingestion import RepositoryIngestor
from mutationgate.planner import PROHIBITED_TRACK1_TYPES, TaskPlanner
from mutationgate.test_fixtures import create_calculator_test_repo


CLICK_REPO = Path("repos/click")
CLICK_BASE_COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"


def test_ast_indexing_and_syntax_error_handling():
    """Verify AST parser extracts signatures/classes and records SyntaxError explicitly."""
    with tempfile.TemporaryDirectory(prefix="mg_ast_test_") as tmp:
        root = Path(tmp)
        (root / "good.py").write_text(
            "class Greeter:\n"
            "    def greet(self, name: str, loud: bool = False) -> str:\n"
            "        return name\n\n"
            "async def fetch_item(item_id: int) -> dict:\n"
            "    return {'id': item_id}\n",
            encoding="utf-8",
        )
        (root / "broken.py").write_text("def bad(:\n    pass\n", encoding="utf-8")
        (root / "helper.ts").write_text("export const x = 1;\n", encoding="utf-8")

        meta = RepositoryIngestor().ingest_repository(str(root))
        func_names = {f["name"]: f for f in meta.functions}
        assert "greet" in func_names
        assert "self, name, loud=..." in func_names["greet"]["signature"]
        assert "-> str" in func_names["greet"]["signature"]
        assert "fetch_item" in func_names
        assert func_names["fetch_item"]["is_async"] is True
        assert any(c["name"] == "Greeter" for c in meta.classes)
        assert len(meta.syntax_errors) == 1
        assert meta.syntax_errors[0]["file"] == "broken.py"
        assert "helper.ts" in meta.unsupported_files


def test_approved_repo_and_commit_validation():
    """Reject unapproved repos and validate pinned pallets/click @ 8.5.1."""
    toy = create_calculator_test_repo()
    toy_meta = RepositoryIngestor().ingest_repository(str(toy))
    ok_toy, errs_toy = RepositoryIngestor.validate_track1_repository(toy_meta)
    assert ok_toy is False
    assert any("allow-list" in e for e in errs_toy)

    if not CLICK_REPO.exists():
        pytest.skip("repos/click not cloned")

    click_meta = RepositoryIngestor().ingest_repository(str(CLICK_REPO))
    ok_click, errs_click = RepositoryIngestor.validate_track1_repository(
        click_meta, expected_base_commit=CLICK_BASE_COMMIT
    )
    assert ok_click is True, errs_click
    assert click_meta.approved_repo_id == "pallets/click"
    assert click_meta.commit_sha == CLICK_BASE_COMMIT
    assert click_meta.is_clean_git is True


def test_track1_planner_excludes_bugfix_and_enforces_distinctness():
    """Track 1 mode must emit 5 feature-only tasks with distinct subsystems and interfaces."""
    if not CLICK_REPO.exists():
        pytest.skip("repos/click not cloned")

    click_meta = RepositoryIngestor().ingest_repository(str(CLICK_REPO))
    plans = TaskPlanner(seed=42).plan(click_meta, max_tasks=5, track1_mode=True)
    assert len(plans) == 5
    assert all(p.task_type not in PROHIBITED_TRACK1_TYPES for p in plans)
    assert len({p.subsystem for p in plans}) == 5
    assert len({p.public_interface for p in plans}) == 5
    assert all(p.differentiation_reason for p in plans)


def test_click_bytesize_vertical_slice_end_to_end():
    """Prove one complete repo-grounded Click feature task without modifying repos/click."""
    if not CLICK_REPO.exists():
        pytest.skip("repos/click not cloned")

    ingestor = RepositoryIngestor()
    click_meta = ingestor.ingest_repository(str(CLICK_REPO))
    plans = TaskPlanner(seed=42).plan(click_meta, max_tasks=5, track1_mode=True)
    param_plan = next(p for p in plans if p.task_type == "new_param_type")

    factory = RepoTaskFactory(max_retries=1, test_timeout=60)
    pkg1 = factory.generate_task(param_plan, click_meta, expected_base_commit=CLICK_BASE_COMMIT)
    pkg2 = factory.generate_task(param_plan, click_meta, expected_base_commit=CLICK_BASE_COMMIT)

    assert pkg1.preflight.passed is True, pkg1.preflight.errors
    assert pkg1.preflight.novelty_ok is True
    assert pkg1.preflight.patch_applies_ok is True
    assert pkg1.preflight.untouched_feature_fails is True
    assert pkg1.preflight.untouched_regression_passes is True
    assert pkg1.preflight.patched_feature_passes is True
    assert pkg1.preflight.patched_regression_passes is True
    assert pkg1.preflight.leak_check_ok is True

    # Determinism check
    assert pkg1.content_hashes == pkg2.content_hashes

    # Canonical repos/click must remain completely untouched
    status = subprocess.run(
        ["git", "-C", str(CLICK_REPO), "status", "--porcelain"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert status.stdout.strip() == ""


def test_all_five_click_tasks_generate_and_pass_preflight():
    """Verify all 5 distinct Track 1 Click tasks generate cleanly from the same base commit."""
    if not CLICK_REPO.exists():
        pytest.skip("repos/click not cloned")

    ingestor = RepositoryIngestor()
    click_meta = ingestor.ingest_repository(str(CLICK_REPO))
    plans = TaskPlanner(seed=42).plan(click_meta, max_tasks=5, track1_mode=True)
    assert len(plans) == 5

    factory = RepoTaskFactory(max_retries=1, test_timeout=60)
    packages = [factory.generate_task(p, click_meta, expected_base_commit=CLICK_BASE_COMMIT) for p in plans]

    assert all(pkg.preflight.passed for pkg in packages)
    assert len({pkg.content_hashes["patch_sha256"] for pkg in packages}) == 5
    assert all(pkg.base_commit == CLICK_BASE_COMMIT for pkg in packages)

    status = subprocess.run(
        ["git", "-C", str(CLICK_REPO), "status", "--porcelain"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert status.stdout.strip() == ""
