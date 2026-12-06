"""Run Gate 5 Triad Quality Gate evaluation on all 5 exported Click Harbor tasks."""

from __future__ import annotations

import ast
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Set

from mutationgate.agent_probe import AgentProbe, AgentProbeConfig
from mutationgate.mutation import MutationConfig, MutationRunner
from mutationgate.oracleshield import OracleShield
from mutationgate.specification import TaskSpec


CLICK_REPO = Path("repos/click")
TASKS_ROOT = Path("artifacts/generated_tasks")
HARBOR_SUMMARY = Path("artifacts/harbor_validation/summary.json")
TRIAD_OUT = Path("artifacts/triad")


def _extract_patched_python_source(repo_path: Path, git_patch: str) -> str:
    """Apply git_patch in an isolated temp copy and return only AST definitions touched by the patch."""
    touched_lines: Dict[str, Set[int]] = {}
    cur_file: str | None = None
    cur_line = 0
    for ln in git_patch.splitlines():
        if ln.startswith("+++ b/"):
            cur_file = ln[6:].strip()
            if cur_file.endswith(".py"):
                touched_lines.setdefault(cur_file, set())
            else:
                cur_file = None
        elif ln.startswith("@@ ") and cur_file:
            m = re.search(r"\+(\d+)(?:,\d+)?", ln)
            if m:
                cur_line = int(m.group(1))
        elif cur_file and ln.startswith("+") and not ln.startswith("+++"):
            touched_lines[cur_file].add(cur_line)
            cur_line += 1
        elif cur_file and not ln.startswith("-"):
            cur_line += 1

    if not touched_lines:
        return ""
    with tempfile.TemporaryDirectory(prefix="mg_oracle_src_") as tmpdir:
        work_repo = Path(tmpdir) / "repo"
        shutil.copytree(
            repo_path,
            work_repo,
            ignore=shutil.ignore_patterns(".pytest_cache", "__pycache__", "*.pyc"),
        )
        pfile = Path(tmpdir) / "fix.patch"
        pfile.write_text(git_patch, encoding="utf-8", newline="\n")
        subprocess.run(
            ["git", "-C", str(work_repo), "apply", str(pfile)],
            capture_output=True,
            text=True,
            check=True,
            timeout=15,
        )
        chunks: List[str] = []
        for rel, line_set in touched_lines.items():
            fpath = work_repo / rel
            if not fpath.exists():
                continue
            src = fpath.read_text(encoding="utf-8", errors="ignore")
            try:
                tree = ast.parse(src)
                for node in tree.body:
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        start = getattr(node, "lineno", 0)
                        end = getattr(node, "end_lineno", start)
                        if any(start <= ln <= end for ln in line_set):
                            seg = ast.get_source_segment(src, node)
                            if seg:
                                chunks.append(seg)
            except SyntaxError:
                chunks.append(src)
        return "\n\n".join(chunks)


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

        # Signal 2: OracleShield static semantic checks on actual patched Python files
        patched_python = _extract_patched_python_source(CLICK_REPO, git_patch)
        oracle_checks = shield.run_all_checks(
            test_code=feat_code,
            solution_code=patched_python,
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

        # Track 1 Harbor-verified gate uses a strict binary threshold (mutation_score >= 0.40,
        # flag_margin=0.0) once Harbor nop=0.0 / oracle=1.0 passes. By contrast, QualityGate.evaluate()
        # applies QualityGateConfig.flag_margin=0.10 (flagging 0.40 <= score < 0.50, such as
        # track1_types_new_param_type_42 at 0.417, as borderline for manual review).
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
