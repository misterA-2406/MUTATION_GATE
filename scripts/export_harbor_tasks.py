"""Export all 5 Gate 3 Click tasks as Harbor 0.25.0 packages and run Harbor lint."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from mutationgate.generators import RepoTaskFactory
from mutationgate.harbor_exporter import export_harbor_package, validate_harbor_package_structure
from mutationgate.ingestion import RepositoryIngestor
from mutationgate.planner import TaskPlanner


CLICK_REPO = Path("repos/click")
CLICK_BASE_COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"


def main() -> None:
    ingestor = RepositoryIngestor()
    meta = ingestor.ingest_repository(str(CLICK_REPO))
    plans = TaskPlanner(seed=42).plan(meta, max_tasks=5, track1_mode=True)
    factory = RepoTaskFactory(max_retries=2, test_timeout=60)

    out_root = Path("artifacts/generated_tasks")
    out_root.mkdir(parents=True, exist_ok=True)

    results = []
    for plan in plans:
        pkg = factory.generate_task(plan, meta, expected_base_commit=CLICK_BASE_COMMIT)
        tdir = export_harbor_package(pkg, out_root)
        ok_struct, errs = validate_harbor_package_structure(tdir)
        if not ok_struct:
            raise RuntimeError(f"Structure check failed for {pkg.task_id}: {errs}")

        lint_res = subprocess.run(
            [str(Path(".venv/Scripts/harbor.exe")), "lint", str(tdir)],
            capture_output=True,
            text=True,
        )
        results.append({
            "task_id": pkg.task_id,
            "task_dir": str(tdir),
            "structure_ok": ok_struct,
            "harbor_lint_rc": lint_res.returncode,
            "harbor_lint_out": (lint_res.stdout + lint_res.stderr).strip()[:300],
        })

    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
