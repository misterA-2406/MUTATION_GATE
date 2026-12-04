"""End-to-end MutationGate benchmark & artifact pipeline runner.

Executes:
1. Sample multi-repo materialization
2. Red-team evaluation -> artifacts/redteam_report.{json,md}
3. Variation report      -> artifacts/variation_report.json + variation_plot.png
4. Repeatability check   -> artifacts/repeatability_report.json
5. Expanded calibration  -> artifacts/calibration_evidence.json + calibration_plot.png
   (n=20 tasks x 2 runners = 40 data points across template-only & naive_baseline)
"""

import json
from pathlib import Path

from mutationgate.bench.redteam import run_redteam
from mutationgate.bench.repeatability import run_repeatability_check
from mutationgate.bench.variation import run_variation_report
from mutationgate.calibration import CalibrationPool, CalibrationRunner
from scripts.fetch_sample_repos import ensure_sample_repos


def main() -> None:
    out = Path("artifacts")
    out.mkdir(parents=True, exist_ok=True)

    repos = ensure_sample_repos()
    redteam = run_redteam(output_dir=out)
    variation = run_variation_report(output_dir=out)
    repeatability = run_repeatability_check(output_dir=out)

    pool = CalibrationPool.get_expanded_pool(min_tasks=20)
    cal_runner = CalibrationRunner()
    cal_report = cal_runner.run_pilot(tasks=pool, runners=["template-only", "naive_baseline"])
    cal_report.export_json(str(out / "calibration_evidence.json"))
    CalibrationRunner.generate_calibration_chart(cal_report, str(out / "calibration_plot.png"))

    summary = {
        "repos_materialized": [str(p.name) for p in repos],
        "redteam_metrics": redteam["metrics"],
        "variation_tasks": variation["total_tasks"],
        "variation_jaccard_mean": variation["pairwise_distinctness"]["token_jaccard_mean"],
        "repeatability_deterministic": repeatability["same_seed_deterministic"],
        "calibration_n": cal_report.total_tasks,
        "calibration_pearson_r": cal_report.to_dict()["pearson_r"],
        "calibration_spearman_rho": cal_report.to_dict()["spearman_rho"],
        "calibration_pearson_ci_95": cal_report.pearson_ci_95,
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
