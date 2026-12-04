# Gate 1 — Environment, Approved Repository & Subprocess Reliability Report

**Date:** December 4, 2026  
**Gate:** Gate 1 (Environment Setup + Approved Repository Baseline + Subprocess Test Reliability Fix)  
**Status:** **COMPLETE — ALL ACCEPTANCE CRITERIA MET**

---

## 1. Dedicated Virtual Environment (`.venv`)

- **Problem:** Previously, `python` on `PATH` resolved to an external project's virtual environment (`C:\Users\Alence\OneDrive\Desktop\tracks1\emergency-response-system\my\Scripts\python.exe`).
- **Action:** Created a clean project-local `.venv` using the base Python 3.12.10 installation (`C:\Program Files\PyManager\python.exe -m venv .venv`).
- **Installed Packages:** `fastapi-0.165.1`, `uvicorn-0.55.0`, `pydantic-2.14.4`, `pytest-9.2.0`, `matplotlib-3.11.2`, `httpx-0.28.1`, `GitPython-3.2.1`, `harbor-0.25.0`, plus editable `click-8.5.1` (`repos/click`).
- **Verification:** `.\.venv\Scripts\python.exe --version` -> `Python 3.12.10`.

---

## 2. Docker Desktop & Linux Engine Verification

- **Diagnosis:** Initial `docker info` failed with `open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified`, and `wsl -l -v` showed `docker-desktop` in `Stopped` state. `docker desktop start` exited `0` without keeping `com.docker.backend` alive; launching `"C:\Program Files\Docker\Docker\Docker Desktop.exe"` directly brought up the Linux engine.
- **Verification Command:**
  ```powershell
  docker info --format "ServerVersion={{.ServerVersion}} OSType={{.OSType}} OperatingSystem={{.OperatingSystem}}"
  ```
- **Observed Output:**
  ```text
  ServerVersion=28.2.2 OSType=linux OperatingSystem=Docker Desktop
  ```

---

## 3. Harbor 0.25.x Installation & CLI Verification

- **Install Command:** `.\.venv\Scripts\python.exe -m pip install "harbor==0.25.*"`
- **Exact Installed Version:** `harbor-0.25.0`
- **Verification:**
  - `.\.venv\Scripts\harbor.exe --version` -> `0.25.0`
  - `.\.venv\Scripts\harbor.exe --help` -> Displays subcommands (`check`, `lint`, `analyze`, `init`, `run`, `exec`, `publish`, `upload`, `download`, `sync`, `view`, `adapter`).

---

## 4. Approved Repository Baseline (`pallets/click`)

- **Clone Command:** `git clone https://github.com/pallets/click.git repos\click`
- **Pinned Release Tag:** `8.5.1` (`git -C repos\click checkout 8.5.1`)
- **Full 40-Character Commit SHA:** `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (`Release version 8.5.1`)
- **Working Tree Cleanliness:** `git -C repos\click status --porcelain` -> empty (clean).
- **Official Install & Test Procedure:**
  ```powershell
  .\.venv\Scripts\python.exe -m pip install -e .\repos\click -q
  Push-Location .\repos\click
  ..\..\.venv\Scripts\python.exe -m pytest -q
  Pop-Location
  ```
- **Observed Click Test Result:**
  ```text
  2350 passed, 108 skipped, 31000 deselected, 1 xfailed in 22.07s
  ```
  *(0 failures, 0 errors; skipped/deselected reflect Click's standard platform & `pyproject.toml` markers on Windows.)*

---

## 5. Subprocess Test Reliability Fix (`test_b_m5.py`)

- **Reproduced Failure (Pre-Fix, External Venv):**
  - `python -m pytest mutationgate -q` -> `1 failed, 81 passed, 1 warning in 380.35s (0:06:20)`
  - Failing test: `mutationgate/test_b_m5.py::test_run_test_with_timeout_passing_and_failing` (`AssertionError: assert False is True` at `timeout=3`).
  - Standalone run passed in `4.99s` (~2.5s/subprocess), confirming a pytest plugin autoloading startup timeout race.
- **Root Fix (`mutationgate/sandbox.py`):**
  - Added `safe["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"` to `scrubbed_env()` (line 45).
  - No test assertions, timeouts, or skips were modified or weakened.
- **Post-Fix Verification in `.venv`:**
  - `.\.venv\Scripts\python.exe -m pytest mutationgate -q`
  - **Observed Result:** `82 passed in 167.27s (0:02:47)` (0 failures, 0 warnings; >2.2x faster).

---

## 6. Acceptance Criteria Summary

| Criterion | Status | Evidence |
| :--- | :--- | :--- |
| Dedicated `.venv` works | **PASS** | `.venv\Scripts\python.exe --version` -> `Python 3.12.10` |
| Docker Linux engine operational | **PASS** | `docker info` -> `ServerVersion=28.2.2 OSType=linux OperatingSystem=Docker Desktop` |
| Harbor 0.25.x installed & CLI works | **PASS** | `harbor.exe --version` -> `0.25.0`; `--help` lists all commands |
| Click pinned to real commit & clean | **PASS** | `repos/click` @ `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (`8.5.1`), clean tree |
| Original Click tests pass | **PASS** | `2350 passed, 108 skipped, 31000 deselected, 1 xfailed in 22.07s` |
| MutationGate 82 tests pass | **PASS** | `82 passed in 167.27s (0:02:47)` |
| No existing functionality broken | **PASS** | Only 1 line added in `mutationgate/sandbox.py` (`PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`) |
