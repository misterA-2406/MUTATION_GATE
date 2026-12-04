# 12 — Technical Risks & Kill Criteria

## 1. High-Impact Technical Risks

| ID | Risk | Likelihood | Impact | Mitigation |
| :--- | :--- | :--- | :--- | :--- |
| **R-01** | **Harbor 0.25.x Installation or Windows Docker Issues** (`harbor==0.25.*` missing, Docker Desktop stopped) | High (Currently Blocked) | **Fatal** | Start Docker Desktop immediately; install `harbor==0.25.*` in a clean Python 3.12 env (or WSL2/Linux container if Harbor has Windows path quirks). |
| **R-02** | **LLM Patch Generation Instability** (generated `git diff` fails `git apply` or breaks existing Click tests) | High | **High** | Use full file context + `git diff` validation + automated retry loop against temp `pallets/click` clone; reject any patch failing `pass_to_pass` regression tests. |
| **R-03** | **Upstream Feature Duplication** (generated feature already exists in `pallets/click` at `base_commit`) | Medium | **Fatal** | Run automated upstream check + Harbor NOP (`reward == 0.0` proves new feature tests actually fail on `base_commit`). |
| **R-04** | **Harbor `null` Reward (Environmental Crash)** (Dockerfile build failure, missing `pytest` or `click` editable install, wrong `test.sh` exit/reward path) | Medium | **Fatal** | Test `environment/Dockerfile` build and `tests/test.sh` interactively in Docker before running `harbor run`. |
| **R-05** | **Regression Suite Runtime in Docker** (`pallets/click` full test suite runs slowly or hits Harbor timeout) | Low-Medium | **Medium** | Set appropriate timeout in `task.toml` and verify `pallets/click` `pytest` runtime inside the container. |
| **R-06** | **OracleShield False Positives on Valid Click Tests** (`assert result.exit_code == 2` flagged as hardcoded literal) | High | **Medium** | Calibrate `OracleShield` rules for `CliRunner` patterns before running the 5 Click tasks through Triad Gate. |

---

## 2. Explicit Kill / Stop-Work Criteria

Development on optional features (UI polish, extra charts, calibration tweaks) **MUST STOP** and pivot to remediation if any of the following occur:

1. **Docker / Harbor Blocker:** If `docker info` or `harbor==0.25.*` cannot run natively on Windows PowerShell, immediately pivot to running the Harbor validation & factory inside **WSL2 (Ubuntu)** where Docker and Harbor 0.25.x run natively.
2. **Harbor NOP != 0.0:** If any generated task returns `reward > 0.0` or `reward == null` under `harbor run -a nop`, the task is **invalid** (either feature already exists, tests are trivial, or container crashed). Do not proceed to UI/demo until fixed.
3. **Harbor Oracle != 1.0:** If any generated task returns `reward < 1.0` or `reward == null` under `harbor run -a oracle`, the reference patch or regression suite is broken. Do not include the task in submission.
4. **Submission Deadline Risk:** If automated LLM patch generation cannot reliably produce 5 passing tasks within time constraints, prioritize **Phase 0–4 compliance** (5 verified `pallets/click` Harbor packages + Triad evidence + repeatable CLI pipeline) over Phase 6 UI enhancements.
