# 11 — Final Architecture Recommendation

## 1. Current vs. Recommended Architecture

### Current Architecture (Toy / Single-File Pipeline)
- Ingests toy local Python folders (`sample_repos/`, `test_fixtures.py`) using regex.
- `TaskPlanner` schedules `fix_bug`, `refactor`, `write_tests`, `add_feature`.
- `TemplateGenerator` emits standalone `solution.py` snippets unrelated to the ingested repo.
- `QualityGate` validates `solution.py` in a temp dir and exports custom `harbor-task-v1` JSON.
- `AgentProbe` runs `solution.py` against `test_solution.py` in `template-only` mode.

### Recommended Architecture (Track 1 Compliant, Repo-Grounded Factory)
Keep the existing `mutationgate` package structure, Triad Gate, FastAPI backend, and sandbox utilities, while replacing the synthetic middle and non-compliant exporter with a **real `pallets/click` patch-and-Harbor pipeline**:

```text
[1. Approved Repo Checkout]
   pallets/click @ pinned 40-char base_commit (clean git tree, baseline pytest PASS)
       │
       ▼
[2. AST Repository Indexer] (mutationgate/ingestion.py)
   True ast.parse index of src/click/*.py + existing tests/ discovery + upstream novelty check
       │
       ▼
[3. Track 1 Feature Planner] (mutationgate/planner.py)
   Generates 5 distinct feature/behaviour-change TaskPlanItems (no fix_bug)
       │
       ▼
[4. Repo-Grounded Task & Patch Generator] (mutationgate/generators/)
   Produces: instruction.md, fix.patch (git diff), test_feature_<id>.py, fail_to_pass.json, pass_to_pass.json
   Verifies: git apply --check + FAIL->PASS on temp clone
       │
       ▼
[5. Tier 1: Triad Quality Gate] (mutationgate/quality_gate.py)
   ├─ Pre-Flight: FAIL->PASS + 3x flakiness + instruction leak check
   ├─ Signal 1 (Mutation Diagnostics): Mutate patched hunks in temp click clone
   ├─ Signal 2 (OracleShield): Anti-cheat AST checks calibrated for CliRunner tests
   └─ Signal 3 (Agent Probe): naive_baseline (must FAIL) + optional live LLM agent probe
       │
       ▼
[6. Harbor 0.25.x Package Exporter] (mutationgate/harbor_exporter.py)
   Emits: instruction.md, task.toml, environment/Dockerfile, solution/, tests/
       │
       ▼
[7. Tier 2: Mandatory Harbor 0.25.x Docker Validation]
   ├─ harbor run -p <task_dir> -a nop    -k 1 -o <out> --no-delete -y  (MUST = 0.0)
   └─ harbor run -p <task_dir> -a oracle -k 1 -o <out> --no-delete -y  (MUST = 1.0)
```

---

## 2. Component Disposition

| Component | Disposition | Rationale |
| :--- | :--- | :--- |
| `mutationgate/sandbox.py` | **Preserve** | Clean `scrubbed_env` and cross-platform process-tree timeout cleanup. |
| `mutationgate/quality_gate.py` (Decision Table & Pre-Flight) | **Preserve & Extend** | Sound deterministic decision table (`ACCEPTED`/`FLAGGED`/`REJECTED`) and SHA-256 evidence packaging. |
| `mutationgate/mutation.py` | **Refactor** | Extend `_run_mutant_subprocess` to apply mutants to patched files inside a temp `pallets/click` clone. |
| `mutationgate/oracleshield.py` | **Refactor** | Calibrate `check_hardcoded_expected_values` and `check_suspicious_behavior` for `click.testing.CliRunner` tests. |
| `mutationgate/ingestion.py` | **Refactor** | Replace regex with `ast.parse`; add approved-repo + clean-commit + baseline-pytest verification. |
| `mutationgate/planner.py` | **Refactor** | Enforce Track 1 feature-only task types (`no fix_bug`). |
| `mutationgate/generators/base.py` | **Refactor** | Replace synthetic `TemplateGenerator` outputs with repo-grounded `git diff` patch + test generation. |
| `mutationgate/agent_probe.py` | **Refactor** | Separate `oracle_sanity` from real LLM `AgentProbe`; do not report char-count estimates as real LLM tokens. |
| `harbor-task-v1` JSON Exporter (`to_harbor_task`) | **Replace / Deprecate** | Incompatible with Harbor 0.25.x; replace with `harbor_exporter.py` directory package exporter. |
| `sample_repos/` & `preset_calculator` | **Keep for Unit Tests Only** | Never use as Track 1 submission outputs; retain only for fast offline unit tests. |
| Unused legacy imports in `api.py` | **Remove** | Clean up unused `TaskSpecBuilder`, `ReferenceSolutionGenerator`, `TestFactory` imports. |

---

## 3. Reproducibility Strategy
- Pin `pallets/click` to a single 40-char `base_commit` SHA.
- Seed `TaskPlanner` and `MutationRunner` (`seed=42`).
- Pin `environment/Dockerfile` base image and `pip install -e .` dependencies.
- Archive SHA-256 hashes of `instruction.md`, `fix.patch`, `tests/`, and `task.toml` alongside Harbor run logs.
