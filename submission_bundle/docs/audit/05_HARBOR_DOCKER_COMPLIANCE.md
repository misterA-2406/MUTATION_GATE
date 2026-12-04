# 05 — Harbor 0.25.x & Docker Compliance Audit

## 1. Environment Verification Results

Executed on the local Windows workspace (`2026-12-04`):

| Tool / Requirement | Official Requirement | Observed Environment State | Status |
| :--- | :--- | :--- | :--- |
| **Harbor CLI** | `harbor==0.25.*` available on `PATH` | `harbor --version` failed (`CommandNotFoundException`); `python -m pip list` shows `harbor` is **not installed**. | **FAIL** |
| **Docker** | Docker must be running; builds task environments and runs all tests in containers | `Docker version 28.2.2, build e6534b4` is installed, **but Docker daemon is NOT running** (`open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified`). | **FAIL** |
| **Git** | Installed to clone target repos and generate patches | `git` is installed (`git status -sb` succeeded). | **PASS** |
| **Python** | Pipeline language | `Python 3.12.10` is installed. | **PASS** |

---

## 2. Task Package Structure: Current vs. Harbor 0.25.x Requirement

MutationGate currently exports a **custom single-file JSON** (`harbor-task-v1` in `mutationgate/quality_gate.py` lines 158–241, validated by `schemas/harbor_task_v1.schema.json`).

**This is NOT compatible with Harbor 0.25.x.**

| Component | Official Harbor 0.25.x Requirement (PDF pp. 2–3) | Current MutationGate Output | Status |
| :--- | :--- | :--- | :--- |
| **Package Format** | Directory per task containing 5 core components | Single JSON file (`harbor_task_<id>.json`) | **FAIL** |
| **`instruction.md`** | Complete requirement document; the **only** file visible to the evaluated AI coding system | Embedded as `"instruction"` string inside JSON | **FAIL** |
| **`solution/`** | Reference implementation provided as a code patch (e.g., `solve.sh` applying a `git diff` patch) | Full `solution.py` string in memory; not exported as a patch | **FAIL** |
| **`tests/`** | New feature tests, existing regression test list, test runner (`test.sh`), `tests/fail_to_pass.json`, `tests/pass_to_pass.json` | Single `test_solution.py` string in memory; no `fail_to_pass.json` or `pass_to_pass.json` | **FAIL** |
| **`environment/`** | `environment/Dockerfile` that builds the repository starting at the recorded `base_commit` | Only a root `Dockerfile` for MutationGate itself exists | **FAIL** |
| **`task.toml`** | Task metadata including repository details, full 40-char `base_commit`, and licensing | Does not exist | **FAIL** |

---

## 3. Mandatory Harbor Validation Matrix Audit

The official guide mandates two Harbor CLI passes per generated task inside Docker containers:

1. **Baseline (`nop`) Check:**
   ```bash
   harbor run -p <task_dir> -a nop -k 1 -o <out_dir> --no-delete -y
   ```
   - Expected: Repository untouched; new feature tests fail; existing regression tests pass; **reward = `0.0`**.
2. **Oracle (`oracle`) Check:**
   ```bash
   harbor run -p <task_dir> -a oracle -k 1 -o <out_dir> --no-delete -y
   ```
   - Expected: Reference patch applied; all feature tests pass; all existing regression tests pass; **reward = `1.0`**.

### Current Gap
- MutationGate's local `PreFlightResult` (`_run_preflight` in `mutationgate/quality_gate.py`) and `AgentProbe` (`mutationgate/agent_probe.py`) run `pytest` in a local `tempfile.TemporaryDirectory` using `subprocess.Popen`.
- **Subprocess execution is NOT equivalent to Harbor.** It does not build an `environment/Dockerfile`, does not checkout a 40-char `base_commit`, does not apply a `solution/` patch, does not run `tests/test.sh`, and does not compute Harbor rewards from `fail_to_pass.json` / `pass_to_pass.json`.
- **Zero Harbor runs have been executed** in this project to date.

---

## 4. Required Harbor 0.25.x Package Blueprint (for `pallets/click`)

To achieve compliance, MutationGate's exporter must emit a directory per task:

```text
<output_dir>/<task_id>/
├── instruction.md              # Clear feature specification (no solution/test leakage)
├── task.toml                   # Repo URL/name, 40-char base_commit, license (BSD-3-Clause for click), timeouts
├── environment/
│   └── Dockerfile              # Python 3.12, git, clone/copy pallets/click @ base_commit, pip install -e .
├── solution/
│   ├── fix.patch               # Clean git diff against base_commit
│   └── solve.sh                # Applies fix.patch (git apply)
└── tests/
    ├── test.sh                 # Harbor test runner: runs pytest on regression + new feature tests, writes reward.txt
    ├── test_feature_<id>.py    # New feature tests (FAIL on base_commit, PASS after fix.patch)
    ├── fail_to_pass.json       # List of new feature test nodeids
    └── pass_to_pass.json       # List of existing pallets/click regression test nodeids
```

**Note on `harbor==0.25.*` exact schema details:** Because `harbor==0.25.*` is not yet installed in this environment, exact `task.toml` table keys and `reward.txt` / `ctrf.json` paths must be verified against the installed `harbor==0.25.*` CLI (`harbor tasks check` / `harbor run`) immediately after installation in Phase 0.
