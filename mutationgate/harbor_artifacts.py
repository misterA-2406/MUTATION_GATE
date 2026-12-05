"""Harbor 0.25.x artifact & result resolver for MutationGate (Phase 2.1).

Discovers real timestamped Harbor run directories under
``artifacts/harbor_validation/<task_id>/<mode>/``, parses ``result.json`` and
``verifier/reward.txt``, resolves real verifier output files, and handles
missing or malformed artifacts explicitly without ever fabricating logs.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional


_RUN_DIR_RE = re.compile(r"^\d{4}-\d{2}-\d{2}__\d{2}-\d{2}-\d{2}$")


def _tail_text(path: Path, max_chars: int = 4000) -> Optional[str]:
    if not path.exists() or not path.is_file():
        return None
    try:
        return path.read_text(encoding="utf-8", errors="ignore")[-max_chars:]
    except OSError:
        return None


def _extract_reward_from_result_json(data: Dict[str, Any]) -> Optional[float]:
    evals = (data.get("stats") or {}).get("evals") or {}
    for eval_entry in evals.values():
        if not isinstance(eval_entry, dict):
            continue
        metrics = eval_entry.get("metrics") or []
        if metrics and isinstance(metrics[0], dict) and metrics[0].get("mean") is not None:
            try:
                return float(metrics[0]["mean"])
            except (TypeError, ValueError):
                pass
        reward_stats = (eval_entry.get("reward_stats") or {}).get("reward") or {}
        for k in reward_stats.keys():
            try:
                return float(k)
            except (TypeError, ValueError):
                pass
    return None


def _extract_errors_from_result_json(data: Dict[str, Any]) -> Optional[int]:
    stats = data.get("stats")
    if isinstance(stats, dict) and stats.get("n_errored_trials") is not None:
        try:
            return int(stats["n_errored_trials"])
        except (TypeError, ValueError):
            pass
    return None


def _find_latest_run_dir(mode_dir: Path) -> Optional[Path]:
    if not mode_dir.exists() or not mode_dir.is_dir():
        return None
    subdirs = [d for d in mode_dir.iterdir() if d.is_dir()]
    if not subdirs:
        return None
    timestamped = [d for d in subdirs if _RUN_DIR_RE.match(d.name)]
    candidates = sorted(timestamped or subdirs, key=lambda p: p.name, reverse=True)
    for cand in candidates:
        if (cand / "result.json").exists():
            return cand
    return candidates[0]


def resolve_harbor_mode(
    task_id: str,
    mode: str,
    validation_root: Path = Path("artifacts/harbor_validation"),
) -> Dict[str, Any]:
    """Resolve a single Harbor validation mode ('nop' or 'oracle') for task_id."""
    task_val_dir = validation_root / task_id
    mode_dir = task_val_dir / mode
    cli_log_path = task_val_dir / f"{mode}_cli.log"
    cli_log_text = _tail_text(cli_log_path)

    run_dir = _find_latest_run_dir(mode_dir)
    if run_dir is None:
        return {
            "mode": mode,
            "status": "missing",
            "error": f"No Harbor run directory found under {mode_dir.as_posix()}",
            "run_dir": None,
            "result_json_path": None,
            "reward_txt_path": None,
            "reward": None,
            "n_errors": None,
            "started_at": None,
            "finished_at": None,
            "cli_log_path": cli_log_path.as_posix() if cli_log_text is not None else None,
            "cli_log": cli_log_text,
            "verifier_files": [],
            "verifier_outputs": {},
        }

    result_json_path = run_dir / "result.json"
    if not result_json_path.exists():
        return {
            "mode": mode,
            "status": "missing",
            "error": f"Missing result.json in {run_dir.as_posix()}",
            "run_dir": run_dir.as_posix(),
            "result_json_path": None,
            "reward_txt_path": None,
            "reward": None,
            "n_errors": None,
            "started_at": None,
            "finished_at": None,
            "cli_log_path": cli_log_path.as_posix() if cli_log_text is not None else None,
            "cli_log": cli_log_text,
            "verifier_files": [],
            "verifier_outputs": {},
        }

    try:
        result_data = json.loads(result_json_path.read_text(encoding="utf-8"))
        if not isinstance(result_data, dict):
            raise ValueError("result.json root is not a JSON object")
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        return {
            "mode": mode,
            "status": "malformed",
            "error": f"Malformed result.json in {result_json_path.as_posix()}: {exc}",
            "run_dir": run_dir.as_posix(),
            "result_json_path": result_json_path.as_posix(),
            "reward_txt_path": None,
            "reward": None,
            "n_errors": None,
            "started_at": None,
            "finished_at": None,
            "cli_log_path": cli_log_path.as_posix() if cli_log_text is not None else None,
            "cli_log": cli_log_text,
            "verifier_files": [],
            "verifier_outputs": {},
        }

    # Locate trial directory (e.g. <task_id>__<hash>)
    trial_dirs = [d for d in run_dir.iterdir() if d.is_dir() and (d / "verifier").exists()]
    verifier_dir = (trial_dirs[0] / "verifier") if trial_dirs else None

    reward_txt_path = (verifier_dir / "reward.txt") if verifier_dir and (verifier_dir / "reward.txt").exists() else None
    reward_from_txt: Optional[float] = None
    if reward_txt_path is not None:
        raw_rw = reward_txt_path.read_text(encoding="utf-8", errors="ignore").strip()
        try:
            reward_from_txt = float(raw_rw)
        except ValueError:
            return {
                "mode": mode,
                "status": "malformed",
                "error": f"Malformed reward.txt value {raw_rw!r} in {reward_txt_path.as_posix()}",
                "run_dir": run_dir.as_posix(),
                "result_json_path": result_json_path.as_posix(),
                "reward_txt_path": reward_txt_path.as_posix(),
                "reward": None,
                "n_errors": _extract_errors_from_result_json(result_data),
                "started_at": result_data.get("started_at"),
                "finished_at": result_data.get("finished_at"),
                "cli_log_path": cli_log_path.as_posix() if cli_log_text is not None else None,
                "cli_log": cli_log_text,
                "verifier_files": [],
                "verifier_outputs": {},
            }

    reward_from_json = _extract_reward_from_result_json(result_data)
    reward = reward_from_txt if reward_from_txt is not None else reward_from_json
    n_errors = _extract_errors_from_result_json(result_data)

    if reward is None:
        return {
            "mode": mode,
            "status": "malformed",
            "error": f"No reward value found in {result_json_path.as_posix()} or verifier/reward.txt",
            "run_dir": run_dir.as_posix(),
            "result_json_path": result_json_path.as_posix(),
            "reward_txt_path": reward_txt_path.as_posix() if reward_txt_path else None,
            "reward": None,
            "n_errors": n_errors,
            "started_at": result_data.get("started_at"),
            "finished_at": result_data.get("finished_at"),
            "cli_log_path": cli_log_path.as_posix() if cli_log_text is not None else None,
            "cli_log": cli_log_text,
            "verifier_files": [],
            "verifier_outputs": {},
        }

    verifier_files: List[str] = []
    verifier_outputs: Dict[str, str] = {}
    if verifier_dir is not None:
        for vf in sorted(p for p in verifier_dir.iterdir() if p.is_file()):
            rel = vf.relative_to(task_val_dir).as_posix()
            verifier_files.append(rel)
            txt = _tail_text(vf)
            if txt is not None:
                verifier_outputs[vf.name] = txt

    # Also expose job.log / trial.log if present
    for extra in ([run_dir / "job.log"] + ([trial_dirs[0] / "trial.log"] if trial_dirs else [])):
        if extra.exists() and extra.is_file():
            rel = extra.relative_to(task_val_dir).as_posix()
            verifier_files.append(rel)

    return {
        "mode": mode,
        "status": "valid",
        "error": None,
        "run_dir": run_dir.as_posix(),
        "result_json_path": result_json_path.as_posix(),
        "reward_txt_path": reward_txt_path.as_posix() if reward_txt_path else None,
        "reward": reward,
        "n_errors": n_errors if n_errors is not None else 0,
        "started_at": result_data.get("started_at"),
        "finished_at": result_data.get("finished_at"),
        "cli_log_path": cli_log_path.as_posix() if cli_log_text is not None else None,
        "cli_log": cli_log_text,
        "verifier_files": verifier_files,
        "verifier_outputs": verifier_outputs,
    }


def resolve_harbor_validation(
    task_id: str,
    validation_root: Path = Path("artifacts/harbor_validation"),
) -> Dict[str, Any]:
    """Resolve both 'nop' and 'oracle' Harbor validation runs for task_id and verify rewards."""
    nop = resolve_harbor_mode(task_id, "nop", validation_root=validation_root)
    oracle = resolve_harbor_mode(task_id, "oracle", validation_root=validation_root)

    nop_ok = nop["status"] == "valid" and nop["reward"] == 0.0 and (nop["n_errors"] or 0) == 0
    oracle_ok = oracle["status"] == "valid" and oracle["reward"] == 1.0 and (oracle["n_errors"] or 0) == 0
    passed = nop_ok and oracle_ok

    failures: List[str] = []
    if nop["status"] != "valid":
        failures.append(f"nop: {nop['error']}")
    elif nop["reward"] != 0.0:
        failures.append(f"nop: expected reward 0.0, got {nop['reward']}")
    elif (nop["n_errors"] or 0) != 0:
        failures.append(f"nop: n_errors={nop['n_errors']}")

    if oracle["status"] != "valid":
        failures.append(f"oracle: {oracle['error']}")
    elif oracle["reward"] != 1.0:
        failures.append(f"oracle: expected reward 1.0, got {oracle['reward']}")
    elif (oracle["n_errors"] or 0) != 0:
        failures.append(f"oracle: n_errors={oracle['n_errors']}")

    return {
        "task_id": task_id,
        "nop": nop,
        "oracle": oracle,
        "passed": passed,
        "failures": failures,
    }
