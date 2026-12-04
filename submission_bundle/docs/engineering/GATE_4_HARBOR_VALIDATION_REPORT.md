# Gate 4 — Harbor 0.25.0 Export & Docker NOP/Oracle Validation Report

**Date:** December 4, 2026  
**Harbor CLI Version:** `0.25.0` (`harbor==0.25.*`)  
**Docker Engine:** `28.2.2` (`OSType=linux`, `OperatingSystem=Docker Desktop`)  
**Packages Directory:** `artifacts/generated_tasks/`  
**Validation Archive:** `artifacts/harbor_validation/summary.json`  
**Status:** **COMPLETE — 5/5 NOP (`0.0`) & 5/5 ORACLE (`1.0`) VERIFIED IN DOCKER**

---

## 1. Harbor 0.25.0 Package Exporter (`mutationgate/harbor_exporter.py`)

Inspected `.venv/Lib/site-packages/harbor/` (`cli/template-task/`, `models/task/task.py`, `lint/task.py`) and implemented `export_harbor_package()` emitting:
- `instruction.md` (only file visible to evaluated AI coding system)
- `task.toml` (`schema_version = "1.4"`, `[metadata]` with `task_id`, `repository = "pallets/click"`, `version = "8.5.1"`, 40-char `base_commit = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"`, `license = "BSD-3-Clause"`)
- `environment/Dockerfile` (`python:3.12-slim`, `git clone`, `git checkout cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, `pip install --no-cache-dir -e . pytest==9.2.0`)
- `solution/fix.patch` + `solution/solve.sh` (LF line endings)
- `tests/test.sh` (LF line endings) + `tests/run_eval.py` + `tests/test_feature_*.py` + `tests/fail_to_pass.json` + `tests/pass_to_pass.json`

---

## 2. Mandatory Harbor Validation Results (Docker Containers)

Commands executed:
```powershell
harbor run -p artifacts\generated_tasks\<task_id> -a nop    -k 1 -o artifacts\harbor_validation\<task_id>\nop    --no-delete -y
harbor run -p artifacts\generated_tasks\<task_id> -a oracle -k 1 -o artifacts\harbor_validation\<task_id>\oracle --no-delete -y
```

| # | Task ID | NOP Reward | NOP Errors | Oracle Reward | Oracle Errors | Status |
| :-: | :--- | :-: | :-: | :-: | :-: | :-: |
| 1 | `track1_types_new_param_type_42` | `0.0` | `0` | `1.0` | `0` | **PASS** |
| 2 | `track1_core_cli_option_rule_143` | `0.0` | `0` | `1.0` | `0` | **PASS** |
| 3 | `track1_core_group_hook_244` | `0.0` | `0` | `1.0` | `0` | **PASS** |
| 4 | `track1_decorators_help_introspection_345` | `0.0` | `0` | `1.0` | `0` | **PASS** |
| 5 | `track1_core_context_lifecycle_446` | `0.0` | `0` | `1.0` | `0` | **PASS** |

*Incident Log:* Initial `nop` run for `track1_core_context_lifecycle_446` hit a transient Docker Hub DNS lookup failure (`dial tcp: lookup registry-1.docker.io: no such host`) returning `null` reward; re-running `harbor run ... -a nop` immediately resolved cleanly with `Reward: 0.0`, `Exceptions: 0` in `27s`.

---

## 3. Known Notes
- `harbor lint` passes dependency pinning (`pytest==9.2.0`) and flags `[shared-verifier]` informational/mode check because `shared` mode is intentionally used so `/tests/run_eval.py` evaluates the agent/oracle-modified `/app` working tree.
