"""Red-team evaluation harness for MutationGate (Phase 1).

Evaluates labelled known-bad and known-good coding tasks through QualityGate
and produces a confusion matrix, precision, recall, F1, and false-positive /
false-negative case lists in artifacts/redteam_report.json and .md.

Usage:
    python -m mutationgate.bench.redteam
"""

import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from mutationgate.mutation import MutationConfig
from mutationgate.quality_gate import QualityGate, QualityGateConfig, TriadGateDecision
from mutationgate.specification import TaskSpec


DEFAULT_CASES_PATH = Path("bench/redteam_cases/cases.json")


def load_redteam_cases(cases_path: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Load labelled red-team cases from JSON."""
    path = cases_path or DEFAULT_CASES_PATH
    return json.loads(path.read_text(encoding="utf-8"))


def run_redteam(
    cases_path: Optional[Path] = None,
    output_dir: Path = Path("artifacts"),
    min_mutation_score: float = 0.4,
) -> Dict[str, Any]:
    """Run all red-team cases through QualityGate and return metrics + confusion matrix."""
    cases = load_redteam_cases(cases_path)
    gate = QualityGate(
        QualityGateConfig(
            min_mutation_score=min_mutation_score,
            flag_margin=0.0,  # Sharp ACCEPTED vs REJECTED/FLAGGED boundary for binary red-team eval
            mutation_config=MutationConfig(max_mutants=8, seed=42),
        )
    )

    tp = fp = tn = fn = 0
    false_positives: List[Dict[str, Any]] = []
    false_negatives: List[Dict[str, Any]] = []
    records: List[Dict[str, Any]] = []

    t0 = time.time()
    for case in cases:
        spec = TaskSpec(
            task_id=case["id"],
            title=case["id"],
            repository_context="",
            repository_path="",
            repository_name="redteam_bench",
            problem_description=case["prompt"],
            existing_behavior="",
            expected_behavior=case["prompt"],
            requirements=[case["prompt"]],
            acceptance_criteria=[case["prompt"]],
            task_type="feature",
        )
        res = gate.evaluate(
            task_spec=spec,
            solution_code=case["solution"],
            test_code=case["test"],
            module_name="solution",
            starter_code=case.get("starter"),
        )
        # Positive class = "bad" (gate should REJECT or FLAG); Negative class = "good" (gate should ACCEPT)
        expected_bad = case["label"] == "bad"
        predicted_bad = res.decision != TriadGateDecision.ACCEPTED

        if expected_bad and predicted_bad:
            tp += 1
        elif (not expected_bad) and predicted_bad:
            fp += 1
            false_positives.append({
                "id": case["id"],
                "category": case["category"],
                "decision": res.decision.value,
                "branch": res.decision_branch,
                "reasons": res.rejection_reasons,
            })
        elif (not expected_bad) and (not predicted_bad):
            tn += 1
        else:
            fn += 1
            false_negatives.append({
                "id": case["id"],
                "category": case["category"],
                "decision": res.decision.value,
                "branch": res.decision_branch,
                "mutation_score": res.mutation_result.mutation_score,
            })

        records.append({
            "id": case["id"],
            "label": case["label"],
            "category": case["category"],
            "domain": case["domain"],
            "decision": res.decision.value,
            "decision_branch": res.decision_branch,
            "mutation_score": res.mutation_result.mutation_score,
            "correct": expected_bad == predicted_bad,
        })

    precision = round(tp / (tp + fp), 4) if (tp + fp) > 0 else 0.0
    recall = round(tp / (tp + fn), 4) if (tp + fn) > 0 else 0.0
    f1 = round((2 * precision * recall) / (precision + recall), 4) if (precision + recall) > 0 else 0.0
    accuracy = round((tp + tn) / len(cases), 4) if cases else 0.0

    report = {
        "total_cases": len(cases),
        "elapsed_seconds": round(time.time() - t0, 3),
        "positive_class": "bad_task_caught",
        "confusion_matrix": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "metrics": {
            "accuracy": accuracy,
            "precision": precision,
            "recall": recall,
            "f1": f1,
        },
        "false_positives": false_positives,
        "false_negatives": false_negatives,
        "records": records,
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "redteam_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    md_lines = [
        "# MutationGate Red-Team Evaluation Report",
        "",
        f"- **Total Cases:** {len(cases)} (elapsed: {report['elapsed_seconds']}s)",
        f"- **Confusion Matrix (Positive = bad task caught):** TP={tp}, FP={fp}, TN={tn}, FN={fn}",
        f"- **Accuracy:** {accuracy:.2%} | **Precision:** {precision:.2%} | **Recall:** {recall:.2%} | **F1:** {f1:.2%}",
        "",
        "## False Positives (Good tasks rejected/flagged)",
        *(["- None"] if not false_positives else [f"- `{x['id']}` ({x['branch']}): {x['reasons']}" for x in false_positives]),
        "",
        "## False Negatives (Bad tasks missed)",
        *(["- None"] if not false_negatives else [f"- `{x['id']}` ({x['category']}): {x['branch']}" for x in false_negatives]),
        "",
    ]
    (output_dir / "redteam_report.md").write_text("\n".join(md_lines), encoding="utf-8")
    return report


if __name__ == "__main__":
    rep = run_redteam()
    print(json.dumps({k: rep[k] for k in ("total_cases", "confusion_matrix", "metrics")}, indent=2))
