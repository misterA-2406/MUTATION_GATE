"""Run Gate 7 security & compliance verification and archive artifacts/security/security_report.json."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from fastapi.testclient import TestClient

from mutationgate.api import app
from mutationgate.generators.repo_factory import RepoTaskFactory
from mutationgate.ingestion import RepositoryIngestor
from mutationgate.sandbox import run_sandboxed_command, scrubbed_env


def main() -> None:
    out_dir = Path("artifacts/security")
    out_dir.mkdir(parents=True, exist_ok=True)

    client = TestClient(app)
    checks = {}

    # 1. API path traversal guard on /api/track1/tasks/{task_id}
    r_trav = client.get("/api/track1/tasks/..evil")
    checks["api_task_path_traversal_blocked"] = r_trav.status_code == 400

    # 2. Non-HTTPS URL scheme rejection
    ing = RepositoryIngestor()
    url_rejected = False
    try:
        ing._clone_repository("file:///etc/passwd")
    except ValueError:
        url_rejected = True
    checks["non_https_git_url_rejected"] = url_rejected

    # 3. Credential scrubbing in child env
    os.environ["OPENAI_API_KEY"] = "sk-dummy-test-key"
    env = scrubbed_env()
    checks["credential_scrubbed_from_child_env"] = "OPENAI_API_KEY" not in env
    os.environ.pop("OPENAI_API_KEY", None)

    # 4. Timeout & process-tree cleanup
    t_res = run_sandboxed_command(
        [sys.executable, "-c", "import time; time.sleep(10)"],
        cwd=Path("."),
        timeout=1,
        env=env,
    )
    checks["subprocess_timeout_enforced"] = t_res.timed_out is True

    # 5. Instruction leak & network-free check across all 5 exported Click tasks
    leak_free = True
    network_free = True
    tasks_root = Path("artifacts/generated_tasks")
    for tdir in sorted([d for d in tasks_root.iterdir() if d.is_dir()]):
        inst = (tdir / "instruction.md").read_text(encoding="utf-8")
        patch = (tdir / "solution" / "fix.patch").read_text(encoding="utf-8")
        feat = next((tdir / "tests").glob("test_feature_*.py")).read_text(encoding="utf-8")
        if not RepoTaskFactory.check_instruction_leak(inst, patch, feat):
            leak_free = False
        if re.search(r"https?://|urllib\.request|requests\.|httpx\.|socket\.connect", feat):
            network_free = False
    checks["all_5_instructions_leak_free"] = leak_free
    checks["all_5_feature_tests_network_free"] = network_free

    report = {
        "all_passed": all(checks.values()),
        "checks": checks,
    }
    (out_dir / "security_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
