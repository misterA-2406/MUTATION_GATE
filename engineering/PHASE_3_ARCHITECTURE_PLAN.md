# MutationGate Phase 3 — Architecture Plan (GitHub Generalization)

**Date:** December 5, 2026  
**Constraint:** Preserve the `pallets/click` `8.5.1` Track 1 workflow untouched while introducing a generalized, profile-driven pipeline.

---

## 1. Dual-Track Separation

1. **Track 1 Preserved (`click_track1`):**
   - `pallets/click` @ `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` continues using `TaskPlanner.plan_track1_features()` and `RepoTaskFactory._synthesize_click_blueprint()` without modification.
2. **Generalized Repo Pipeline (`general_repo`):**
   - Triggered for `fastapi/fastapi`, `pydantic/pydantic`, `colinhacks/zod` (experimental), and other explicitly profiled/allowlisted GitHub repositories.

---

## 2. RepoProfile & LanguageAdapter Interfaces

### A. `RepoProfile` (`mutationgate/profiles.py`, proposed)
Captures repository-specific build, layout, and Harbor metadata without hardcoding Click:
- `repo_id` (e.g. `"fastapi/fastapi"`), `language` (`"python"` | `"typescript"`), `source_root` (`"src"` | `"."`), `test_root` (`"tests"`), `base_image` (`"python:3.12-slim"` | `"node:20-slim"`), `install_cmd`, `test_cmd`, `license`, `max_clone_mb`.

### B. `LanguageAdapter` (`mutationgate/adapters/base.py`, proposed)
Three methods implemented per language:
1. `index_symbols(repo_path: Path, profile: RepoProfile) -> SymbolIndex`:
   - **PythonAdapter:** Reuses `ast.parse` from `RepositoryIngestor._extract_code_structure()` + maps import dependencies and existing `tests/test_*.py` files to target modules.
   - **TypeScriptAdapter (`zod` experiment):** Parses exported functions, classes, interfaces, and `*.test.ts` files (via lightweight Node/TypeScript compiler API or structured parser) and records `tsconfig.json` / `package.json` scripts.
2. `run_tests(work_repo: Path, test_targets: List[str], timeout: int) -> TestRunResult`:
   - **PythonAdapter:** Executes `python -m pytest ...` in `scrubbed_env(pythonpath=work_repo / profile.source_root)`.
   - **TypeScriptAdapter:** Executes `npx vitest run ...` (or `npm test -- ...`) in `scrubbed_env()` with `CI=true`.
3. `mutate_patch(work_repo: Path, git_patch: str, feature_test_paths: List[str], config: MutationConfig) -> MutationResult`:
   - **PythonAdapter:** Reuses `MutationRunner.run_repo_patch_mutation()` with `profile.source_root`.
   - **TypeScriptAdapter:** Mutates `+` lines in `*.ts` (`===` ↔ `!==`, `&&` ↔ `||`, `+` ↔ `-`, `return true` ↔ `return false`) and runs `vitest`.

---

## 3. Repository-Specific Task Generation (Without Click Blueprints)

Instead of hardcoded Click blueprints, general GitHub task generation uses **AST-Grounded Synthesis**:
1. **Target Selection (`TaskPlanner.plan_general_features`):**
   - Ranks non-test public classes/functions with existing regression test coverage (`tests/test_<module>.py`) so regression safety can actually be verified.
   - Extracts the target file's source excerpt, docstrings, function signatures, and related test file excerpt as **grounded context**.
2. **Patch & Feature Test Synthesis (`RepoGroundedGenerator`):**
   - **LLM-backed synthesis (when `MUTATIONGATE_LLM_API_KEY` is configured):** Prompts the model with the grounded file excerpt, target symbol signature, and repository conventions to emit a unified `git_patch` (or file edit), `instruction.md`, `feature_test_code`, and `regression_tests` list.
   - **Deterministic fallback / unconfigured state:** Explicitly returns `unavailable_requires_llm_or_profile` rather than fabricating fake passing tasks on arbitrary repositories.
3. **Mandatory Verification Harness (Reused from `RepoTaskFactory`):**
   - `check_upstream_novelty` → `git apply --check` → `untouched_feature_fails` (`FAIL`) → `untouched_regression_passes` (`PASS`) → `patched_feature_passes` (`PASS`) → `patched_regression_passes` (`PASS`) → `check_instruction_leak` → **Triad Quality Gate** (Mutation + OracleShield + AgentProbe) → **Parameterized Harbor Export**.

---

## 4. Harbor Exporter Generalization (`mutationgate/harbor_exporter.py`)

Parameterize `export_harbor_package(pkg, output_root, profile: RepoProfile)` so:
- `task.toml` uses `profile.repo_id`, `pkg.repo_version`, `pkg.base_commit`, and `profile.license`.
- `environment/Dockerfile` uses `profile.base_image`, `git clone https://github.com/{repo_id}.git /app && git checkout {base_commit}`, and `profile.install_cmd`.
- `tests/run_eval.py` (or `run_eval.mjs` for TS) invokes `profile.test_cmd` and writes `/logs/verifier/reward.txt` (`0.0`–`1.0`).
- When `profile` is omitted, defaults remain identical to the current Click `8.5.1` behavior.
