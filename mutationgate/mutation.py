"""Bounded rule-based mutation testing for MutationGate.

Implements mutation testing as a *diagnostic signal* for test-suite quality,
NOT as a direct measure of task difficulty. Per the novelty audit:
"Mutation score measures test-suite fault-detection effectiveness. Task difficulty
must be measured separately through actual AI agent outcomes."

Key constraints:
- Bounded mutants only (max 200 per task)
- Rule-based mutants: arithmetic, conditional, return-value
- 2-second timeout per mutant
- Mutation score reported with explicit disclaimer
- Fail-fast per mutant
"""

import ast
import os
import random
import sys
import tempfile
import time
import re
from pathlib import Path
from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass, field
from enum import Enum

from mutationgate.sandbox import run_sandboxed_command, scrubbed_env


class MutantSelector(Enum):
    ARITHMETIC = "arithmetic"
    CONDITIONAL = "conditional"
    RETURN_VALUE = "return_value"


@dataclass
class MutationConfig:
    """Configuration for bounded mutation testing."""
    max_mutants: int = 200
    mutant_selectors: List[MutantSelector] = field(default_factory=lambda: [
        MutantSelector.ARITHMETIC,
        MutantSelector.CONDITIONAL,
        MutantSelector.RETURN_VALUE,
    ])
    timeout_per_mutant: int = 5  # seconds (allows pytest startup cross-platform)
    fail_fast: bool = True  # stop on execution crash
    seed: Optional[int] = None


@dataclass
class MutationResult:
    """Result of mutation testing run.

    CRITICAL: mutation_score does NOT equal task difficulty.
    mutation_score measures test-suite fault-detection effectiveness.
    Task difficulty must be measured through actual AI agent outcomes.
    """
    mutants_generated: int
    mutants_executed: int
    mutants_killed: int
    mutants_surviving: int
    mutation_score: float  # killed / executed, 0.0 to 1.0
    execution_time: float
    mutants_timed_out: int = 0
    mutants_equivalent_or_unsupported: int = 0
    mutants_deduplicated: int = 0
    equivalent_suspects: int = 0
    adjusted_mutation_score: Optional[float] = None
    seed: Optional[int] = None
    operator_mix: Dict[str, int] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    surviving_mutant_examples: List[str] = field(default_factory=list)
    mutant_records: List[Dict[str, Any]] = field(default_factory=list)
    disclaimer: str = (
        "mutation_score measures test-suite fault-detection effectiveness, "
        "NOT task difficulty. Task difficulty must be measured through actual "
        "AI agent outcomes (pass@k, retry counts, token usage, etc.)."
    )


def _apply_arithmetic_mutant(code: str, line_num: int, mutant_id: int = 0) -> Optional[str]:
    """Apply an arithmetic mutant to a specific line.

    Mutations: + <-> -, * <-> /, += <-> -=
    """
    lines = code.split("\n")
    if line_num >= len(lines):
        return None

    line = lines[line_num]
    if line.strip().startswith("#") or not line.strip():
        return None

    replacements = [
        (r"\+=", "-="),
        (r"-=", "+="),
        (r"\*=", "/="),
        (r"\s+\+\s+", " - "),
        (r"\s+-\s+", " + "),
        (r"\s+\*\s+", " / "),
        (r"\s+/\s+", " * "),
    ]

    for pat, rep in replacements:
        if re.search(pat, line):
            new_line = re.sub(pat, rep, line, count=1)
            if new_line != line:
                new_lines = lines.copy()
                new_lines[line_num] = new_line
                return "\n".join(new_lines)

    return None


def _apply_conditional_mutant(code: str, line_num: int, mutant_id: int = 0) -> Optional[str]:
    """Apply a conditional mutant to a specific line.

    Mutations: > <-> <=, < <-> >=, == <-> !=
    """
    lines = code.split("\n")
    if line_num >= len(lines):
        return None

    line = lines[line_num]
    if line.strip().startswith("#") or not line.strip():
        return None

    replacements = [
        (r"==", "!="),
        (r"!=", "=="),
        (r">=", "<"),
        (r"<=", ">"),
        (r">\s+", "<= "),
        (r"<\s+", ">= "),
        (r"\bis not\b", "is"),
        (r"\bis\b", "is not"),
    ]

    for pat, rep in replacements:
        if re.search(pat, line):
            new_line = re.sub(pat, rep, line, count=1)
            if new_line != line:
                new_lines = lines.copy()
                new_lines[line_num] = new_line
                return "\n".join(new_lines)

    return None


def _apply_return_value_mutant(code: str, line_num: int, mutant_id: int = 0) -> Optional[str]:
    """Apply a return-value mutant to a specific line."""
    lines = code.split("\n")
    if line_num >= len(lines):
        return None

    line = lines[line_num]
    if line.strip().startswith("#") or not line.strip():
        return None

    if "return" in line:
        # return True <-> return False
        if re.search(r"return\s+True\b", line):
            new_line = re.sub(r"return\s+True\b", "return False", line)
        elif re.search(r"return\s+False\b", line):
            new_line = re.sub(r"return\s+False\b", "return True", line)
        elif re.search(r"return\s+None\b", line):
            new_line = re.sub(r"return\s+None\b", "return 0", line)
        elif re.search(r"return\s+0\b", line):
            new_line = re.sub(r"return\s+0\b", "return 1", line)
        elif re.search(r"return\s+\d+\b", line):
            new_line = re.sub(r"return\s+(\d+)\b", r"return \1 + 1", line)
        elif re.search(r"return\s+.+", line):
            # General fallback: return None
            indent = len(line) - len(line.lstrip())
            new_line = " " * indent + "return None"
        else:
            return None

        if new_line != line:
            new_lines = lines.copy()
            new_lines[line_num] = new_line
            return "\n".join(new_lines)

    return None


def _run_mutant_subprocess(test_code: str, reference_code: str,
                           timeout: int = 2, module_name: str = "calculator") -> Dict[str, Any]:
    """Run generated tests against reference code with timeout in an isolated, scrubbed sandbox."""
    with tempfile.TemporaryDirectory(prefix="mg_mutant_run_") as tmpdir:
        tmp_path = Path(tmpdir)
        (tmp_path / f"{module_name}.py").write_text(reference_code, encoding="utf-8")
        (tmp_path / "solution.py").write_text(reference_code, encoding="utf-8")
        test_file = tmp_path / "test_runner.py"
        test_file.write_text(test_code, encoding="utf-8")

        res = run_sandboxed_command(
            [sys.executable, "-m", "pytest", str(test_file), "-q"],
            cwd=tmp_path,
            timeout=timeout,
            env=scrubbed_env(pythonpath=tmp_path),
            cpu_limit_s=max(2, timeout + 2),
        )
        stderr_snip = (res.stderr or res.stdout or "").strip()[:240]
        if res.timed_out:
            return {"status": "timed_out", "execution_time": res.execution_time, "returncode": None, "stderr": stderr_snip}
        if res.error is not None:
            return {"status": "error", "execution_time": res.execution_time, "returncode": None, "stderr": stderr_snip}
        if res.returncode == 0:
            return {"status": "survived", "execution_time": res.execution_time, "returncode": 0, "stderr": stderr_snip}
        return {"status": "killed", "execution_time": res.execution_time, "returncode": res.returncode, "stderr": stderr_snip}


def _run_test_with_timeout(test_code: str, reference_code: str,
                           timeout: int = 2, module_name: str = "calculator") -> bool:
    """Run generated tests against reference code with timeout in an isolated tempdir.

    Returns True if tests pass on the given code, False if tests fail/error/timeout.
    """
    outcome = _run_mutant_subprocess(test_code, reference_code, timeout=timeout, module_name=module_name)
    return outcome["status"] == "survived"


class MutationRunner:
    """Runs bounded mutation testing on Python code.

    Mutation score = mutants_killed / mutants_executed.
    This score measures test-suite fault-detection effectiveness, NOT task difficulty.
    """

    def __init__(self, config: MutationConfig = None):
        self.config = config or MutationConfig()
        if self.config.seed is not None:
            random.seed(self.config.seed)

    def run_mutation(self, solution_code: str, test_code: str, module_name: str = "calculator") -> MutationResult:
        """Run mutation testing on solution code with given test code.

        Args:
            solution_code: The reference implementation code
            test_code: The test suite code
            module_name: Target module name to save as in sandbox

        Returns:
            MutationResult with all metrics and the diagnostic disclaimer.
        """
        start_time = time.time()
        mutants_generated = 0
        mutants_executed = 0
        mutants_killed = 0
        mutants_surviving = 0
        mutants_timed_out = 0
        mutants_equivalent_or_unsupported = 0
        mutants_deduplicated = 0
        equivalent_suspects = 0
        operator_mix: Dict[str, int] = {s.value: 0 for s in self.config.mutant_selectors}
        errors: List[str] = []
        surviving_examples: List[str] = []
        mutant_records: List[Dict[str, Any]] = []

        def _ast_signature(src: str) -> str:
            try:
                return ast.dump(ast.parse(src), include_attributes=False)
            except SyntaxError:
                return re.sub(r"\s+", " ", src.strip())

        seen_ast_sigs: Set[str] = {_ast_signature(solution_code)}

        # Collect all executable lines (non-comment, non-empty)
        solution_lines = solution_code.split("\n")
        executable_lines = []
        for i, line in enumerate(solution_lines):
            stripped = line.strip()
            if stripped and not stripped.startswith("#"):
                executable_lines.append(i)

        total_executable = len(executable_lines)
        mutants_to_run = min(self.config.max_mutants, total_executable)

        if mutants_to_run == 0:
            return MutationResult(
                mutants_generated=0,
                mutants_executed=0,
                mutants_killed=0,
                mutants_surviving=0,
                mutation_score=0.0,
                execution_time=round(time.time() - start_time, 3),
                errors=["No executable lines found in solution code"]
            )

        rng = random.Random(self.config.seed) if self.config.seed is not None else random
        line_indices = executable_lines.copy()
        if self.config.seed is not None:
            rng.shuffle(line_indices)
        else:
            random.shuffle(line_indices)
        line_indices = line_indices[:mutants_to_run]

        tried_mutants: Set[int] = set()

        for idx in line_indices:
            if self.config.fail_fast and len(errors) > 0:
                break

            if idx in tried_mutants:
                continue

            tried_mutants.add(idx)

            for selector in self.config.mutant_selectors:
                if self.config.fail_fast and len(errors) > 0:
                    break

                mutated_code = None
                if selector == MutantSelector.ARITHMETIC:
                    mutated_code = _apply_arithmetic_mutant(solution_code, idx)
                elif selector == MutantSelector.CONDITIONAL:
                    mutated_code = _apply_conditional_mutant(solution_code, idx)
                elif selector == MutantSelector.RETURN_VALUE:
                    mutated_code = _apply_return_value_mutant(solution_code, idx)

                if mutated_code is None or mutated_code == solution_code:
                    mutants_equivalent_or_unsupported += 1
                    continue

                sig = _ast_signature(mutated_code)
                if sig in seen_ast_sigs:
                    mutants_deduplicated += 1
                    equivalent_suspects += 1
                    continue
                seen_ast_sigs.add(sig)

                mutants_generated += 1
                mutants_executed += 1
                operator_mix[selector.value] = operator_mix.get(selector.value, 0) + 1
                original_line = solution_lines[idx].strip()
                mutated_line = mutated_code.split("\n")[idx].strip()

                # Run tests against mutated code
                try:
                    outcome = _run_mutant_subprocess(
                        test_code, mutated_code,
                        self.config.timeout_per_mutant,
                        module_name=module_name
                    )
                except Exception as e:
                    errors.append(f"Mutant {mutants_generated} execution error: {e}")
                    mutants_surviving += 1
                    surviving_examples.append(f"line {idx + 1}: test execution error: {str(e)[:50]}")
                    mutant_records.append({
                        "mutant_id": mutants_generated,
                        "selector": selector.value,
                        "line": idx + 1,
                        "original_line": original_line,
                        "mutated_line": mutated_line,
                        "status": "error",
                        "execution_time": 0.0,
                        "stderr_snippet": str(e)[:200],
                    })
                    break

                status = outcome["status"]
                if status == "killed":
                    mutants_killed += 1
                elif status == "timed_out":
                    mutants_timed_out += 1
                    mutants_killed += 1
                elif status == "error":
                    errors.append(f"Mutant {mutants_generated} execution error: {outcome['stderr']}")
                    mutants_surviving += 1
                    surviving_examples.append(f"line {idx + 1}: error ({selector.value})")
                else:
                    mutants_surviving += 1
                    surviving_examples.append(f"line {idx + 1}: mutant survived ({selector.value})")

                mutant_records.append({
                    "mutant_id": mutants_generated,
                    "selector": selector.value,
                    "line": idx + 1,
                    "original_line": original_line,
                    "mutated_line": mutated_line,
                    "status": status,
                    "execution_time": outcome["execution_time"],
                    "stderr_snippet": outcome["stderr"],
                })

        mutation_score = (mutants_killed / mutants_executed if mutants_executed > 0 else 0.0)
        adj_denom = max(0, mutants_executed - equivalent_suspects)
        adjusted_score = (mutants_killed / adj_denom if adj_denom > 0 else mutation_score)
        execution_time = time.time() - start_time

        return MutationResult(
            mutants_generated=mutants_generated,
            mutants_executed=mutants_executed,
            mutants_killed=mutants_killed,
            mutants_surviving=mutants_surviving,
            mutation_score=round(mutation_score, 3),
            execution_time=round(execution_time, 3),
            mutants_timed_out=mutants_timed_out,
            mutants_equivalent_or_unsupported=mutants_equivalent_or_unsupported,
            mutants_deduplicated=mutants_deduplicated,
            equivalent_suspects=equivalent_suspects,
            adjusted_mutation_score=round(min(1.0, adjusted_score), 3),
            seed=self.config.seed,
            operator_mix=operator_mix,
            errors=errors,
            surviving_mutant_examples=surviving_examples[:5],
            mutant_records=mutant_records,
        )

    def run_repo_patch_mutation(
        self,
        repo_path: Path,
        git_patch: str,
        feature_test_filename: str,
        feature_test_code: str,
        source_root: str = "src",
    ) -> MutationResult:
        """Run bounded mutation diagnostics on lines introduced by git_patch inside an isolated repo copy."""
        import shutil
        import subprocess

        start_time = time.time()
        # Parse added lines per file from unified diff
        added_by_file: Dict[str, Set[str]] = {}
        cur_file: Optional[str] = None
        for ln in git_patch.splitlines():
            if ln.startswith("+++ b/"):
                cur_file = ln[6:].strip()
                added_by_file.setdefault(cur_file, set())
            elif ln.startswith("+") and not ln.startswith("+++") and cur_file:
                stripped = ln[1:].strip()
                if stripped and not stripped.startswith("#"):
                    added_by_file[cur_file].add(stripped)

        mutants_generated = 0
        mutants_executed = 0
        mutants_killed = 0
        mutants_surviving = 0
        mutants_timed_out = 0
        mutants_equivalent_or_unsupported = 0
        mutants_deduplicated = 0
        equivalent_suspects = 0
        operator_mix: Dict[str, int] = {s.value: 0 for s in self.config.mutant_selectors}
        errors: List[str] = []
        surviving_examples: List[str] = []
        mutant_records: List[Dict[str, Any]] = []

        with tempfile.TemporaryDirectory(prefix="mg_repo_mut_") as tmpdir:
            work_repo = Path(tmpdir) / "repo"
            shutil.copytree(
                repo_path,
                work_repo,
                ignore=shutil.ignore_patterns(".pytest_cache", "__pycache__", "*.pyc"),
            )
            patch_file = Path(tmpdir) / "fix.patch"
            patch_file.write_text(git_patch, encoding="utf-8", newline="\n")
            subprocess.run(
                ["git", "-C", str(work_repo), "apply", str(patch_file)],
                capture_output=True,
                text=True,
                check=True,
                timeout=15,
            )

            test_path = work_repo / "tests" / feature_test_filename
            test_path.write_text(feature_test_code, encoding="utf-8", newline="\n")
            py_root = (work_repo / source_root).resolve() if source_root != "." else work_repo.resolve()
            env = scrubbed_env(pythonpath=py_root)

            for rel_file, added_set in added_by_file.items():
                if not rel_file.endswith(".py"):
                    continue
                target_file = work_repo / rel_file
                if not target_file.exists():
                    continue
                orig_src = target_file.read_text(encoding="utf-8")
                lines = orig_src.split("\n")
                seen_sigs: Set[str] = {orig_src}

                for idx, line in enumerate(lines):
                    if mutants_executed >= self.config.max_mutants:
                        break
                    if line.strip() not in added_set:
                        continue
                    for selector in self.config.mutant_selectors:
                        if mutants_executed >= self.config.max_mutants:
                            break
                        mutated: Optional[str] = None
                        if selector == MutantSelector.ARITHMETIC:
                            mutated = _apply_arithmetic_mutant(orig_src, idx)
                        elif selector == MutantSelector.CONDITIONAL:
                            mutated = _apply_conditional_mutant(orig_src, idx)
                        elif selector == MutantSelector.RETURN_VALUE:
                            mutated = _apply_return_value_mutant(orig_src, idx)

                        if mutated is None or mutated == orig_src:
                            mutants_equivalent_or_unsupported += 1
                            continue
                        if mutated in seen_sigs:
                            mutants_deduplicated += 1
                            equivalent_suspects += 1
                            continue
                        seen_sigs.add(mutated)

                        mutants_generated += 1
                        mutants_executed += 1
                        operator_mix[selector.value] = operator_mix.get(selector.value, 0) + 1

                        target_file.write_text(mutated, encoding="utf-8")
                        res = run_sandboxed_command(
                            [sys.executable, "-m", "pytest", str(test_path), "-q"],
                            cwd=work_repo,
                            timeout=max(5, self.config.timeout_per_mutant),
                            env=env,
                            cpu_limit_s=max(7, self.config.timeout_per_mutant + 2),
                        )
                        target_file.write_text(orig_src, encoding="utf-8")

                        if res.timed_out:
                            status = "timed_out"
                            mutants_timed_out += 1
                            mutants_killed += 1
                        elif res.error is not None:
                            status = "error"
                            errors.append(f"Mutant {mutants_generated} error: {res.error}")
                            mutants_surviving += 1
                        elif res.returncode == 0:
                            status = "survived"
                            mutants_surviving += 1
                            surviving_examples.append(f"{rel_file}:{idx + 1}: survived ({selector.value})")
                        else:
                            status = "killed"
                            mutants_killed += 1

                        mutant_records.append({
                            "mutant_id": mutants_generated,
                            "file": rel_file,
                            "selector": selector.value,
                            "line": idx + 1,
                            "original_line": line.strip(),
                            "mutated_line": mutated.split("\n")[idx].strip(),
                            "status": status,
                            "execution_time": res.execution_time,
                        })

        mutation_score = (mutants_killed / mutants_executed if mutants_executed > 0 else 0.0)
        adj_denom = max(0, mutants_executed - equivalent_suspects)
        adjusted_score = (mutants_killed / adj_denom if adj_denom > 0 else mutation_score)
        return MutationResult(
            mutants_generated=mutants_generated,
            mutants_executed=mutants_executed,
            mutants_killed=mutants_killed,
            mutants_surviving=mutants_surviving,
            mutation_score=round(mutation_score, 3),
            execution_time=round(time.time() - start_time, 3),
            mutants_timed_out=mutants_timed_out,
            mutants_equivalent_or_unsupported=mutants_equivalent_or_unsupported,
            mutants_deduplicated=mutants_deduplicated,
            equivalent_suspects=equivalent_suspects,
            adjusted_mutation_score=round(min(1.0, adjusted_score), 3),
            seed=self.config.seed,
            operator_mix=operator_mix,
            errors=errors,
            surviving_mutant_examples=surviving_examples[:5],
            mutant_records=mutant_records,
        )
