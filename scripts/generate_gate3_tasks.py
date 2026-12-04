"""Generate and locally validate all 5 distinct Track 1 Click feature tasks (Gate 3)."""

from __future__ import annotations

import ast
import json
from pathlib import Path
from typing import Any, Dict, List

from mutationgate.generators import RepoTaskFactory
from mutationgate.ingestion import RepositoryIngestor
from mutationgate.planner import TaskPlanner


CLICK_REPO = Path("repos/click")
CLICK_BASE_COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"


def _count_test_functions(test_code: str) -> int:
    tree = ast.parse(test_code)
    return sum(
        1
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_")
    )


def main() -> None:
    ingestor = RepositoryIngestor()
    meta = ingestor.ingest_repository(str(CLICK_REPO))
    ok, errs = RepositoryIngestor.validate_track1_repository(meta, expected_base_commit=CLICK_BASE_COMMIT)
    if not ok:
        raise RuntimeError(f"Repository validation failed: {errs}")

    plans = TaskPlanner(seed=42).plan(meta, max_tasks=5, track1_mode=True)
    factory = RepoTaskFactory(max_retries=2, test_timeout=60)

    out_root = Path("artifacts/gate3_tasks")
    out_root.mkdir(parents=True, exist_ok=True)

    task_summaries: List[Dict[str, Any]] = []
    for plan in plans:
        pkg = factory.generate_task(plan, meta, expected_base_commit=CLICK_BASE_COMMIT)
        tdir = out_root / pkg.task_id
        tdir.mkdir(parents=True, exist_ok=True)
        (tdir / "instruction.md").write_text(pkg.instruction_md, encoding="utf-8")
        (tdir / "fix.patch").write_text(pkg.git_patch, encoding="utf-8", newline="\n")
        (tdir / pkg.feature_test_filename).write_text(pkg.feature_test_code, encoding="utf-8")
        (tdir / "regression_tests.json").write_text(json.dumps(pkg.regression_tests, indent=2), encoding="utf-8")
        (tdir / "metadata.json").write_text(
            json.dumps(
                {
                    "task_id": pkg.task_id,
                    "title": pkg.spec.title,
                    "approved_repo_id": pkg.approved_repo_id,
                    "base_commit": pkg.base_commit,
                    "changed_files": pkg.changed_files,
                    "content_hashes": pkg.content_hashes,
                    "preflight": {
                        "passed": pkg.preflight.passed,
                        "novelty_ok": pkg.preflight.novelty_ok,
                        "patch_applies_ok": pkg.preflight.patch_applies_ok,
                        "untouched_feature_fails": pkg.preflight.untouched_feature_fails,
                        "untouched_regression_passes": pkg.preflight.untouched_regression_passes,
                        "patched_feature_passes": pkg.preflight.patched_feature_passes,
                        "patched_regression_passes": pkg.preflight.patched_regression_passes,
                        "leak_check_ok": pkg.preflight.leak_check_ok,
                        "details": pkg.preflight.details,
                    },
                    "generation_metadata": pkg.generation_metadata,
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        feat_count = _count_test_functions(pkg.feature_test_code)
        task_summaries.append({
            "task_id": pkg.task_id,
            "feature_name": pkg.spec.title,
            "task_type": plan.task_type,
            "user_problem": plan.user_problem,
            "target_subsystem": plan.subsystem,
            "behavioral_change": plan.behavioral_requirement,
            "public_api": plan.public_interface,
            "changed_source_files": pkg.changed_files,
            "feature_test_file": pkg.feature_test_filename,
            "feature_test_count": feat_count,
            "regression_test_files": pkg.regression_tests,
            "regression_test_file_count": len(pkg.regression_tests),
            "base_commit": pkg.base_commit,
            "patch_sha256": pkg.content_hashes["patch_sha256"],
            "pre_patch_result": {
                "feature_tests_failed": pkg.preflight.untouched_feature_fails,
                "regression_tests_passed": pkg.preflight.untouched_regression_passes,
                "feature_rc": pkg.preflight.details.get("untouched_feature_rc"),
                "regression_rc": pkg.preflight.details.get("untouched_regression_rc"),
            },
            "post_patch_result": {
                "feature_tests_passed": pkg.preflight.patched_feature_passes,
                "regression_tests_passed": pkg.preflight.patched_regression_passes,
                "feature_rc": pkg.preflight.details.get("patched_feature_rc"),
                "regression_rc": pkg.preflight.details.get("patched_regression_rc"),
            },
            "novelty_verified": pkg.preflight.novelty_ok,
            "differences_from_other_tasks": plan.differentiation_reason,
            "remaining_limitations": [
                "Validated via local isolated pre-flight only; Gate 4 Harbor Docker NOP/Oracle validation pending."
            ],
        })

    report = {
        "repository": "pallets/click",
        "version": "8.5.1",
        "base_commit": CLICK_BASE_COMMIT,
        "total_tasks": len(task_summaries),
        "distinct_subsystems": len({t["target_subsystem"] for t in task_summaries}),
        "distinct_public_apis": len({t["public_api"] for t in task_summaries}),
        "all_preflight_passed": all(
            t["pre_patch_result"]["feature_tests_failed"]
            and t["pre_patch_result"]["regression_tests_passed"]
            and t["post_patch_result"]["feature_tests_passed"]
            and t["post_patch_result"]["regression_tests_passed"]
            for t in task_summaries
        ),
        "tasks": task_summaries,
    }
    Path("artifacts/task_variation_report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    print(json.dumps({
        "total_tasks": report["total_tasks"],
        "distinct_subsystems": report["distinct_subsystems"],
        "all_preflight_passed": report["all_preflight_passed"],
        "task_ids": [t["task_id"] for t in task_summaries],
    }, indent=2))


if __name__ == "__main__":
    main()
