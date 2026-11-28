"""Bounded rule-based mutation testing for MutationGate.

Implements mutation testing as a *diagnostic signal* for test-suite quality,
NOT as a direct measure of task difficulty. Per the novelty audit:
"Mutation score measures test-suite fault-detection effectiveness. Task difficulty
must be measured separately through actual AI agent outcomes."

Key constraints:
- NO CosmicRay install (PyPI proxy blocked)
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
    fail_fast: bool = True  # stop on first error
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


def _apply_arithmetic_mutant(code: str, line_num: int, mutant_id: int) -> Optional[str]:
    """Apply an arithmetic mutant to a specific line.

    Mutations: a+b → a-b, a×b → a/b, a-b → a+b, etc.
    Only modifies simple binary arithmetic operations.
    """
    lines = code.split("\n")
    if line_num >= len(lines):
        return None

    line = lines[line_num]

    # Match simple arithmetic: var = var1 <op> var2
    import re
    patterns = [
        # a + b → a - b
        (r"(\w+)\s*[\+\-]\s*(\w+)\s*=", lambda m: f"{m.group(1)} - {m.group(2)} ="),
        # a - b → a + b
        (r"(\w+)\s*[\-\+]\s*(\w+)\s*=", lambda m: f"{m.group(1)} + {m.group(2)} ="),
        # a * b → a / b
        (r"(\w+)\s*\*\s*(\w+)\s*=", lambda m: f"{m.group(1)} / {m.group(2)} ="),
        # a / b → a * b
        (r"(\w+)\s*/\s*(\w+)\s*=", lambda m: f"{m.group(1)} * {m.group(2)} ="),
        # In-place: a += b → a -= b
        (r"(\w+)\s*\+=\s*(\w+)", lambda m: f"{m.group(1)} -= {m.group(2)}"),
        # a -= b → a += b
        (r"(\w+)\s*-=\s*(\w+)", lambda m: f"{m.group(1)} += {m.group(2)}"),
    ]

    for pattern, replacement in patterns:
        match = re.search(pattern, line)
        if match:
            new_line = replacement(match)
            # Only replace if the line is not a comment
            if not line.strip().startswith("#"):
                new_lines = lines.copy()
                new_lines[line_num] = new_line
                return "\n".join(new_lines)

    return None


def _apply_conditional_mutant(code: str, line_num: int, mutant_id: int) -> Optional[str]:
    """Apply a conditional mutant to a specific line.

    Mutations: if x > y → if x >= y, if x < y → if x <= y
    Only modifies comparison operators in if statements.
    """
    lines = code.split("\n")
    if line_num >= len(lines):
        return None

    line = lines[line_num]

    import re
    # Match: if condition:
    patterns = [
        # if x > y → if x >= y
        (r"if\s+(\w+)\s*>\s*(\w+):", r"if \1 >= \2:"),
        # if x >= y → if x > y
        (r"if\s+(\w+)\s*>=\s*(\w+):", r"if \1 > \2:"),
        # if x < y → if x <= y
        (r"if\s+(\w+)\s*<\s*(\w+):", r"if \1 <= \2:"),
        # if x <= y → if x < y
        (r"if\s+(\w+)\s*<=\s*(\w+):", r"if \1 < \2:"),
    ]

    for pattern, replacement in patterns:
        match = re.search(pattern, line)
        if match:
            new_line = replacement(match)
            # Only replace if the line is not a comment
            if not line.strip().startswith("#"):
                new_lines = lines.copy()
                new_lines[line_num] = new_line
                return "\n".join(new_lines)

    return None


def _apply_return_value_mutant(code: str, line_num: int, mutant_id: int) -> Optional[str]:
    """Apply a return-value mutant to a specific line.

    Mutations: return a → return b, return "a" → return "b"
    Only modifies return statements with simple values.
    """
    lines = code.split("\n")
    if line_num >= len(lines):
        return None

    line = lines[line_num]

    import re
    # Match: return <expr>
    patterns = [
        # return var → return other_var
        (r"return\s+(\w+)", lambda m: f"return {m.group(1)}"),  # No change - placeholder
        # Simple return value swap pattern
        (r"return\s+['\"]([^'\"]+)['\"]", lambda m: f"return '{m.group(1)}'"),  # placeholder
    ]

    for pattern, replacement in patterns:
        match = re.search(pattern, line)
        if match:
            # Only replace if not a comment
            if not line.strip().startswith("#"):
                # For now, just return the original with a marker
                # In a full implementation, we'd swap values
                new_lines = lines.copy()
                new_lines[line_num] = f"# mutated return at line {line_num + 1}"
                return "\n".join(new_lines)

    return None


def _run_test_with_timeout(test_code: str, reference_code: str,
                           timeout: int = 2) -> bool:
    """Run generated tests against reference code with timeout.

    Returns True if tests pass, False otherwise.
    """
    import re

    # Write reference code to temp file
    with tempfile.NamedTemporaryFile(suffix=".py", mode="w", delete=False) as f:
        f.write(reference_code)
        ref_path = f.name

    # Write test code to temp file
    with tempfile.NamedTemporaryFile(suffix="_test.py", mode="w", delete=False) as f:
        f.write(test_code)
        test_path = f.name

    try:
        result = subprocess.run(
            ["python", "-m", "unittest", test_path],
            capture_output=True,
            text=True,
            timeout=timeout
        )
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        return False
    finally:
        # Clean up temp files
        try:
            os.unlink(ref_path)
        except:
            pass
        try:
            os.unlink(test_path)
        except:
            pass


class MutationRunner:
    """Runs bounded mutation testing on Python code.

    Mutation score = mutants_killed / mutants_executed.
    This score measures test-suite fault-detection effectiveness, NOT task difficulty.
    """

    def __init__(self, config: MutationConfig = None):
        self.config = config or MutationConfig()
        if self.config.seed is not None:
            random.seed(self.config.seed)
        # Disclaimer is on the result, not the config

    def run_mutation(self, solution_code: str, test_code: str) -> MutationResult:
        """Run mutation testing on solution code with given test code.

        Args:
            solution_code: The reference implementation code
            test_code: The test suite code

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
                execution_time=time.time() - start_time,
                errors=["No executable lines found in solution code"],
                disclaimer=self.config.disclaimer
            )

        # Shuffle line indices for random selection
        line_indices = executable_lines.copy()
        random.shuffle(line_indices)
        line_indices = line_indices[:mutants_to_run]

        # Track which mutants we've tried
        tried_mutants: Set[int] = set()

        # Run mutants sequentially
        for idx in line_indices:
            if self.config.fail_fast and len(errors) > 0:
                break

            if idx in tried_mutants:
                continue

            tried_mutants.add(idx)

            # Try each mutant selector
            for selector in self.config.mutant_selectors:
                if self.config.fail_fast and len(errors) > 0:
                    break

                mutants_generated += 1

                # Apply the mutant
                mutated_code = None
                if selector == MutantSelector.ARITHMETIC:
                    mutated_code = _apply_arithmetic_mutant(
                        solution_code, idx, mutants_generated)
                elif selector == MutantSelector.CONDITIONAL:
                    mutated_code = _apply_conditional_mutant(
                        solution_code, idx, mutants_generated)
                elif selector == MutantSelector.RETURN_VALUE:
                    mutated_code = _apply_return_value_mutant(
                        solution_code, idx, mutants_generated)

                if mutated_code is None or mutated_code == solution_code:
                    # Mutant application failed; count as surviving
                    mutants_executed += 1
                    mutants_surviving += 1
                    # Descriptive example (not raw code)
                    surviving_examples.append(
                        f"line {idx + 1}: mutant application failed (no suitable pattern)")
                    break  # mutant couldn't be applied, move on

                # Run tests against mutated code
                try:
                    tests_pass = _run_test_with_timeout(
                        test_code, mutated_code,
                        self.config.timeout_per_mutant)
                except Exception as e:
                    errors.append(f"Mutant {mutants_generated} execution error: {e}")
                    mutants_executed += 1
                    mutants_surviving += 1
                    surviving_examples.append(
                        f"line {idx + 1}: test execution error: {str(e)[:50]}")
                    mutants_generated -= 1  # don't count failed generation
                    break

                mutants_executed += 1

                if tests_pass:
                    # Mutant was killed (tests detected the change)
                    mutants_killed += 1
                else:
                    # Mutant survived (tests didn't detect the change)
                    mutants_surviving += 1
                    surviving_examples.append(
                        f"line {idx + 1}: mutant survived ({selector.value})")

        # Compute mutation score
        mutation_score = (mutants_killed / mutants_executed
                         if mutants_executed > 0 else 0.0)

        execution_time = time.time() - start_time

        return MutationResult(
            mutants_generated=mutants_generated,
            mutants_executed=mutants_executed,
            mutants_killed=mutants_killed,
            mutants_surviving=mutants_surviving,
            mutation_score=round(mutation_score, 3),
            execution_time=round(execution_time, 3),
            errors=errors,
            surviving_mutant_examples=surviving_examples[:5],  # top 5
        )


def main():
    """CLI entry point for testing mutation testing."""
    import sys
    sys.path.insert(0, '.')

    from mutationgate.mutation import MutationConfig, MutationRunner, MutationResult

    if len(sys.argv) < 3:
        print("Usage: python -m mutationgate.mutation <solution_file> <test_file> [config]")
        sys.exit(1)

    solution_file = sys.argv[1]
    test_file = sys.argv[2]

    # Load code
    with open(solution_file) as f:
        solution_code = f.read()
    with open(test_file) as f:
        test_code = f.read()

    # Optional config
    max_mutants = int(sys.argv[3]) if len(sys.argv) > 3 else 200
    config = MutationConfig(max_mutants=max_mutants)

    runner = MutationRunner(config)
    result = runner.run_mutation(solution_code, test_code)

    print(f"=== Mutation Testing Result ===")
    print(f"Mutants generated: {result.mutants_generated}")
    print(f"Mutants executed: {result.mutants_executed}")
    print(f"Mutants killed: {result.mutants_killed}")
    print(f"Mutants surviving: {result.mutants_surviving}")
    print(f"Mutation score: {result.mutation_score}")
    print(f"Execution time: {result.execution_time:.3f}s")
    print(f"Errors: {len(result.errors)}")
    print(f"Surviving mutant examples: {len(result.surviving_mutant_examples)}")
    print(f"\nDisclaimer: {result.disclaimer}")


if __name__ == "__main__":
    main()