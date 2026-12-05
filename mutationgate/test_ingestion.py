"""Deterministic repository ingestion tests (offline-safe, cross-platform)."""

import json
from pathlib import Path

from mutationgate.ingestion import RepositoryIngestor


CLICK_REPO = Path("repos/click")
EXPECTED_CLICK_SHA = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"


def test_local_repo():
    """Verify RepositoryIngestor extracts AST metadata and candidates from pinned repos/click."""
    assert CLICK_REPO.exists(), "repos/click must exist (run scripts/setup_click_repo.py)"
    ingestor = RepositoryIngestor()
    metadata = ingestor.ingest_repository(str(CLICK_REPO), is_remote=False)

    assert metadata.name == "click"
    assert metadata.commit_sha == EXPECTED_CLICK_SHA
    assert metadata.is_approved_repo is True
    assert metadata.approved_repo_id == "pallets/click"
    assert metadata.has_tests is True
    assert len(metadata.python_files) > 0
    assert len(metadata.functions) > 0
    assert len(metadata.classes) > 0

    candidates = ingestor.extract_candidate_tasks(metadata)
    assert len(candidates) > 0


def test_with_clone(tmp_path):
    """Verify ingestion serialization and workspace isolation without network calls."""
    ingestor = RepositoryIngestor(workspace_dir=str(tmp_path))
    metadata = ingestor.ingest_repository(str(CLICK_REPO), is_remote=False)
    candidates = ingestor.extract_candidate_tasks(metadata)

    output = {
        "metadata": {
            "name": metadata.name,
            "commit_sha": metadata.commit_sha,
            "python_files": metadata.python_files[:20],
            "test_files_count": len(metadata.test_files),
            "modules_count": len(metadata.modules),
            "functions_count": len(metadata.functions),
            "classes_count": len(metadata.classes),
        },
        "candidates": [
            {
                "id": c.id,
                "title": c.title,
                "task_type": c.task_type,
                "complexity_estimate": c.complexity_estimate,
                "files_involved": c.files_involved,
                "acceptance_criteria": c.acceptance_criteria,
            }
            for c in candidates
        ],
    }

    out_file = tmp_path / "test_ingestion_output.json"
    out_file.write_text(json.dumps(output, indent=2), encoding="utf-8")
    loaded = json.loads(out_file.read_text(encoding="utf-8"))
    assert loaded["metadata"]["commit_sha"] == EXPECTED_CLICK_SHA
    assert len(loaded["candidates"]) > 0
