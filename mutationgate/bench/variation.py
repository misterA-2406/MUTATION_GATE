"""Variation benchmark for MutationGate (Phase 2).

Generates tasks across multiple repositories and task types, runs them through
QualityGate, computes pairwise distinctness (token Jaccard + AST structural
fingerprint distance), and writes artifacts/variation_report.json and .png.
"""

import ast
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Set

from mutationgate.generators import TemplateGenerator, get_generator
from mutationgate.ingestion import RepositoryIngestor
from mutationgate.mutation import MutationConfig
from mutationgate.planner import TaskPlanner
from mutationgate.quality_gate import QualityGate, QualityGateConfig
from scripts.fetch_sample_repos import ensure_sample_repos


def _token_jaccard_distance(a: str, b: str) -> float:
    ta = set(re.findall(r"[a-z0-9_]+", a.lower()))
    tb = set(re.findall(r"[a-z0-9_]+", b.lower()))
    if not ta and not tb:
        return 0.0
    return round(1.0 - (len(ta & tb) / len(ta | tb)), 4)


def _ast_node_set(code: str) -> Set[str]:
    try:
        tree = ast.parse(code)
        return {type(n).__name__ for n in ast.walk(tree)}
    except SyntaxError:
        return set()


def _ast_distance(code_a: str, code_b: str) -> float:
    sa = _ast_node_set(code_a)
    sb = _ast_node_set(code_b)
    if not sa and not sb:
        return 0.0
    return round(1.0 - (len(sa & sb) / len(sa | sb)), 4)


def run_variation_report(
    seed: int = 42,
    tasks_per_repo: int = 4,
    output_dir: Path = Path("artifacts"),
) -> Dict[str, Any]:
    """Run multi-repo generation + gate evaluation and compute variation metrics."""
    repo_paths = ensure_sample_repos()
    ingestor = RepositoryIngestor()
    planner = TaskPlanner(seed=seed)
    generator = get_generator(prefer_llm=False)
    gate = QualityGate(
        QualityGateConfig(
            min_mutation_score=0.4,
            mutation_config=MutationConfig(max_mutants=6, seed=seed),
        )
    )

    items: List[Dict[str, Any]] = []
    for rp in repo_paths:
        meta = ingestor.ingest_repository(str(rp))
        plans = planner.plan(meta, max_tasks=tasks_per_repo)
        for p in plans:
            bundle = generator.generate(p, meta)
            res = gate.evaluate(
                task_spec=bundle.spec,
                solution_code=bundle.reference_solution,
                test_code=bundle.test_code,
                module_name=bundle.module_name,
                starter_code=bundle.starter_code,
            )
            items.append({
                "task_id": bundle.spec.task_id,
                "title": bundle.spec.title,
                "requirements_text": f"{bundle.spec.title} {' '.join(bundle.spec.requirements)}",
                "reference_solution": bundle.reference_solution,
                "task_type": p.task_type,
                "domain": p.domain,
                "difficulty": p.difficulty,
                "source_repo": meta.name,
                "verdict": res.decision.value,
                "mutation_score": res.mutation_result.mutation_score,
            })

    # Pairwise distinctness
    jaccard_dists: List[float] = []
    ast_dists: List[float] = []
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            jaccard_dists.append(_token_jaccard_distance(items[i]["requirements_text"], items[j]["requirements_text"]))
            ast_dists.append(_ast_distance(items[i]["reference_solution"], items[j]["reference_solution"]))

    report = {
        "total_tasks": len(items),
        "seed": seed,
        "generator": generator.name,
        "counts": {
            "by_task_type": dict(Counter(x["task_type"] for x in items)),
            "by_domain": dict(Counter(x["domain"] for x in items)),
            "by_difficulty": dict(Counter(x["difficulty"] for x in items)),
            "by_source_repo": dict(Counter(x["source_repo"] for x in items)),
            "by_verdict": dict(Counter(x["verdict"] for x in items)),
        },
        "pairwise_distinctness": {
            "method": "1 - Jaccard(token_set(title+requirements)) and 1 - Jaccard(AST_node_types(reference_solution))",
            "pairs_compared": len(jaccard_dists),
            "token_jaccard_mean": round(sum(jaccard_dists) / len(jaccard_dists), 4) if jaccard_dists else 0.0,
            "token_jaccard_max": max(jaccard_dists) if jaccard_dists else 0.0,
            "ast_structural_mean": round(sum(ast_dists) / len(ast_dists), 4) if ast_dists else 0.0,
            "ast_structural_max": max(ast_dists) if ast_dists else 0.0,
        },
        "tasks": [
            {k: v for k, v in it.items() if k not in ("requirements_text", "reference_solution")}
            for it in items
        ],
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "variation_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    # Render variation bar chart
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(7, 4), dpi=140)
        fig.patch.set_facecolor("#0F172A")
        ax.set_facecolor("#1E293B")
        types = list(report["counts"]["by_task_type"].keys())
        vals = list(report["counts"]["by_task_type"].values())
        ax.bar(types, vals, color="#22D3EE")
        ax.set_title(f"MutationGate Task Variation (n={len(items)}, Mean Jaccard Dist={report['pairwise_distinctness']['token_jaccard_mean']:.2f})", color="#F8FAFC", fontsize=10)
        ax.tick_params(colors="#CBD5E1", labelsize=8)
        plt.xticks(rotation=20)
        plt.tight_layout()
        plt.savefig(output_dir / "variation_plot.png", facecolor=fig.get_facecolor())
        plt.close(fig)
    except Exception:
        pass

    return report


if __name__ == "__main__":
    rep = run_variation_report()
    print(json.dumps({k: rep[k] for k in ("total_tasks", "counts", "pairwise_distinctness")}, indent=2))
