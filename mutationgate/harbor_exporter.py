"""Harbor 0.25.x Task Package Exporter & Structural Validator (Gate 4).

Exports RepoTaskPackage instances into official Harbor 0.25.0 directory packages:
  <task_dir>/
  ├── instruction.md
  ├── task.toml
  ├── environment/Dockerfile
  ├── solution/
  │   ├── fix.patch
  │   └── solve.sh
  └── tests/
      ├── test.sh
      ├── run_eval.py
      ├── <feature_test_filename>
      ├── fail_to_pass.json
      └── pass_to_pass.json
"""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path
from typing import List, Optional, Tuple

from mutationgate.generators.repo_factory import RepoTaskPackage
from mutationgate.profiles import REPO_PROFILES, RepoProfile


def _extract_feature_nodeids(feature_test_filename: str, test_code: str) -> List[str]:
    tree = ast.parse(test_code)
    nodeids: List[str] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
            nodeids.append(f"tests/{feature_test_filename}::{node.name}")
    return nodeids


def export_harbor_package(
    pkg: RepoTaskPackage,
    output_root: Path,
    profile: Optional[RepoProfile] = None,
) -> Path:
    """Export a validated RepoTaskPackage to a Harbor 0.25.0 task directory."""
    if not re.fullmatch(r"[0-9a-f]{40}", pkg.base_commit):
        raise ValueError(f"Invalid 40-char base_commit: {pkg.base_commit!r}")
    if not pkg.preflight.passed:
        raise ValueError(f"Cannot export task '{pkg.task_id}': local pre-flight did not pass.")

    prof = profile or REPO_PROFILES.get(pkg.approved_repo_id) or REPO_PROFILES["pallets/click"]
    task_dir = output_root / pkg.task_id
    env_dir = task_dir / "environment"
    sol_dir = task_dir / "solution"
    tests_dir = task_dir / "tests"

    for d in (env_dir, sol_dir, tests_dir):
        d.mkdir(parents=True, exist_ok=True)

    # 1. instruction.md (only file visible to evaluated AI coding system)
    (task_dir / "instruction.md").write_text(pkg.instruction_md.rstrip() + "\n", encoding="utf-8", newline="\n")

    # 2. task.toml (Harbor 0.25.0 schema_version = "1.4")
    task_toml = (
        'schema_version = "1.4"\n\n'
        "[metadata]\n"
        f'task_id = "{pkg.task_id}"\n'
        f'repository = "{pkg.approved_repo_id}"\n'
        f'version = "{prof.default_version}"\n'
        f'base_commit = "{pkg.base_commit}"\n'
        f'license = "{prof.license}"\n\n'
        "[verifier]\n"
        "timeout_sec = 300.0\n\n"
        "[agent]\n"
        "timeout_sec = 300.0\n\n"
        "[environment]\n"
        "build_timeout_sec = 600.0\n"
    )
    (task_dir / "task.toml").write_text(task_toml, encoding="utf-8", newline="\n")

    # 3. environment/Dockerfile
    repo_url = f"https://github.com/{pkg.approved_repo_id}.git"
    if prof.language == "typescript":
        dockerfile = (
            f"FROM {prof.base_image}\n\n"
            "RUN apt-get update && apt-get install -y --no-install-recommends git \\\n"
            "    && rm -rf /var/lib/apt/lists/*\n\n"
            "WORKDIR /app\n\n"
            f"RUN git clone {repo_url} /app \\\n"
            f"    && git checkout {pkg.base_commit} \\\n"
            f"    && {prof.install_cmd}\n"
        )
    else:
        dockerfile = (
            f"FROM {prof.base_image}\n\n"
            "ENV PYTHONDONTWRITEBYTECODE=1 \\\n"
            "    PYTHONUNBUFFERED=1\n\n"
            "RUN apt-get update && apt-get install -y --no-install-recommends git \\\n"
            "    && rm -rf /var/lib/apt/lists/*\n\n"
            "WORKDIR /app\n\n"
            f"RUN git clone {repo_url} /app \\\n"
            f"    && git checkout {pkg.base_commit} \\\n"
            f"    && {prof.install_cmd}\n"
        )
    (env_dir / "Dockerfile").write_text(dockerfile, encoding="utf-8", newline="\n")

    # 4. solution/fix.patch & solution/solve.sh
    (sol_dir / "fix.patch").write_text(pkg.git_patch, encoding="utf-8", newline="\n")
    solve_sh = (
        "#!/bin/bash\n"
        "set -euo pipefail\n"
        "cd /app\n"
        "git apply /solution/fix.patch\n"
    )
    (sol_dir / "solve.sh").write_text(solve_sh, encoding="utf-8", newline="\n")

    # 5. tests/ (feature test, fail_to_pass.json, pass_to_pass.json, run_eval.py, test.sh)
    (tests_dir / pkg.feature_test_filename).write_text(
        pkg.feature_test_code.rstrip() + "\n", encoding="utf-8", newline="\n"
    )
    fail_to_pass = _extract_feature_nodeids(pkg.feature_test_filename, pkg.feature_test_code)
    (tests_dir / "fail_to_pass.json").write_text(
        json.dumps(fail_to_pass, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    (tests_dir / "pass_to_pass.json").write_text(
        json.dumps(pkg.regression_tests, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    run_eval_py = '''"""Harbor container evaluator for Track 1 Click tasks."""
import json
import pathlib
import shutil
import subprocess
import sys

APP_DIR = pathlib.Path("/app")
TESTS_DIR = pathlib.Path("/tests")
VERIFIER_DIR = pathlib.Path("/logs/verifier")
VERIFIER_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    pass_to_pass = json.loads((TESTS_DIR / "pass_to_pass.json").read_text(encoding="utf-8"))
    fail_to_pass = json.loads((TESTS_DIR / "fail_to_pass.json").read_text(encoding="utf-8"))

    # Copy feature test files into /app/tests/
    for tf in TESTS_DIR.glob("test_feature_*.py"):
        shutil.copy2(tf, APP_DIR / "tests" / tf.name)

    # 1. Run regression suite (pass_to_pass)
    reg_res = subprocess.run(
        [sys.executable, "-m", "pytest", *pass_to_pass, "-q"],
        cwd=APP_DIR,
        capture_output=True,
        text=True,
    )
    (VERIFIER_DIR / "regression.log").write_text(
        reg_res.stdout + "\\n" + reg_res.stderr, encoding="utf-8"
    )
    if reg_res.returncode != 0:
        (VERIFIER_DIR / "reward.txt").write_text("0.0\\n", encoding="utf-8")
        print(f"REGRESSION FAILED (rc={reg_res.returncode}); reward=0.0")
        return

    # 2. Run each feature test (fail_to_pass) individually to compute fractional reward
    passed = 0
    feat_logs = []
    for nodeid in fail_to_pass:
        r = subprocess.run(
            [sys.executable, "-m", "pytest", nodeid, "-q"],
            cwd=APP_DIR,
            capture_output=True,
            text=True,
        )
        feat_logs.append(f"=== {nodeid} (rc={r.returncode}) ===\\n{r.stdout}{r.stderr}")
        if r.returncode == 0:
            passed += 1

    (VERIFIER_DIR / "feature.log").write_text("\\n".join(feat_logs), encoding="utf-8")
    total = len(fail_to_pass)
    reward = 1.0 if (total > 0 and passed == total) else (passed / total if total > 0 else 0.0)
    (VERIFIER_DIR / "reward.txt").write_text(f"{reward:.4f}\\n", encoding="utf-8")
    print(f"FEATURE TESTS: {passed}/{total} passed; reward={reward:.4f}")


if __name__ == "__main__":
    main()
'''
    (tests_dir / "run_eval.py").write_text(run_eval_py, encoding="utf-8", newline="\n")

    test_sh = (
        "#!/bin/bash\n"
        "set -uo pipefail\n"
        "mkdir -p /logs/verifier\n"
        "python /tests/run_eval.py\n"
    )
    (tests_dir / "test.sh").write_text(test_sh, encoding="utf-8", newline="\n")

    return task_dir


def validate_harbor_package_structure(task_dir: Path) -> Tuple[bool, List[str]]:
    """Verify all required Harbor 0.25.x files and schemas exist in task_dir."""
    errors: List[str] = []
    required = [
        "instruction.md",
        "task.toml",
        "environment/Dockerfile",
        "solution/fix.patch",
        "solution/solve.sh",
        "tests/test.sh",
        "tests/run_eval.py",
        "tests/fail_to_pass.json",
        "tests/pass_to_pass.json",
    ]
    for rel in required:
        if not (task_dir / rel).is_file():
            errors.append(f"Missing required Harbor file: {rel}")

    if not list((task_dir / "tests").glob("test_feature_*.py")):
        errors.append("Missing feature test file (tests/test_feature_*.py)")

    for sh_rel in ("solution/solve.sh", "tests/test.sh"):
        p = task_dir / sh_rel
        if p.is_file() and b"\r\n" in p.read_bytes():
            errors.append(f"CRLF line endings found in {sh_rel} (must be LF)")

    return len(errors) == 0, errors
