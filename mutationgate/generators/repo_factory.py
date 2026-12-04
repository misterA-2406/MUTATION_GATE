"""Repository-grounded Track 1 feature task & patch generator (Gate 2).

Operates exclusively on isolated temporary copies of an approved, pinned,
clean repository (e.g., pallets/click @ cf19179e8e2fd54c601378cec9e0d21bb12b6fb1).
Never modifies the canonical repository checkout.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from mutationgate.ingestion import RepoMetadata, RepositoryIngestor
from mutationgate.planner import PROHIBITED_TRACK1_TYPES, TaskPlanItem
from mutationgate.sandbox import run_sandboxed_command, scrubbed_env
from mutationgate.specification import TaskSpec


@dataclass
class RepoPreflightReport:
    """Local pre-flight verification results on an isolated repository copy."""
    novelty_ok: bool
    patch_applies_ok: bool
    untouched_feature_fails: bool
    untouched_regression_passes: bool
    patched_feature_passes: bool
    patched_regression_passes: bool
    leak_check_ok: bool
    passed: bool
    details: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)


@dataclass
class RepoTaskPackage:
    """Complete repository-grounded task artifact ready for Triad / Harbor export."""
    task_id: str
    spec: TaskSpec
    instruction_md: str
    git_patch: str
    feature_test_filename: str
    feature_test_code: str
    regression_tests: List[str]
    changed_files: List[str]
    base_commit: str
    approved_repo_id: str
    preflight: RepoPreflightReport
    content_hashes: Dict[str, str] = field(default_factory=dict)
    generation_metadata: Dict[str, Any] = field(default_factory=dict)

    def compute_hashes(self) -> Dict[str, str]:
        self.content_hashes = {
            "instruction_sha256": hashlib.sha256(self.instruction_md.encode("utf-8")).hexdigest(),
            "patch_sha256": hashlib.sha256(self.git_patch.encode("utf-8")).hexdigest(),
            "feature_test_sha256": hashlib.sha256(self.feature_test_code.encode("utf-8")).hexdigest(),
            "regression_list_sha256": hashlib.sha256(
                json.dumps(self.regression_tests, sort_keys=True).encode("utf-8")
            ).hexdigest(),
        }
        return self.content_hashes


class RepoTaskFactory:
    """Generates and locally pre-validates repository-grounded feature tasks."""

    def __init__(self, max_retries: int = 2, test_timeout: int = 60):
        self.max_retries = max_retries
        self.test_timeout = test_timeout

    @staticmethod
    def check_upstream_novelty(repo_path: Path, forbidden_symbols: List[str]) -> Tuple[bool, List[str]]:
        """Verify that proposed new public symbols do not already exist in src/."""
        src_root = repo_path / "src"
        search_root = src_root if src_root.exists() else repo_path
        hits: List[str] = []
        for py_file in search_root.rglob("*.py"):
            if ".git" in py_file.parts:
                continue
            text = py_file.read_text(encoding="utf-8", errors="ignore")
            for sym in forbidden_symbols:
                if re.search(rf"\b{re.escape(sym)}\b", text):
                    hits.append(f"{sym} already present in {py_file.relative_to(repo_path)}")
        return len(hits) == 0, hits

    @staticmethod
    def check_instruction_leak(instruction_md: str, git_patch: str, feature_test_code: str) -> bool:
        """Verify instruction.md does not leak patch hunks or test code verbatim."""
        inst_norm = re.sub(r"\s+", " ", instruction_md.strip())
        added_lines = [
            ln[1:].strip()
            for ln in git_patch.splitlines()
            if ln.startswith("+") and not ln.startswith("+++") and len(ln[1:].strip()) >= 20
        ]
        for line in added_lines:
            norm_line = re.sub(r"\s+", " ", line)
            if norm_line in inst_norm:
                return False
        test_norm = re.sub(r"\s+", " ", feature_test_code.strip())
        if len(test_norm) >= 40 and test_norm in inst_norm:
            return False
        return True

    def generate_task(
        self,
        plan: TaskPlanItem,
        repo_meta: RepoMetadata,
        expected_base_commit: Optional[str] = None,
    ) -> RepoTaskPackage:
        """Generate and pre-flight-validate one repository-grounded Track 1 feature task."""
        if plan.task_type in PROHIBITED_TRACK1_TYPES:
            raise ValueError(f"Task type '{plan.task_type}' is prohibited in Track 1 mode.")

        ok_repo, repo_errs = RepositoryIngestor.validate_track1_repository(
            repo_meta, expected_base_commit=expected_base_commit
        )
        if not ok_repo:
            raise ValueError(f"Repository validation failed: {'; '.join(repo_errs)}")

        assert repo_meta.commit_sha is not None
        assert repo_meta.approved_repo_id is not None

        last_error: Optional[str] = None
        for attempt in range(1, self.max_retries + 1):
            try:
                pkg = self._build_and_validate_once(plan, repo_meta, attempt)
                if pkg.preflight.passed:
                    return pkg
                last_error = "; ".join(pkg.preflight.errors)
            except Exception as exc:
                last_error = str(exc)

        raise RuntimeError(
            f"Failed to generate valid repository-grounded task '{plan.plan_id}' "
            f"after {self.max_retries} attempt(s): {last_error}"
        )

    def _build_and_validate_once(
        self,
        plan: TaskPlanItem,
        repo_meta: RepoMetadata,
        attempt: int,
    ) -> RepoTaskPackage:
        repo_src = Path(repo_meta.path).resolve()
        blueprint = self._synthesize_click_blueprint(plan)

        novelty_ok, novelty_hits = self.check_upstream_novelty(repo_src, blueprint["novel_symbols"])

        with tempfile.TemporaryDirectory(prefix="mg_repo_work_") as tmpdir:
            work_repo = Path(tmpdir) / "repo"
            shutil.copytree(
                repo_src,
                work_repo,
                ignore=shutil.ignore_patterns(".pytest_cache", "__pycache__", "*.pyc"),
            )

            # Apply candidate changes in isolated copy to produce exact unified git diff
            for rel_path, new_content in blueprint["modified_files"](work_repo).items():
                target = work_repo / rel_path
                target.write_text(new_content, encoding="utf-8")

            diff_res = subprocess.run(
                ["git", "-C", str(work_repo), "diff", "--no-color"],
                capture_output=True,
                text=True,
                timeout=15,
            )
            if diff_res.returncode != 0 or not diff_res.stdout.strip():
                raise RuntimeError(f"Failed to produce non-empty git diff: {diff_res.stderr}")
            git_patch = diff_res.stdout

            # Reset isolated copy back to exact base_commit before pre-flight checks
            subprocess.run(
                ["git", "-C", str(work_repo), "checkout", "--", "."],
                capture_output=True,
                text=True,
                check=True,
                timeout=15,
            )

            patch_file = Path(tmpdir) / "fix.patch"
            patch_file.write_text(git_patch, encoding="utf-8", newline="\n")

            apply_check = subprocess.run(
                ["git", "-C", str(work_repo), "apply", "--check", str(patch_file)],
                capture_output=True,
                text=True,
                timeout=15,
            )
            patch_applies_ok = apply_check.returncode == 0

            # Write feature test in isolated temp test path (outside git tracked files)
            feat_test_path = work_repo / "tests" / blueprint["feature_test_filename"]
            feat_test_path.write_text(blueprint["feature_test_code"], encoding="utf-8")

            src_pythonpath = work_repo / "src"
            env = scrubbed_env(pythonpath=src_pythonpath)

            # 1. Untouched repo: feature tests MUST FAIL
            untouched_feat = run_sandboxed_command(
                [sys.executable, "-m", "pytest", str(feat_test_path), "-q"],
                cwd=work_repo,
                timeout=self.test_timeout,
                env=env,
                cpu_limit_s=self.test_timeout + 5,
            )
            untouched_feature_fails = (not untouched_feat.timed_out) and (untouched_feat.returncode != 0)

            # 2. Untouched repo: selected regression tests MUST PASS
            reg_paths = [str(work_repo / r) for r in blueprint["regression_tests"]]
            untouched_reg = run_sandboxed_command(
                [sys.executable, "-m", "pytest", *reg_paths, "-q"],
                cwd=work_repo,
                timeout=self.test_timeout,
                env=env,
                cpu_limit_s=self.test_timeout + 5,
            )
            untouched_regression_passes = (not untouched_reg.timed_out) and (untouched_reg.returncode == 0)

            # 3. Apply patch & re-test
            subprocess.run(
                ["git", "-C", str(work_repo), "apply", str(patch_file)],
                capture_output=True,
                text=True,
                check=True,
                timeout=15,
            )

            patched_feat = run_sandboxed_command(
                [sys.executable, "-m", "pytest", str(feat_test_path), "-q"],
                cwd=work_repo,
                timeout=self.test_timeout,
                env=env,
                cpu_limit_s=self.test_timeout + 5,
            )
            patched_feature_passes = (not patched_feat.timed_out) and (patched_feat.returncode == 0)

            patched_reg = run_sandboxed_command(
                [sys.executable, "-m", "pytest", *reg_paths, "-q"],
                cwd=work_repo,
                timeout=self.test_timeout,
                env=env,
                cpu_limit_s=self.test_timeout + 5,
            )
            patched_regression_passes = (not patched_reg.timed_out) and (patched_reg.returncode == 0)

        leak_check_ok = self.check_instruction_leak(
            blueprint["instruction_md"], git_patch, blueprint["feature_test_code"]
        )

        errors: List[str] = []
        if not novelty_ok:
            errors.append(f"Novelty check failed: {'; '.join(novelty_hits)}")
        if not patch_applies_ok:
            errors.append("git apply --check failed on base_commit")
        if not untouched_feature_fails:
            errors.append("Feature tests did not fail on untouched base_commit")
        if not untouched_regression_passes:
            errors.append(f"Regression tests failed on untouched base_commit: {untouched_reg.stdout[-300:]}")
        if not patched_feature_passes:
            errors.append(f"Feature tests failed after patch: {patched_feat.stdout[-300:]}")
        if not patched_regression_passes:
            errors.append(f"Regression tests failed after patch: {patched_reg.stdout[-300:]}")
        if not leak_check_ok:
            errors.append("Instruction leaked reference patch or test code")

        preflight = RepoPreflightReport(
            novelty_ok=novelty_ok,
            patch_applies_ok=patch_applies_ok,
            untouched_feature_fails=untouched_feature_fails,
            untouched_regression_passes=untouched_regression_passes,
            patched_feature_passes=patched_feature_passes,
            patched_regression_passes=patched_regression_passes,
            leak_check_ok=leak_check_ok,
            passed=len(errors) == 0,
            details={
                "untouched_feature_rc": untouched_feat.returncode,
                "untouched_regression_rc": untouched_reg.returncode,
                "patched_feature_rc": patched_feat.returncode,
                "patched_regression_rc": patched_reg.returncode,
                "attempt": attempt,
            },
            errors=errors,
        )

        spec = TaskSpec(
            task_id=plan.plan_id,
            title=blueprint["title"],
            repository_context=f"Repo: {repo_meta.approved_repo_id}\nBase Commit: {repo_meta.commit_sha}",
            repository_path=repo_meta.path,
            repository_name=repo_meta.name,
            problem_description=blueprint["instruction_md"],
            existing_behavior=blueprint["existing_behavior"],
            expected_behavior=plan.behavioral_requirement,
            requirements=blueprint["requirements"],
            acceptance_criteria=plan.acceptance_criteria,
            files_likely_involved=blueprint["changed_files"],
            functions_likely_involved=[plan.target_symbol],
            task_type=plan.task_type,
            complexity_estimate=plan.difficulty,
            metadata={
                "approved_repo_id": repo_meta.approved_repo_id,
                "base_commit": repo_meta.commit_sha,
                "subsystem": plan.subsystem,
                "public_interface": plan.public_interface,
                "differentiation_reason": plan.differentiation_reason,
                "seed": plan.seed,
            },
        )

        pkg = RepoTaskPackage(
            task_id=plan.plan_id,
            spec=spec,
            instruction_md=blueprint["instruction_md"],
            git_patch=git_patch,
            feature_test_filename=blueprint["feature_test_filename"],
            feature_test_code=blueprint["feature_test_code"],
            regression_tests=blueprint["regression_tests"],
            changed_files=blueprint["changed_files"],
            base_commit=repo_meta.commit_sha,
            approved_repo_id=repo_meta.approved_repo_id,
            preflight=preflight,
            generation_metadata={
                "attempt": attempt,
                "seed": plan.seed,
                "task_type": plan.task_type,
                "subsystem": plan.subsystem,
                "public_interface": plan.public_interface,
            },
        )
        pkg.compute_hashes()
        return pkg

    @staticmethod
    def _synthesize_click_blueprint(plan: TaskPlanItem) -> Dict[str, Any]:
        """Synthesize repo-grounded Click changes for supported Track 1 feature types."""
        if plan.task_type == "new_param_type":
            return _click_bytesize_blueprint()
        if plan.task_type == "cli_option_rule":
            return _click_conflicts_with_blueprint()
        if plan.task_type == "group_hook":
            return _click_pre_invoke_blueprint()
        if plan.task_type == "help_introspection":
            return _click_help_json_blueprint()
        if plan.task_type == "context_lifecycle":
            return _click_default_map_file_blueprint()
        raise NotImplementedError(
            f"Unsupported Track 1 task_type '{plan.task_type}'."
        )


def _click_bytesize_blueprint() -> Dict[str, Any]:
    """Verified Click 8.5.1 feature: human-readable ByteSize ParamType."""
    title = "Add click.ByteSize parameter type for human-readable byte sizes"
    instruction_md = """# Feature Request: Add `click.ByteSize` Parameter Type

## Problem
Click provides built-in `ParamType` classes for integers, floats, ranges, dates, UUIDs, and paths, but lacks a built-in parameter type for parsing human-readable byte sizes (such as `"10MB"`, `"1.5GiB"`, or `"512B"`).

## Requirements
1. Implement `ByteSize(ParamType)` in `click.types` with `name = "bytesize"` and re-export `ByteSize` in `click.__init__`.
2. `ByteSize` must support instantiation as `click.ByteSize()` (matching `click.IntRange()` / `click.DateTime()` style).
3. `ByteSize.convert(value, param, ctx)` must:
   - Accept non-negative `int` values (excluding `bool`) and return them unchanged.
   - Reject `bool` values and negative numbers with `self.fail(...)`.
   - Parse string values (case-insensitive, allowing optional whitespace between the number and unit) supporting:
     - Plain byte integers or `"B"` (e.g., `"512"`, `"512B"`).
     - SI decimal units (`KB` = 1000, `MB` = 1000**2, `GB` = 1000**3, `TB` = 1000**4, `PB` = 1000**5).
     - IEC binary units (`KiB` = 1024, `MiB` = 1024**2, `GiB` = 1024**3, `TiB` = 1024**4, `PiB` = 1024**5).
   - Support decimal numbers with units (e.g., `"1.5KiB"` -> `1536`, `"2.5KB"` -> `2500`), returning an `int`.
   - Raise `BadParameter` via `self.fail(...)` on empty strings, unknown units, negative values, or malformed inputs.
"""
    bytesize_impl = '''

class ByteSize(ParamType):
    """Parse human-readable byte size strings (SI and IEC units) into integer bytes."""

    name = "bytesize"

    _UNITS: t.ClassVar[dict[str, int]] = {
        "b": 1,
        "kb": 1000,
        "mb": 1000**2,
        "gb": 1000**3,
        "tb": 1000**4,
        "pb": 1000**5,
        "kib": 1024,
        "mib": 1024**2,
        "gib": 1024**3,
        "tib": 1024**4,
        "pib": 1024**5,
    }
    _PATTERN: t.ClassVar[re.Pattern[str]] = re.compile(
        r"^\\s*([+-]?(?:\\d+(?:\\.\\d+)?|\\.\\d+))\\s*([a-zA-Z]*)\\s*$"
    )

    def convert(
        self, value: t.Any, param: Parameter | None, ctx: Context | None
    ) -> int:
        if isinstance(value, bool):
            self.fail(f"{value!r} is not a valid byte size.", param=param, ctx=ctx)

        if isinstance(value, int):
            if value < 0:
                self.fail("Byte size must be non-negative.", param=param, ctx=ctx)
            return value

        if not isinstance(value, str) or not value.strip():
            self.fail(f"{value!r} is not a valid byte size.", param=param, ctx=ctx)

        match = self._PATTERN.match(value)
        if match is None:
            self.fail(f"{value!r} is not a valid byte size.", param=param, ctx=ctx)

        num_str, unit_str = match.groups()
        num = float(num_str)
        if num < 0:
            self.fail("Byte size must be non-negative.", param=param, ctx=ctx)

        unit_key = (unit_str or "b").lower()
        multiplier = self._UNITS.get(unit_key)
        if multiplier is None:
            self.fail(f"Unknown byte size unit {unit_str!r}.", param=param, ctx=ctx)

        if "." not in num_str:
            return int(num_str) * multiplier
        return int(num * multiplier)
'''

    def _apply_files(work_repo: Path) -> Dict[str, str]:
        types_rel = "src/click/types.py"
        init_rel = "src/click/__init__.py"

        types_src = (work_repo / types_rel).read_text(encoding="utf-8")
        marker = "\n\ndef _guess_type("
        if marker not in types_src:
            raise RuntimeError("Anchor '_guess_type' not found in src/click/types.py")
        if "import re" not in types_src[:1500]:
            types_src = types_src.replace("import os\n", "import os\nimport re\n", 1)
        new_types_src = types_src.replace(marker, bytesize_impl + marker, 1)

        init_src = (work_repo / init_rel).read_text(encoding="utf-8")
        init_anchor = "from .types import BOOL as BOOL\n"
        if init_anchor not in init_src:
            raise RuntimeError("Anchor 'from .types import BOOL' not found in src/click/__init__.py")
        new_init_src = init_src.replace(
            init_anchor,
            init_anchor + "from .types import ByteSize as ByteSize\n",
            1,
        )
        return {types_rel: new_types_src, init_rel: new_init_src}

    feature_test_code = '''import pytest
import click
from click.testing import CliRunner


def test_bytesize_si_and_iec_units():
    bs = click.ByteSize()
    assert bs.name == "bytesize"
    assert bs.convert("512", None, None) == 512
    assert bs.convert("512B", None, None) == 512
    assert bs.convert("2KB", None, None) == 2000
    assert bs.convert("2KiB", None, None) == 2048
    assert bs.convert("1.5MiB", None, None) == int(1.5 * 1024 * 1024)
    assert bs.convert(" 3 gb ", None, None) == 3 * 1000**3
    assert bs.convert(4096, None, None) == 4096


def test_bytesize_invalid_inputs():
    bs = click.ByteSize()
    for bad in ("", "   ", "-5MB", "10XB", "abc", True):
        with pytest.raises(click.BadParameter):
            bs.convert(bad, None, None)


def test_bytesize_cli_option():
    @click.command()
    @click.option("--limit", type=click.ByteSize(), required=True)
    def cmd(limit):
        click.echo(f"limit={limit}")

    runner = CliRunner()
    ok = runner.invoke(cmd, ["--limit", "2MiB"])
    assert ok.exit_code == 0
    assert ok.output.strip() == f"limit={2 * 1024 * 1024}"

    bad = runner.invoke(cmd, ["--limit", "99ZZ"])
    assert bad.exit_code == 2
'''

    return {
        "title": title,
        "instruction_md": instruction_md,
        "existing_behavior": "Click types.py does not define ByteSize or ByteSizeParamType.",
        "requirements": [
            "Implement ByteSize(ParamType) in click.types and export click.ByteSize",
            "Support SI (KB..PB) and IEC (KiB..PiB) units case-insensitively",
            "Raise BadParameter on negative, bool, empty, or unknown-unit inputs",
        ],
        "novel_symbols": ["ByteSize", "ByteSizeParamType"],
        "changed_files": ["src/click/types.py", "src/click/__init__.py"],
        "modified_files": _apply_files,
        "feature_test_filename": "test_feature_bytesize.py",
        "feature_test_code": feature_test_code,
        "regression_tests": [
            "tests/test_imports.py",
            "tests/test_types/test_ParamType.py",
            "tests/test_types/test_convert_type.py",
            "tests/test_options.py",
        ],
    }


def _click_conflicts_with_blueprint() -> Dict[str, Any]:
    """Verified Click 8.5.1 feature: mutually exclusive options via Option(conflicts_with=...)."""
    title = "Add mutually exclusive option support via Option(conflicts_with=...)"
    instruction_md = """# Feature Request: Mutually Exclusive CLI Options (`conflicts_with`)

## Problem
Click options currently have no built-in declarative mechanism to mark two or more options as mutually exclusive. Developers must write manual validation inside command callbacks.

## Requirements
1. Add an optional `conflicts_with: Sequence[str] | None = None` parameter to `click.Option` (and `@click.option(..., conflicts_with=...)` via `**attrs`).
2. Store normalized conflicting option parameter names on `Option.conflicts_with` (a tuple of strings, empty tuple by default).
3. During `Command.parse_args(ctx, args)`, after all parameters have been processed:
   - Check each `Option` that declares `conflicts_with`.
   - Consider an option active if its `ParameterSource` in `ctx` is neither `None` nor `ParameterSource.DEFAULT`.
   - If both an option and any option named in its `conflicts_with` are active, raise `UsageError` (via `ctx.fail(...)` or `raise UsageError(..., ctx=ctx)`) naming both conflicting options.
4. Default values (`ParameterSource.DEFAULT`) must not trigger false conflicts when only one option is explicitly supplied.
"""

    def _apply_files(work_repo: Path) -> Dict[str, str]:
        core_rel = "src/click/core.py"
        src = (work_repo / core_rel).read_text(encoding="utf-8")

        init_sig_anchor = "        deprecated: bool | str = False,\n        **attrs: t.Any,\n"
        if init_sig_anchor not in src:
            raise RuntimeError("Option.__init__ signature anchor not found")
        src = src.replace(
            init_sig_anchor,
            "        deprecated: bool | str = False,\n        conflicts_with: cabc.Sequence[str] | None = None,\n        **attrs: t.Any,\n",
            1,
        )

        attr_anchor = "        self.show_envvar = show_envvar\n"
        if attr_anchor not in src:
            raise RuntimeError("Option.show_envvar anchor not found")
        src = src.replace(
            attr_anchor,
            attr_anchor + "        self.conflicts_with: tuple[str, ...] = tuple(conflicts_with) if conflicts_with else ()\n",
            1,
        )

        parse_anchor = "        for name, value in ctx.params.items():\n            if value is UNSET:\n                ctx.params[name] = None\n"
        if parse_anchor not in src:
            raise RuntimeError("Command.parse_args UNSET anchor not found")
        conflict_check = (
            "\n        params_by_name = {p.name: p for p in self.get_params(ctx) if p.name}\n"
            "        for p in params_by_name.values():\n"
            "            if not isinstance(p, Option) or not p.conflicts_with:\n"
            "                continue\n"
            "            src_a = ctx.get_parameter_source(p.name) if p.name else None\n"
            "            if src_a in (None, ParameterSource.DEFAULT):\n"
            "                continue\n"
            "            for other_name in p.conflicts_with:\n"
            "                other_p = params_by_name.get(other_name)\n"
            "                src_b = ctx.get_parameter_source(other_name)\n"
            "                if other_p is not None and src_b not in (None, ParameterSource.DEFAULT):\n"
            "                    label_a = p.opts[0] if p.opts else p.name\n"
            "                    label_b = other_p.opts[0] if other_p.opts else other_name\n"
            "                    raise UsageError(f\"Illegal usage: {label_a} cannot be used together with {label_b}.\", ctx=ctx)\n"
        )
        src = src.replace(parse_anchor, parse_anchor + conflict_check, 1)
        return {core_rel: src}

    feature_test_code = '''import click
from click.testing import CliRunner


def test_conflicts_with_allows_single_and_defaults():
    @click.command()
    @click.option("--json", "as_json", is_flag=True, conflicts_with=["as_yaml"])
    @click.option("--yaml", "as_yaml", is_flag=True, conflicts_with=["as_json"])
    @click.option("--mode", default="fast", conflicts_with=["as_json"])
    def export(as_json, as_yaml, mode):
        click.echo(f"json={as_json} yaml={as_yaml} mode={mode}")

    runner = CliRunner()
    res1 = runner.invoke(export, ["--json"])
    assert res1.exit_code == 0
    assert res1.output.strip() == "json=True yaml=False mode=fast"

    res2 = runner.invoke(export, ["--yaml"])
    assert res2.exit_code == 0
    assert res2.output.strip() == "json=False yaml=True mode=fast"


def test_conflicts_with_rejects_both_options():
    @click.command()
    @click.option("--json", "as_json", is_flag=True, conflicts_with=["as_yaml"])
    @click.option("--yaml", "as_yaml", is_flag=True)
    def export(as_json, as_yaml):
        click.echo("ok")

    runner = CliRunner()
    res = runner.invoke(export, ["--json", "--yaml"])
    assert res.exit_code == 2
    assert "--json" in res.output and "--yaml" in res.output
'''

    return {
        "title": title,
        "instruction_md": instruction_md,
        "existing_behavior": "Option does not accept conflicts_with or enforce mutual exclusion.",
        "requirements": [
            "Add conflicts_with parameter to click.Option",
            "Raise UsageError in Command.parse_args when conflicting non-default options are both supplied",
            "Do not trigger conflict from ParameterSource.DEFAULT values",
        ],
        "novel_symbols": ["conflicts_with"],
        "changed_files": ["src/click/core.py"],
        "modified_files": _apply_files,
        "feature_test_filename": "test_feature_conflicts_with.py",
        "feature_test_code": feature_test_code,
        "regression_tests": [
            "tests/test_options.py",
            "tests/test_parser.py",
            "tests/test_defaults.py",
        ],
    }


def _click_pre_invoke_blueprint() -> Dict[str, Any]:
    """Verified Click 8.5.1 feature: Group.pre_invoke() lifecycle hook."""
    title = "Add Group.pre_invoke() lifecycle hook before subcommand execution"
    instruction_md = """# Feature Request: `Group.pre_invoke()` Pre-Execution Lifecycle Hook

## Problem
`click.Group` provides `result_callback()` to run logic *after* a subcommand finishes, but has no built-in hook to intercept or validate subcommand execution *before* the subcommand callback runs.

## Requirements
1. Add `Group.pre_invoke()` as a decorator method on `click.Group` (registering one or more pre-invocation hooks).
2. Each registered hook receives `(ctx, cmd_name, params)` where `ctx` is the group's `Context`, `cmd_name` is the resolved subcommand name, and `params` is the subcommand's parsed `sub_ctx.params` mapping.
3. Execute registered `pre_invoke` hooks in registration order immediately before invoking the resolved subcommand (`sub_ctx.command.invoke(sub_ctx)`), for both standard and `chain=True` groups.
4. If a `pre_invoke` hook raises `click.Abort` or `click.ClickException`, the subcommand callback must not be executed.
"""

    def _apply_files(work_repo: Path) -> Dict[str, str]:
        core_rel = "src/click/core.py"
        src = (work_repo / core_rel).read_text(encoding="utf-8")

        init_anchor = "        self._result_callback = result_callback\n"
        if init_anchor not in src:
            raise RuntimeError("Group._result_callback anchor not found")
        src = src.replace(
            init_anchor,
            init_anchor + "        self._pre_invoke_callbacks: list[t.Callable[..., t.Any]] = []\n",
            1,
        )

        rc_anchor = "    def result_callback(self, replace: bool = False) -> t.Callable[[F], F]:\n"
        if rc_anchor not in src:
            raise RuntimeError("Group.result_callback anchor not found")
        pre_method = (
            "    def pre_invoke(self) -> t.Callable[[F], F]:\n"
            "        \"\"\"Register a callback invoked before each subcommand executes.\"\"\"\n"
            "        def decorator(f: F) -> F:\n"
            "            self._pre_invoke_callbacks.append(f)\n"
            "            return f\n"
            "        return decorator\n\n"
        )
        src = src.replace(rc_anchor, pre_method + rc_anchor, 1)

        single_anchor = "                with sub_ctx:\n                    return _process_result(sub_ctx.command.invoke(sub_ctx))\n"
        if single_anchor not in src:
            raise RuntimeError("Group.invoke single sub_ctx anchor not found")
        single_repl = (
            "                with sub_ctx:\n"
            "                    for hook in self._pre_invoke_callbacks:\n"
            "                        hook(ctx, cmd_name, dict(sub_ctx.params))\n"
            "                    return _process_result(sub_ctx.command.invoke(sub_ctx))\n"
        )
        src = src.replace(single_anchor, single_repl, 1)

        chain_anchor = "            for sub_ctx in contexts:\n                with sub_ctx:\n                    rv.append(sub_ctx.command.invoke(sub_ctx))\n"
        if chain_anchor not in src:
            raise RuntimeError("Group.invoke chain anchor not found")
        chain_repl = (
            "            for sub_ctx in contexts:\n"
            "                with sub_ctx:\n"
            "                    for hook in self._pre_invoke_callbacks:\n"
            "                        hook(ctx, sub_ctx.info_name, dict(sub_ctx.params))\n"
            "                    rv.append(sub_ctx.command.invoke(sub_ctx))\n"
        )
        src = src.replace(chain_anchor, chain_repl, 1)
        return {core_rel: src}

    feature_test_code = '''import click
from click.testing import CliRunner


def test_group_pre_invoke_order_and_params():
    events = []

    @click.group()
    def cli():
        pass

    @cli.pre_invoke()
    def audit(ctx, cmd_name, params):
        events.append(("pre", cmd_name, params["count"]))

    @cli.result_callback()
    def after(result):
        events.append(("post", result))

    @cli.command()
    @click.option("--count", type=int, default=1)
    def run(count):
        events.append(("cmd", count))
        return count * 2

    res = CliRunner().invoke(cli, ["run", "--count", "3"])
    assert res.exit_code == 0
    assert events == [("pre", "run", 3), ("cmd", 3), ("post", 6)]


def test_group_pre_invoke_abort_blocks_subcommand():
    ran = []

    @click.group()
    def cli():
        pass

    @cli.pre_invoke()
    def guard(ctx, cmd_name, params):
        raise click.ClickException("blocked by policy")

    @cli.command()
    def deploy():
        ran.append(True)

    res = CliRunner().invoke(cli, ["deploy"])
    assert res.exit_code == 1
    assert "blocked by policy" in res.output
    assert ran == []
'''

    return {
        "title": title,
        "instruction_md": instruction_md,
        "existing_behavior": "Group only supports post-execution result_callback(), not pre-invocation hooks.",
        "requirements": [
            "Add Group.pre_invoke() decorator",
            "Invoke registered hooks with (ctx, cmd_name, params) before subcommand execution",
            "Propagate Abort/ClickException to prevent subcommand execution",
        ],
        "novel_symbols": ["pre_invoke", "_pre_invoke_callbacks"],
        "changed_files": ["src/click/core.py"],
        "modified_files": _apply_files,
        "feature_test_filename": "test_feature_pre_invoke.py",
        "feature_test_code": feature_test_code,
        "regression_tests": [
            "tests/test_commands.py",
            "tests/test_chain.py",
            "tests/test_context.py",
        ],
    }


def _click_help_json_blueprint() -> Dict[str, Any]:
    """Verified Click 8.5.1 feature: help_json_option decorator for JSON CLI introspection."""
    title = "Add click.help_json_option decorator for structured JSON CLI help output"
    instruction_md = """# Feature Request: Structured JSON Help Decorator (`click.help_json_option`)

## Problem
Click provides `ctx.to_info_dict()` programmatically, but lacks a built-in eager CLI option decorator (analogous to `click.help_option`) to emit a command's structured JSON schema directly to stdout and exit.

## Requirements
1. Implement `help_json_option(*param_decls, **kwargs)` in `click.decorators` and re-export it in `click.__init__`.
2. Default `param_decls` to `("--help-json",)` with `is_flag=True`, `expose_value=False`, `is_eager=True`.
3. When triggered (and `not ctx.resilient_parsing`), serialize `ctx.to_info_dict()` to JSON (`json.dumps(..., default=str, indent=2)`), echo it to stdout, and call `ctx.exit()` without running the command callback.
4. Preserve Click's lightweight top-level import constraints (`json` must be imported lazily inside the option callback, not at module top-level).
"""

    def _apply_files(work_repo: Path) -> Dict[str, str]:
        dec_rel = "src/click/decorators.py"
        init_rel = "src/click/__init__.py"

        dec_src = (work_repo / dec_rel).read_text(encoding="utf-8")
        dec_anchor = "    return option(*param_decls, **kwargs)\n"
        if dec_anchor not in dec_src:
            raise RuntimeError("help_option return anchor not found in decorators.py")
        help_json_fn = (
            "\n\ndef help_json_option(*param_decls: str, **kwargs: t.Any) -> t.Callable[[FC], FC]:\n"
            "    \"\"\"Pre-configured eager option that prints ``ctx.to_info_dict()`` as JSON and exits.\"\"\"\n"
            "    def show_help_json(ctx: Context, param: Parameter, value: bool) -> None:\n"
            "        if value and not ctx.resilient_parsing:\n"
            "            import json\n"
            "            echo(json.dumps(ctx.to_info_dict(), default=str, indent=2), color=ctx.color)\n"
            "            ctx.exit()\n\n"
            "    if not param_decls:\n"
            "        param_decls = (\"--help-json\",)\n"
            "    kwargs.setdefault(\"is_flag\", True)\n"
            "    kwargs.setdefault(\"expose_value\", False)\n"
            "    kwargs.setdefault(\"is_eager\", True)\n"
            "    kwargs.setdefault(\"help\", _(\"Show structured JSON help and exit.\"))\n"
            "    kwargs.setdefault(\"callback\", show_help_json)\n"
            "    return option(*param_decls, **kwargs)\n"
        )
        new_dec_src = dec_src + help_json_fn

        init_src = (work_repo / init_rel).read_text(encoding="utf-8")
        init_anchor = "from .decorators import help_option as help_option\n"
        if init_anchor not in init_src:
            raise RuntimeError("help_option import anchor not found in __init__.py")
        new_init_src = init_src.replace(
            init_anchor,
            init_anchor + "from .decorators import help_json_option as help_json_option\n",
            1,
        )
        return {dec_rel: new_dec_src, init_rel: new_init_src}

    feature_test_code = '''import json
import click
from click.testing import CliRunner


def test_help_json_option_outputs_schema_without_running_command():
    called = []

    @click.group()
    @click.help_json_option()
    def cli():
        called.append("group")

    @cli.command()
    @click.option("--count", type=int, default=2)
    def build(count):
        called.append("build")

    res = CliRunner().invoke(cli, ["--help-json"])
    assert res.exit_code == 0
    assert called == []
    payload = json.loads(res.output)
    assert payload["command"]["name"] == "cli"
    assert "build" in payload["command"]["commands"]
'''

    return {
        "title": title,
        "instruction_md": instruction_md,
        "existing_behavior": "Click has to_info_dict() but no built-in help_json_option CLI decorator.",
        "requirements": [
            "Implement help_json_option in click.decorators and export in click.__init__",
            "Print JSON-serialized ctx.to_info_dict() and exit without invoking command",
            "Lazy-import json inside callback to satisfy test_light_imports",
        ],
        "novel_symbols": ["help_json_option"],
        "changed_files": ["src/click/decorators.py", "src/click/__init__.py"],
        "modified_files": _apply_files,
        "feature_test_filename": "test_feature_help_json.py",
        "feature_test_code": feature_test_code,
        "regression_tests": [
            "tests/test_imports.py",
            "tests/test_info_dict.py",
            "tests/test_command_decorators.py",
            "tests/test_formatting.py",
        ],
    }


def _click_default_map_file_blueprint() -> Dict[str, Any]:
    """Verified Click 8.5.1 feature: Context(default_map_file=...) config loader."""
    title = "Add Context(default_map_file=...) for JSON/TOML configuration defaults"
    instruction_md = """# Feature Request: Config File Loading via `Context(default_map_file=...)`

## Problem
`click.Context` supports an in-memory `default_map` dictionary, but users must manually read and parse JSON or TOML config files before invoking Click.

## Requirements
1. Add `default_map_file: str | os.PathLike[str] | None = None` to `Context.__init__`.
2. When `default_map_file` is provided (and `default_map` is `None`), load the file lazily using `json` (for `.json`) or `tomllib` (for `.toml`).
3. Raise `ClickException` if the file does not exist, has an unsupported extension, fails to parse, or does not decode to a JSON/TOML mapping (`dict`).
4. Preserve Click's standard parameter precedence (`CLI flag > envvar > default_map_file > param default`) and nested subcommand lookup.
5. Lazy-import `json` and `tomllib` inside the loader so `test_light_imports` continues to pass.
"""

    def _apply_files(work_repo: Path) -> Dict[str, str]:
        core_rel = "src/click/core.py"
        src = (work_repo / core_rel).read_text(encoding="utf-8")

        sig_anchor = "        default_map: cabc.MutableMapping[str, t.Any] | None = None,\n"
        if sig_anchor not in src:
            raise RuntimeError("Context.__init__ default_map anchor not found")
        src = src.replace(
            sig_anchor,
            sig_anchor + "        default_map_file: str | os.PathLike[str] | None = None,\n",
            1,
        )

        dm_anchor = "        self.default_map = default_map\n"
        if dm_anchor not in src:
            raise RuntimeError("self.default_map anchor not found")
        loader_code = (
            "        if default_map is None and default_map_file is not None:\n"
            "            default_map = self._load_default_map_file(default_map_file)\n"
            "        self.default_map = default_map\n"
        )
        src = src.replace(dm_anchor, loader_code, 1)

        method_anchor = "    def to_info_dict(self) -> dict[str, t.Any]:\n"
        if method_anchor not in src:
            raise RuntimeError("Context.to_info_dict anchor not found")
        helper_method = (
            "    @staticmethod\n"
            "    def _load_default_map_file(path_like: str | os.PathLike[str]) -> dict[str, t.Any]:\n"
            "        path = os.fspath(path_like)\n"
            "        if not os.path.exists(path):\n"
            "            raise ClickException(f\"Default map file not found: {path}\")\n"
            "        lower = path.lower()\n"
            "        try:\n"
            "            if lower.endswith(\".json\"):\n"
            "                import json\n"
            "                with open(path, encoding=\"utf-8\") as fh:\n"
            "                    data = json.load(fh)\n"
            "            elif lower.endswith(\".toml\"):\n"
            "                import tomllib\n"
            "                with open(path, \"rb\") as fh:\n"
            "                    data = tomllib.load(fh)\n"
            "            else:\n"
            "                raise ClickException(f\"Unsupported default_map_file format: {path}\")\n"
            "        except ClickException:\n"
            "            raise\n"
            "        except Exception as exc:\n"
            "            raise ClickException(f\"Failed to load default_map_file '{path}': {exc}\") from exc\n"
            "        if not isinstance(data, dict):\n"
            "            raise ClickException(\"default_map_file root must be a mapping.\")\n"
            "        return data\n\n"
        )
        src = src.replace(method_anchor, helper_method + method_anchor, 1)
        return {core_rel: src}

    feature_test_code = '''import json
import pytest
import click
from click.testing import CliRunner


def test_default_map_file_json_and_toml_precedence(tmp_path):
    @click.group()
    def cli():
        pass

    @cli.command()
    @click.option("--host", default="localhost", envvar="APP_HOST")
    @click.option("--port", type=int, default=8000)
    def serve(host, port):
        click.echo(f"{host}:{port}")

    runner = CliRunner()
    cfg_json = tmp_path / "cfg.json"
    cfg_json.write_text(json.dumps({"serve": {"host": "0.0.0.0", "port": 9000}}), encoding="utf-8")

    res_base = runner.invoke(cli, ["serve"])
    assert res_base.output.strip() == "localhost:8000"

    res_cfg = runner.invoke(cli, ["serve"], default_map_file=str(cfg_json))
    assert res_cfg.exit_code == 0, res_cfg.output
    assert res_cfg.output.strip() == "0.0.0.0:9000"

    res_env = runner.invoke(cli, ["serve"], env={"APP_HOST": "env.local"}, default_map_file=str(cfg_json))
    assert res_env.exit_code == 0, res_env.output
    assert res_env.output.strip() == "env.local:9000"

    res_cli = runner.invoke(cli, ["serve", "--port", "7777"], default_map_file=str(cfg_json))
    assert res_cli.exit_code == 0, res_cli.output
    assert res_cli.output.strip() == "0.0.0.0:7777"

    cfg_toml = tmp_path / "cfg.toml"
    cfg_toml.write_text("[serve]" + chr(10) + 'host = "toml.local"' + chr(10) + "port = 8081" + chr(10), encoding="utf-8")
    res_toml = runner.invoke(cli, ["serve"], default_map_file=str(cfg_toml))
    assert res_toml.exit_code == 0, res_toml.output
    assert res_toml.output.strip() == "toml.local:8081"


def test_default_map_file_missing_raises_click_exception():
    @click.command()
    def cmd():
        pass

    with pytest.raises(click.ClickException):
        cmd.make_context("cmd", [], default_map_file="nonexistent.json")
'''

    return {
        "title": title,
        "instruction_md": instruction_md,
        "existing_behavior": "Context only accepts an in-memory default_map dict, not a config file path.",
        "requirements": [
            "Add default_map_file parameter to Context.__init__",
            "Support .json and .toml config files with lazy imports",
            "Raise ClickException on missing/malformed files while preserving CLI > envvar > config precedence",
        ],
        "novel_symbols": ["default_map_file", "_load_default_map_file"],
        "changed_files": ["src/click/core.py"],
        "modified_files": _apply_files,
        "feature_test_filename": "test_feature_default_map_file.py",
        "feature_test_code": feature_test_code,
        "regression_tests": [
            "tests/test_imports.py",
            "tests/test_context.py",
            "tests/test_defaults.py",
        ],
    }
