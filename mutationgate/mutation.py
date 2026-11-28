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

import os
import random
import subprocess
import tempfile
import time
import re
from pathlib import Path
from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass, field
from enum import Enum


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
    timeout_per_mutant: int = 2  # seconds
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
    errors: List[str] = field(default_factory=list)
    surviving_mutant_examples: List[str] = field(default_factory=list)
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


def _run_test_with_timeout(test_code: str, reference_code: str,
                           timeout: int = 2, module_name: str = "calculator") -> bool:
    """Run generated tests against reference code with timeout in an isolated tempdir.

    Returns True if tests pass on the given code, False if tests fail/error/timeout.
    """
    with tempfile.TemporaryDirectory(prefix="mg_mutant_run_") as tmpdir:
        tmp_path = Path(tmpdir)

        # Write reference code (named both module_name.py and solution.py for flexibility)
        (tmp_path / f"{module_name}.py").write_text(reference_code, encoding="utf-8")
        (tmp_path / "solution.py").write_text(reference_code, encoding="utf-8")

        # Write test code
        test_file = tmp_path / "test_runner.py"
        test_file.write_text(test_code, encoding="utf-8")

        env = os.environ.copy()
        env["PYTHONPATH"] = str(tmp_path) + os.pathsep + env.get("PYTHONPATH", "")

        try:
            # Try running with pytest first, then fallback to unittest
            result = subprocess.run(
                ["python", "-m", "pytest", str(test_file), "-q"],
                cwd=str(tmp_path),
                capture_output=True,
                text=True,
                timeout=timeout,
                env=env
            )
            return result.returncode == 0
        except subprocess.TimeoutExpired:
            return False
        except Exception:
            return False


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
        errors: List[str] = []
        surviving_examples: List[str] = []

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

        line_indices = executable_lines.copy()
        if self.config.seed is None:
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
                    continue

                mutants_generated += 1
                mutants_executed += 1

                # Run tests against mutated code
                try:
                    tests_pass = _run_test_with_timeout(
                        test_code, mutated_code,
                        self.config.timeout_per_mutant,
                        module_name=module_name
                    )
                except Exception as e:
                    errors.append(f"Mutant {mutants_generated} execution error: {e}")
                    mutants_surviving += 1
                    surviving_examples.append(f"line {idx + 1}: test execution error: {str(e)[:50]}")
                    break

                if not tests_pass:
                    # Mutant was killed (test suite detected the bug)
                    mutants_killed += 1
                else:
                    # Mutant survived (test suite passed despite code change)
                    mutants_surviving += 1
                    surviving_examples.append(f"line {idx + 1}: mutant survived ({selector.value})")

        mutation_score = (mutants_killed / mutants_executed if mutants_executed > 0 else 0.0)
        execution_time = time.time() - start_time

        return MutationResult(
            mutants_generated=mutants_generated,
            mutants_executed=mutants_executed,
            mutants_killed=mutants_killed,
            mutants_surviving=mutants_surviving,
            mutation_score=round(mutation_score, 3),
            execution_time=round(execution_time, 3),
            errors=errors,
            surviving_mutant_examples=surviving_examples[:5],
        )
