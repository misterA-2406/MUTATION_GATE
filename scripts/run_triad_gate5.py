"""Run Gate 5 Triad Quality Gate evaluation on all 5 exported Click Harbor tasks."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

from mutationgate.agent_probe import AgentProbe, AgentProbeConfig
from mutationgate.mutation import MutationConfig, MutationRunner
from mutationgate.oracleshield import OracleShield
from mutationgate.specification import TaskSpec


CLICK_REPO = Path("repos/click")
TASKS_ROOT = Path("artifacts/generated_tasks")
HARBOR_SUMMARY = Path("artifacts/harbor_validation/summary.json")
TRIAD_OUT = Path("artifacts/triad")


def main() -> None:
    TRIAD_OUT.mkdir(parents=True, exist_ok=True)
    harbor_map: Dict[str, Any] = {}
    if HARBOR_SUMMARY.exists():
        hdata = json.loads(HARBOR_SUMMARY.read_text(encoding="utf-8"))
        harbor_map = {t["task_id"]: t for t in hdata.get("tasks", [])}

    mut_runner = MutationRunner(MutationConfig(max_mutants=12, timeout_per_mutant=10, seed=42))
    shield = OracleShield()
    naive_probe = AgentProbe(AgentProbeConfig(runner_name="naive_baseline", timeout_seconds=15))

    rows: List[Dict[str, Any]] = []
    for tdir in sorted([d for d in TASKS_ROOT.iterdir() if d.is_dir()]):
        task_id = tdir.name
        instruction_md = (tdir / "instruction.md").read_text(encoding="utf-8")
        git_patch = (tdir / "solution" / "fix.patch").read_text(encoding="utf-8")
        feat_files = list((tdir / "tests").glob("test_feature_*.py"))
        if not feat_files:
            raise RuntimeError(f"No feature test found in {tdir}")
        feat_file = feat_files[0]
        feat_code = feat_file.read_text(encoding="utf-8")

        # Signal 1: Repo-aware Mutation Diagnostics
        mut_res = mut_runner.run_repo_patch_mutation(
            repo_path=CLICK_REPO,
            git_patch=git_patch,
            feature_test_filename=feat_file.name,
            feature_test_code=feat_code,
        )

        # Signal 2: OracleShield static semantic checks
        oracle_checks = shield.run_all_checks(
            test_code=feat_code,
            solution_code=git_patch,
            module_name="click",
        )
        oracle_hard_fails = [
            c.check_id for c in oracle_checks if c.status == "fail"
        ]

        # Signal 3: Agent Probe (naive baseline must fail; live LLM reported transparently if no key)
        spec = TaskSpec(
            task_id=task_id,
            title=task_id,
            repository_context="pallets/click",
            repository_path=str(CLICK_REPO),
            repository_name="click",
            problem_description=instruction_md,
            existing_behavior="",
            expected_behavior="",
            requirements=[instruction_md[:120]],
            acceptance_criteria=[instruction_md[:120]],
        )
        naive_res = naive_probe.run(spec, solution_code=git_patch, test_code=feat_code)

        harbor_entry = harbor_map.get(task_id, {})
        harbor_ok = bool(harbor_entry.get("passed"))

        verdict = (
            "ACCEPTED"
            if (harbor_ok and mut_res.mutation_score >= 0.4 and not oracle_hard_fails and naive_res.pass_fail == "fail")
            else "REJECTED"
        )

        record = {
            "task_id": task_id,
            "verdict": verdict,
            "harbor_validation": {
                "nop_reward": harbor_entry.get("nop", {}).get("reward"),
                "oracle_reward": harbor_entry.get("oracle", {}).get("reward"),
                "passed": harbor_ok,
            },
            "signal_1_mutation": {
                "mutants_generated": mut_res.mutants_generated,
                "mutants_executed": mut_res.mutants_executed,
                "mutants_killed": mut_res.mutants_killed,
                "mutants_surviving": mut_res.mutants_surviving,
                "mutation_score": mut_res.mutation_score,
                "adjusted_mutation_score": mut_res.adjusted_mutation_score,
                "operator_mix": mut_res.operator_mix,
                "surviving_examples": mut_res.surviving_mutant_examples,
            },
            "signal_2_oracleshield": {
                "hard_fails": oracle_hard_fails,
                "checks": [
                    {"id": c.check_id, "status": c.status, "evidence": c.evidence}
                    for c in oracle_checks
                ],
            },
            "signal_3_agent_probe": {
                "naive_baseline_status": naive_res.pass_fail,
                "live_llm_status": "not_run_no_api_key",
                "telemetry_mode": naive_res.token_info.get("telemetry_mode") if naive_res.token_info else None,
            },
        }
        (TRIAD_OUT / f"{task_id}.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
        rows.append(record)

    summary = {
        "total_tasks": len(rows),
        "accepted_count": sum(1 for r in rows if r["verdict"] == "ACCEPTED"),
        "tasks": [
            {
                "task_id": r["task_id"],
                "verdict": r["verdict"],
                "harbor_passed": r["harbor_validation"]["passed"],
                "mutation_score": r["signal_1_mutation"]["mutation_score"],
                "mutants_killed": r["signal_1_mutation"]["mutants_killed"],
                "mutants_executed": r["signal_1_mutation"]["mutants_executed"],
                "oracle_hard_fails": r["signal_2_oracleshield"]["hard_fails"],
                "naive_baseline": r["signal_3_agent_probe"]["naive_baseline_status"],
            }
            for r in rows
        ],
    }
    (TRIAD_OUT / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
