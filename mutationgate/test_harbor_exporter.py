"""Tests for Harbor 0.25.0 package exporter (Gate 4)."""

from pathlib import Path
import tempfile
import tomllib

from mutationgate.generators import RepoTaskFactory
from mutationgate.harbor_exporter import export_harbor_package, validate_harbor_package_structure
from mutationgate.ingestion import RepositoryIngestor
from mutationgate.planner import TaskPlanner


CLICK_REPO = Path("repos/click")
CLICK_BASE_COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"


def test_harbor_exporter_produces_valid_package_structure():
    """Verify exported Harbor 0.25.0 directory contains all required files and metadata."""
    ingestor = RepositoryIngestor()
    meta = ingestor.ingest_repository(str(CLICK_REPO))
    plans = TaskPlanner(seed=42).plan(meta, max_tasks=5, track1_mode=True)
    param_plan = next(p for p in plans if p.task_type == "new_param_type")

    pkg = RepoTaskFactory(max_retries=1, test_timeout=60).generate_task(
        param_plan, meta, expected_base_commit=CLICK_BASE_COMMIT
    )
    with tempfile.TemporaryDirectory(prefix="mg_harbor_export_") as tmp:
        task_dir = export_harbor_package(pkg, Path(tmp))
        ok, errs = validate_harbor_package_structure(task_dir)
        assert ok is True, errs

        cfg = tomllib.loads((task_dir / "task.toml").read_text(encoding="utf-8"))
        assert cfg["schema_version"] == "1.4"
        assert cfg["metadata"]["base_commit"] == CLICK_BASE_COMMIT
        assert cfg["metadata"]["repository"] == "pallets/click"
        assert cfg["metadata"]["license"] == "BSD-3-Clause"
