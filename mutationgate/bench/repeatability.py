"""Repeatability & determinism benchmark for MutationGate (Phase 2).

Verifies:
(a) Same seed, run twice -> byte-identical spec, solution, test hashes, and verdicts.
(b) Different seeds -> different task plans/specs.
"""

import json
from pathlib import Path
from typing import Any, Dict, List

from mutationgate.generators import TemplateGenerator
from mutationgate.ingestion import RepositoryIngestor
from mutationgate.mutation import MutationConfig
from mutationgate.planner import TaskPlanner
from mutationgate.quality_gate import QualityGate, QualityGateConfig
from mutationgate.test_fixtures import create_calculator_test_repo


def run_repeatability_check(
    seed_a: int = 42,
    seed_b: int = 99,
    output_dir: Path = Path("artifacts"),
) -> Dict[str, Any]:
    """Run determinism and seed-variation checks on preset_calculator."""
    repo_path = create_calculator_test_repo()
    ingestor = RepositoryIngestor()
    meta = ingestor.ingest_repository(str(repo_path))
    gen = TemplateGenerator()

    def _run_once(seed: int) -> List[Dict[str, Any]]:
        planner = TaskPlanner(seed=seed)
        plans = planner.plan(meta, max_tasks=3)
        gate = QualityGate(
            QualityGateConfig(
                min_mutation_score=0.4,
                mutation_config=MutationConfig(max_mutants=6, seed=seed),
            )
        )
        out = []
        for p in plans:
            b = gen.generate(p, meta)
            res = gate.evaluate(b.spec, b.reference_solution, b.test_code, module_name=b.module_name, starter_code=b.starter_code)
            out.append({
                "plan_id": p.plan_id,
                "task_type": p.task_type,
                "target": p.target_symbol,
                "hashes": b.content_hashes,
                "verdict": res.decision.value,
                "mutation_score": res.mutation_result.mutation_score,
            })
        return out

    run1 = _run_once(seed_a)
    run2 = _run_once(seed_a)
    run_diff = _run_once(seed_b)

    same_seed_rows = []
    all_identical = True
    for r1, r2 in zip(run1, run2):
        match = (r1["hashes"] == r2["hashes"]) and (r1["verdict"] == r2["verdict"])
        if not match:
            all_identical = False
        same_seed_rows.append({
            "task": f"{r1['target']}:{r1['task_type']}",
            "seed": seed_a,
            "run1_solution_sha": r1["hashes"]["solution_sha256"][:12],
            "run2_solution_sha": r2["hashes"]["solution_sha256"][:12],
            "run1_verdict": r1["verdict"],
            "run2_verdict": r2["verdict"],
            "identical": match,
        })

    diff_seed_changed = [r["plan_id"] for r in run1] != [r["plan_id"] for r in run_diff]

    report = {
        "same_seed_deterministic": all_identical,
        "different_seed_varies": diff_seed_changed,
        "seed_a": seed_a,
        "seed_b": seed_b,
        "same_seed_table": same_seed_rows,
        "seed_b_plans": [r["plan_id"] for r in run_diff],
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "repeatability_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    print(json.dumps(run_repeatability_check(), indent=2))
