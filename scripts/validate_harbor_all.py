"""Run mandatory Harbor 0.25.0 NOP and Oracle Docker validations on all 5 Click tasks."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional


HARBOR_EXE = str(Path(".venv/Scripts/harbor.exe"))
TASKS_ROOT = Path("artifacts/generated_tasks")
OUT_ROOT = Path("artifacts/harbor_validation")


def _find_latest_reward(out_dir: Path) -> Dict[str, Any]:
    """Locate reward.txt and result.json from the latest Harbor run in out_dir."""
    reward_files = sorted(out_dir.rglob("reward.txt"), key=lambda p: p.stat().st_mtime, reverse=True)
    result_files = sorted(out_dir.rglob("result.json"), key=lambda p: p.stat().st_mtime, reverse=True)

    reward_val: Optional[float] = None
    if reward_files:
        raw = reward_files[0].read_text(encoding="utf-8").strip()
        try:
            reward_val = float(raw)
        except ValueError:
            reward_val = None

    n_errors: Optional[int] = None
    result_json_path: Optional[str] = None
    if result_files:
        result_json_path = str(result_files[0])
        try:
            data = json.loads(result_files[0].read_text(encoding="utf-8"))
            n_errors = data.get("n_errors")
            if reward_val is None:
                stats = data.get("stats", {})
                evals = stats.get("evals", {})
                for ev in evals.values():
                    rs = ev.get("reward_stats", {}).get("reward", {})
                    if rs:
                        reward_val = float(next(iter(rs.keys())))
                        break
        except Exception:
            pass

    return {
        "reward": reward_val,
        "n_errors": n_errors,
        "result_json": result_json_path,
        "reward_txt": str(reward_files[0]) if reward_files else None,
    }


def main() -> None:
    task_dirs = sorted([d for d in TASKS_ROOT.iterdir() if d.is_dir()])
    OUT_ROOT.mkdir(parents=True, exist_ok=True)

    summary_tasks: List[Dict[str, Any]] = []
    for tdir in task_dirs:
        task_id = tdir.name
        task_out = OUT_ROOT / task_id
        nop_out = task_out / "nop"
        oracle_out = task_out / "oracle"
        nop_out.mkdir(parents=True, exist_ok=True)
        oracle_out.mkdir(parents=True, exist_ok=True)

        nop_cmd = [HARBOR_EXE, "run", "-p", str(tdir), "-a", "nop", "-k", "1", "-o", str(nop_out), "--no-delete", "-y"]
        nop_proc = subprocess.run(nop_cmd, capture_output=True, text=True)
        (task_out / "nop_cli.log").write_text(nop_proc.stdout + "\n" + nop_proc.stderr, encoding="utf-8")
        nop_info = _find_latest_reward(nop_out)

        oracle_cmd = [HARBOR_EXE, "run", "-p", str(tdir), "-a", "oracle", "-k", "1", "-o", str(oracle_out), "--no-delete", "-y"]
        oracle_proc = subprocess.run(oracle_cmd, capture_output=True, text=True)
        (task_out / "oracle_cli.log").write_text(oracle_proc.stdout + "\n" + oracle_proc.stderr, encoding="utf-8")
        oracle_info = _find_latest_reward(oracle_out)

        passed = (
            nop_proc.returncode == 0
            and oracle_proc.returncode == 0
            and nop_info["reward"] == 0.0
            and oracle_info["reward"] == 1.0
        )
        summary_tasks.append({
            "task_id": task_id,
            "task_dir": str(tdir),
            "nop": {"rc": nop_proc.returncode, **nop_info},
            "oracle": {"rc": oracle_proc.returncode, **oracle_info},
            "passed": passed,
        })

    summary = {
        "harbor_version": "0.25.0",
        "total_tasks": len(summary_tasks),
        "all_passed": len(summary_tasks) == 5 and all(t["passed"] for t in summary_tasks),
        "tasks": summary_tasks,
    }
    (OUT_ROOT / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({
        "total_tasks": summary["total_tasks"],
        "all_passed": summary["all_passed"],
        "rewards": [
            {"task_id": t["task_id"], "nop": t["nop"]["reward"], "oracle": t["oracle"]["reward"], "passed": t["passed"]}
            for t in summary_tasks
        ],
    }, indent=2))


if __name__ == "__main__":
    main()
