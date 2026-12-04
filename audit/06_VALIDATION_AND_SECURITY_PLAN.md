# 06 — Validation & Security Test Plan

## A. Unit Tests

| Test Area | Purpose | Procedure | Expected Outcome | Evidence to Save | Pass/Fail Criteria |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Repo Ingestion (`ingestion.py`)** | Verify approved-repo check, `git rev-parse HEAD` 40-char SHA, and clean-tree check. | Test `RepositoryIngestor` on valid `pallets/click` clone, unapproved repo, and dirty working tree. | Valid clone accepted with 40-char SHA; unapproved/dirty repo rejected. | `pytest` unit test log. | 100% assertions pass. |
| **AST & Symbol Indexing (`ingestion.py`)** | Verify true `ast.parse` symbol extraction (replacing regex fallback). | Parse multi-line, decorated, and nested Click functions/classes. | Accurate function/class/method list without regex misses. | `pytest` unit test log. | All Click core symbols extracted accurately. |
| **TaskPlanner (`planner.py`)** | Verify Track 1 scope enforcement (no `fix_bug`, no `write_tests` alone) and determinism. | Run `TaskPlanner(seed=42).plan()` twice and with `seed=99`. | Only feature/behaviour-change tasks emitted; same seed deterministic. | Planner output JSON + `pytest` log. | 0 bug-fix tasks; 5 distinct targets. |
| **TaskSpec Validation (`specification.py`)** | Verify 7-rule validation catches empty fields, ambiguity, and ungrounded paths. | Run `TaskSpecValidator` on valid and malformed `TaskSpec`s. | Valid passes; invalid fails with specific `ValidationIssue` codes. | `pytest` log. | Zero false negatives on malformed specs. |
| **Patch & Test Generation** | Verify generated `git diff` applies cleanly and new tests fail before / pass after patch. | `git apply --check` on base commit; run `pytest` pre-patch and post-patch. | Patch applies cleanly; `fail_to_pass` fails pre-patch and passes post-patch. | `git apply` output + `pytest` logs. | Clean patch apply + `FAIL->PASS` transition. |
| **Mutation Diagnostics (`mutation.py`)** | Verify AST deduplication, bounded execution, and timeout handling. | Run `MutationRunner` on known-good and known-weak test suites. | Weak suite scores low; strong suite kills mutants; timeouts handled. | `MutationResult` JSON. | Weak < threshold; strong >= threshold. |
| **OracleShield (`oracleshield.py`)** | Verify anti-cheat detection without false positives on `click.testing.CliRunner` tests. | Run against injected cheats (monkeypatch, `assert True`, `except: pass`) and valid Click tests. | Cheats flagged; valid Click CLI assertions pass. | `CheckResult` JSON. | 0 false positives on valid Click tests; 100% cheat catch. |
| **Agent Probe (`agent_probe.py`)** | Verify real LLM agent mode vs. `naive_baseline` vs. `oracle_sanity`. | Run `naive_baseline` and real agent runner (if API key available) on sample task. | `naive_baseline` fails; real agent telemetry records actual tokens/calls. | `AgentProbeResult` JSON. | `naive_baseline` fails; no fabricated tokens when live. |
| **Harbor 0.25.x Exporter** | Verify directory structure (`instruction.md`, `task.toml`, `environment/`, `solution/`, `tests/`). | Export task and assert all required files, 40-char `base_commit`, and JSON schemas. | All 5 components present and valid. | Directory tree + schema check log. | 100% structural compliance. |

---

## B. Integration Tests

| Test | Purpose | Procedure | Expected Outcome | Evidence to Save | Pass/Fail Criteria |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Full Repo-to-Task Factory** | End-to-end generation from `pallets/click` clone to 5 Harbor packages. | Run factory CLI on `pallets/click` at pinned `base_commit` with `seed=42`. | 5 distinct Harbor task directories exported + Triad evidence JSONs. | Factory run log + 5 task dirs. | Exit code 0; 5 complete packages. |
| **Baseline Regression Execution** | Confirm `pallets/click` passes all existing tests at `base_commit`. | Run `pip install -e . && pytest` in clean clone. | All upstream Click tests pass. | `base_commit_pytest.log`. | 0 failures, 0 errors. |
| **5-Task Pairwise Distinctness** | Verify 5 tasks modify distinct behaviours/modules. | Compare patches, `fail_to_pass.json`, and `instruction.md` across all 5 tasks. | Non-overlapping patches and distinct behavioural rules. | `variation_report.json`. | 5 distinct subsystems/behaviours. |

---

## C. Harbor Validation Tests (Mandatory Competition Gate)

| Test | Purpose | Procedure | Expected Outcome | Evidence to Save | Pass/Fail Criteria |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Harbor NOP (All 5 Tasks)** | Verify unmodified repo fails new feature tests and passes regression tests. | `harbor run -p <task_dir> -a nop -k 1 -o <out_dir> --no-delete -y` for tasks 1–5. | Reward `0.0` for all 5 tasks; 0 regression failures; non-null reward. | Harbor output dirs + `reward.txt` + container logs. | All 5 tasks return `reward == 0.0` (not `null`). |
| **Harbor Oracle (All 5 Tasks)** | Verify reference patch passes all feature & regression tests in Docker. | `harbor run -p <task_dir> -a oracle -k 1 -o <out_dir> --no-delete -y` for tasks 1–5. | Reward `1.0` for all 5 tasks; 0 failures. | Harbor output dirs + `reward.txt` + container logs. | All 5 tasks return `reward == 1.0`. |
| **Harbor Repeatability** | Confirm deterministic Docker execution across repeated runs. | Re-run Harbor NOP and Oracle on tasks with identical inputs. | Identical `0.0` (NOP) and `1.0` (Oracle) rewards. | Comparison log of Run 1 vs Run 2. | 100% reward & test-count match. |

---

## D. Security Tests

| Test | Purpose | Procedure | Expected Outcome | Evidence to Save | Pass/Fail Criteria |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Path Traversal (`/api/repo/file`)** | Prevent arbitrary host file reads via API. | Request `/api/repo/file?repo_path=...&file_path=../../etc/passwd`. | HTTP 403 or 404; no file contents leaked. | `pytest` API security test log. | Access denied (403/404). |
| **URL Scheme Allow-List** | Reject `file://`, `ssh://`, `git://` in remote ingestion. | Call `_clone_repository("file:///etc")` and `"http://..."`. | `ValueError` raised before `git clone`. | `pytest` log. | Rejected immediately. |
| **ZIP Slip (If ZIP Added)** | Prevent `../` or symlink escape if ZIP ingestion is implemented. | Feed crafted ZIP with `../../evil.txt` entry. | Extraction aborted with `ValueError`; no files outside target dir. | `pytest` log. | Zero files written outside sandbox. |
| **Env Var / Credential Scrubbing** | Prevent API keys/tokens leaking into test/mutant subprocesses. | Set dummy `OPENAI_API_KEY=secret` and run `scrubbed_env()`. | Key absent in child process `os.environ`. | `pytest` log. | 0 sensitive keys in child env. |
| **Timeout & Process-Tree Kill** | Prevent runaway/infinite-loop mutants from hanging pipeline. | Run mutant containing `while True: pass` with `timeout=2`. | Subprocess killed; `timed_out=True` returned within ~2–3s. | `pytest` log. | Returns cleanly without orphan processes. |
| **No Network / Real Credentials in Task Tests** | Comply with Track 1 Security Scope (PDF p. 4). | Inspect generated `tests/` and run Harbor inside Docker with `--network=none` (or offline check). | Tests pass without external network calls or credentials. | Harbor offline/container test log. | 0 network dependencies in generated tests. |

---

## E. Quality Tests

| Test | Purpose | Procedure | Expected Outcome | Evidence to Save | Pass/Fail Criteria |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Feature Novelty Check** | Ensure generated features do not exist upstream at `base_commit`. | Check CLI flags, `ParamType`s, and method signatures on unmodified `pallets/click`. | New feature tests fail on `base_commit` (verified by Harbor NOP). | Harbor NOP logs (`reward=0.0`). | 100% of new feature tests fail on `base_commit`. |
| **Mutation Effectiveness & Equivalent Mutants** | Confirm feature tests detect broken implementations. | Run `MutationRunner` on the patch-modified `pallets/click` files. | High kill rate on modified lines; equivalent mutants tracked separately. | Mutation report JSON per task. | Mutation score >= threshold (e.g. `0.60+`). |
| **OracleShield Precision/Recall** | Verify anti-cheat checks catch synthetic bad tasks without rejecting valid Click tests. | Run `bench/redteam.py` + valid `pallets/click` feature test suites. | Redteam F1 remains high; valid Click tests pass OracleShield. | `redteam_report.json` + Click OracleShield log. | 0 false positives on the 5 Click tasks. |
| **Instruction Leak Audit** | Ensure `instruction.md` does not leak `fix.patch` or test assertions verbatim. | Run `_check_solution_leak` + manual/automated diff inspection on `instruction.md`. | `instruction.md` specifies behaviour without pasting solution code. | Leak check log. | `leak_check_ok == True` for all 5 tasks. |
