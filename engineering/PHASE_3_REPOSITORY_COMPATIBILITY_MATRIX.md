# MutationGate Phase 3 — Repository Compatibility Matrix

**Date:** December 5, 2026  
**Baseline:** `pallets/click` `8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`) — Preserved Untouched

---

## 1. Component Reusability Audit (Current Codebase)

| Component | File | Current Coupling | Reusability for Other GitHub Repos |
| :--- | :--- | :--- | :--- |
| **Git Clone & URL Guard** | `mutationgate/security.py`, `mutationgate/ingestion.py` | `APPROVED_REPO_PATH_PREFIXES` allows `click`, `zod`, `jsoncpp`; `max_size_mb=50` | **High** — Add repo profiles to allowlist; adjust shallow-clone size cap for larger repos |
| **AST Indexing** | `mutationgate/ingestion.py` (`_extract_code_structure`) | Python `ast.parse` on `*.py`; sets `language="python"` | **Python-only** — Reusable for `fastapi`, `pydantic`; requires TS parser for `zod` |
| **Track 1 Planner** | `mutationgate/planner.py` (`plan_track1_features`) | Hardcoded 5 Click blueprints (`types.py`, `core.py`, `decorators.py`) | **Low (Track 1)** / **High (`plan()`)** — Needs repo-grounded planner |
| **Task Generator** | `mutationgate/generators/repo_factory.py` | Dispatches only `_synthesize_click_blueprint(plan)`; assumes `src/` + `pytest` | **Harness Reusable / Synthesis Click-only** — Pre/post-patch `git diff` + `FAIL->PASS` harness is reusable |
| **Mutation Diagnostics** | `mutationgate/mutation.py` (`run_repo_patch_mutation`) | Mutates `+` lines in `*.py`, runs `pytest` with `PYTHONPATH=src` | **Python Reusable** (needs configurable `pythonpath` & test cmd); needs TS adapter for `zod` |
| **OracleShield** | `mutationgate/oracleshield.py` | Python `ast.parse` + Python regexes | **Python Reusable**; requires TS/JS adapter for `zod` |
| **AgentProbe** | `mutationgate/agent_probe.py` | Runs `pytest test_solution.py` in `TempDir`; `llm` mode writes `solution.py` | **Snippet-only** — Needs repo-patch mode for general GitHub tasks |
| **Harbor Exporter** | `mutationgate/harbor_exporter.py` | Hardcodes `version="8.5.1"`, `BSD-3-Clause`, `python:3.12-slim`, `pytest==9.2.0` | **Needs Parameterization** — Template per `RepoProfile` (deps, test cmd, Node vs Python) |
| **Harbor Artifact Resolver** | `mutationgate/harbor_artifacts.py` | Reads standard Harbor `result.json` + `verifier/reward.txt` | **Fully Reusable** across all repos and languages |
| **SQLite StateStore & UI** | `mutationgate/storage.py`, `api.py`, `workbench_ui.py` | Stores `task_id`, `base_commit`, `patch_sha256`, `payload_json` | **Fully Reusable** (UI labels need dynamic repo/version display) |

---

## 2. Target Repository Compatibility Matrix

| Repository | Language / Build | Repo Size & Layout | Current Support | Required Adaptation |
| :--- | :--- | :--- | :--- | :--- |
| **`pallets/click`** (`8.5.1`, `cf19179e`) | Python `>=3.10`, `flit_core` (`src/click/`, `tests/`, `pytest`) | Small (~6 MB shallow), pure Python | **Verified Baseline (5/5 Harbor + Triad)** | **Preserve untouched** |
| **`fastapi/fastapi`** | Python `>=3.8`, `pdm-backend` (`fastapi/`, `tests/`, `pytest`, `httpx`, `pydantic`, `starlette`) | Medium (~25–45 MB shallow; docs/translations large — use sparse or `max_size_mb=150`) | **Partial** (AST ingestion works; `PYTHONPATH` is repo root `.`, not `src/`; generator & Harbor Dockerfile fail) | `RepoProfile` (`source_root="."`, `install_cmd="pip install -e .[test]"`, `pytest` extra deps); repo-grounded Python task synthesis |
| **`pydantic/pydantic`** | Python + **Rust (`pydantic-core` binary wheel)**, `hatchling` (`pydantic/`, `tests/`, `pytest`) | Medium (~30–60 MB shallow); requires `pydantic-core` wheel (no Rust build needed if wheel installed) | **Partial** (AST ingestion works on `pydantic/*.py`; Harbor Dockerfile `pip install -e .` needs `pydantic-core` & `pytest` plugins) | `RepoProfile` (`source_root="."`, prebuilt `pydantic-core` wheel in Harbor Dockerfile, fast targeted `tests/test_*.py` selection) |
| **`colinhacks/zod`** | **TypeScript**, Node.js (`>=18`/`20`), `pnpm` / `npm`, `vitest` (`packages/` or `src/`, `package.json`, `tsconfig.json`) | Small (~10 MB shallow) | **Unsupported (Experiment)** — `ingestion.py` marks `*.ts` as `unsupported_files`; no TS AST, no `vitest` runner, no TS mutator | `TypeScriptAdapter` (TS symbol extractor via `tsc`/regex/tree-sitter, `vitest` runner, `node:20-slim` Harbor Dockerfile, TS line mutator) |

---

## 3. Explicitly Unsupported Repositories & Structures

MutationGate will **reject with an explicit reason** (never silently mis-index or fake support):
1. **Compiled / Native-Build-Required Repos** without prebuilt wheels (e.g., C/C++ CMake/Bazel, Rust Cargo crates, Go modules, Java/Maven/Gradle) — out of scope for Phase 3.
2. **Monorepos > 150 MB** or repositories exceeding file-count / clone-size caps without a configured `RepoProfile`.
3. **Repositories without an automated test suite** (`has_tests == False`) or relying on external databases/services (Postgres, Redis, cloud APIs) not mocked or containerized in `tests/`.
4. **Private / SSH-only Git URLs** or non-HTTPS schemes (blocked by `validate_remote_git_url`).
5. **Repositories with unpinned/floating branches** — every task must pin a 40-character `commit_sha`.
