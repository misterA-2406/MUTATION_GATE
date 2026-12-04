# Gate 2 — Real Task Factory Report

**Date:** December 4, 2026  
**Gate:** Gate 2 (Repository-Grounded Task Factory + Vertical Slice)  
**Target Repository:** `pallets/click` @ `8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)  
**Status:** **COMPLETE — ALL ACCEPTANCE CRITERIA MET**

---

## 1. Changes Implemented

1. **AST Repository Analysis & Track 1 Repo Validation (`mutationgate/ingestion.py`):**
   - Replaced regex extraction in `_extract_code_structure()` with Python `ast.parse()` extracting modules, classes (`bases`, `methods`, `lineno`, `end_lineno`, `docstring`), functions, and methods (`signature`, `is_async`, `class_name`, `lineno`, `docstring`).
   - Added explicit `syntax_errors` and `unsupported_files` tracking.
   - Added `APPROVED_TRACK1_REPOS` (`pallets/click`, `colinhacks/zod`, `open-source-parsers/jsoncpp`), `_identify_approved_repo()`, `is_clean_git` (`git status --porcelain`), and `RepositoryIngestor.validate_track1_repository()`.
2. **Track 1 Feature-Only Planner (`mutationgate/planner.py`):**
   - Added `TRACK1_FEATURE_TYPES` and `PROHIBITED_TRACK1_TYPES` (`{"fix_bug", "write_tests"}`).
   - Added `TaskPlanner.plan(..., track1_mode=True)` and `plan_track1_features()`, enforcing distinct `subsystem`, `public_interface`, `behavioral_requirement` (Jaccard similarity <= 0.65), `user_problem`, `acceptance_criteria`, `test_strategy`, and `differentiation_reason`.
   - Preserved existing `TaskPlanner.plan()` default behaviour for backward compatibility.
3. **Repository-Grounded Generator & Vertical Slice (`mutationgate/generators/repo_factory.py`):**
   - Built `RepoTaskFactory` operating on isolated temporary copies of `repos/click` (never modifying the canonical checkout).
   - Verifies upstream symbol novelty, unified `git diff` generation and `git apply --check` on `base_commit`, untouched `FAIL` on new feature tests, untouched `PASS` on selected Click regression tests, patched `PASS` on feature tests and regression tests, `instruction.md` leak check, and deterministic SHA-256 hashes.
4. **Gate 2 Test Suite (`mutationgate/test_gate2_factory.py`):**
   - Added 4 tests covering AST indexing + syntax-error handling, approved repo + commit validation, Track 1 feature-only planning, and the end-to-end `click.ByteSize` vertical slice.

---

## 2. Click 8.5.1 Candidate Investigation (Upstream Source Inspection)

Inspected `repos/click/src/click/*.py` and `repos/click/tests/` at `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`:

| Candidate | Upstream Check Result | Feasibility & Scope Assessment | Verdict |
| :--- | :--- | :--- | :--- |
| **1. `click.ByteSize` ParamType** | `ByteSize` / `ByteSizeParamType` **absent** (`0` matches in `src/click/*.py`) | Additive `ParamType` in `src/click/types.py` + re-export in `src/click/__init__.py`. Uses only `re` (allowed by `tests/test_imports.py`). | **VALID — Vertical Slice Proven** |
| **2. Mutually Exclusive Options (`conflicts_with`)** | `conflicts_with` / `mutually_exclusive` **absent** (`0` matches) | Extends `Option` & `Command.parse_args` in `src/click/core.py`. Must guard `ParameterSource.DEFAULT`. | **VALID (Gate 3 Candidate)** |
| **3. `Group.pre_invoke()` Lifecycle Hook** | `pre_invoke` **absent** (`0` matches; only `result_callback` exists) | Extends `Group` & `Group.invoke` in `src/click/core.py` prior to subcommand invocation. | **VALID (Gate 3 Candidate)** |
| **4. Structured JSON Help (`--help-json`)** | `to_info_dict()` **already exists** on `Context`/`Command`/`Group`/`Parameter`/`ParamType`, but **no CLI JSON help option** (`help_json` absent) | **Adjusted scope:** Cannot claim `to_info_dict` is new; must be scoped as an eager CLI `--help-json` option/formatter using lazy `import json` (required by `tests/test_imports.py`). | **VALID WITH RE-SCOPING (Gate 3 Candidate)** |
| **5. Config-File `default_map_file` Precedence** | `default_map_file` **absent** (`0` matches) | Extends `Context` in `src/click/core.py` with lazy `import json`/`tomllib` (required by `tests/test_imports.py`). | **VALID (Gate 3 Candidate)** |

---

## 3. Vertical Slice Verification (`track1_types_new_param_type_42` — `click.ByteSize`)

- **Approved Repo & Commit:** `pallets/click` @ `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (`is_clean_git=True`).
- **Novelty Check:** `ByteSize` and `ByteSizeParamType` confirmed absent from `src/click/`.
- **Patch Apply (`git apply --check`):** Passed on clean `base_commit`.
- **Untouched Repo:** `test_feature_bytesize.py` **FAILED**; regression suite (`tests/test_imports.py`, `tests/test_types/test_ParamType.py`, `tests/test_types/test_convert_type.py`, `tests/test_options.py`) **PASSED**.
- **Patched Repo:** `test_feature_bytesize.py` **PASSED**; regression suite **PASSED**.
- **Leak Check:** `instruction.md` passed solution/test leak check.
- **Determinism:** Two independent runs produced identical `content_hashes`.
- **Canonical Repo Cleanliness:** `git -C repos/click status --porcelain` remained empty.

---

## 4. Known Limitations
- Gate 2 implements the vertical slice for `new_param_type` (`click.ByteSize`); the remaining 4 Click feature generators will be wired in Gate 3.
- Local pre-flight runs inside isolated temp copies using `PYTHONPATH`, which is **not** a substitute for Gate 4 Harbor Docker NOP/Oracle validation.
