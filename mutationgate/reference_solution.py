"""Reference solution generation and validation for MutationGate."""

import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
import json


class GenerationMethod(Enum):
    TEMPLATE = "template"
    LLM = "llm"
    PR_REVERSAL = "pr_reversal"
    MANUAL = "manual"


class ValidationStatus(Enum):
    PASSED = "passed"
    FAILED = "failed"
    ERROR = "error"
    TIMEOUT = "timeout"


@dataclass
class ValidationResult:
    """Result of validating a reference solution."""
    status: ValidationStatus
    passed: bool
    test_output: str = ""
    error_output: str = ""
    return_code: int = -1
    execution_time: float = 0.0
    tests_run: int = 0
    tests_passed: int = 0
    tests_failed: int = 0
    errors: List[str] = field(default_factory=list)
    coverage: Optional[float] = None


@dataclass
class ReferenceSolution:
    """A reference solution for a task."""
    task_id: str
    solution_code: Dict[str, str]  # file_path -> content
    generation_method: GenerationMethod
    validation_result: Optional[ValidationResult] = None
    generation_metadata: Dict[str, Any] = field(default_factory=dict)
    attempts: int = 1
    generation_time: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "task_id": self.task_id,
            "solution_code": self.solution_code,
            "generation_method": self.generation_method.value,
            "validation_result": {
                "status": self.validation_result.status.value if self.validation_result else None,
                "passed": self.validation_result.passed if self.validation_result else False,
                "test_output": self.validation_result.test_output if self.validation_result else "",
                "error_output": self.validation_result.error_output if self.validation_result else "",
                "return_code": self.validation_result.return_code if self.validation_result else -1,
                "execution_time": self.validation_result.execution_time if self.validation_result else 0.0,
                "tests_run": self.validation_result.tests_run if self.validation_result else 0,
                "tests_passed": self.validation_result.tests_passed if self.validation_result else 0,
                "tests_failed": self.validation_result.tests_failed if self.validation_result else 0,
                "errors": self.validation_result.errors if self.validation_result else [],
                "coverage": self.validation_result.coverage if self.validation_result else None
            } if self.validation_result else None,
            "generation_metadata": self.generation_metadata,
            "attempts": self.attempts,
            "generation_time": self.generation_time
        }


class SandboxExecutor:
    """Executes code in an isolated temporary directory."""

    def __init__(self, timeout: int = 120):
        self.timeout = timeout

    def run_in_sandbox(self, repo_path: Path, solution_files: Dict[str, str],
                       test_command: List[str], extra_env: Optional[Dict[str, str]] = None) -> ValidationResult:
        """
        Run tests in a sandbox with the solution applied.

        Args:
            repo_path: Path to the original repository
            solution_files: Dict of file_path -> content to write
            test_command: Command to run tests (e.g., ["python", "-m", "pytest", "-v"])
            extra_env: Additional environment variables

        Returns:
            ValidationResult with test output and status
        """
        start_time = time.time()

        # Create temporary directory
        with tempfile.TemporaryDirectory(prefix="mutationgate_sandbox_") as tmpdir:
            sandbox_path = Path(tmpdir)

            # Copy repository to sandbox
            try:
                shutil.copytree(repo_path, sandbox_path, dirs_exist_ok=True)
            except Exception as e:
                return ValidationResult(
                    status=ValidationStatus.ERROR,
                    passed=False,
                    error_output=f"Failed to copy repo: {e}",
                    execution_time=time.time() - start_time
                )

            # Write solution files
            for file_path, content in solution_files.items():
                full_path = sandbox_path / file_path
                full_path.parent.mkdir(parents=True, exist_ok=True)
                full_path.write_text(content, encoding="utf-8")

            # Prepare environment
            env = os.environ.copy()
            env["PYTHONPATH"] = str(sandbox_path) + os.pathsep + env.get("PYTHONPATH", "")
            if extra_env:
                env.update(extra_env)

            # Run test command
            try:
                result = subprocess.run(
                    test_command,
                    cwd=str(sandbox_path),
                    capture_output=True,
                    text=True,
                    timeout=self.timeout,
                    env=env
                )

                execution_time = time.time() - start_time

                # Determine test framework from command
                test_framework = "pytest" if "pytest" in " ".join(test_command) else "unittest"
                tests_run, tests_passed, tests_failed = self._parse_test_output(result.stdout, test_framework)

                return ValidationResult(
                    status=ValidationStatus.PASSED if result.returncode == 0 else ValidationStatus.FAILED,
                    passed=result.returncode == 0,
                    test_output=result.stdout,
                    error_output=result.stderr,
                    return_code=result.returncode,
                    execution_time=execution_time,
                    tests_run=tests_run,
                    tests_passed=tests_passed,
                    tests_failed=tests_failed
                )

            except subprocess.TimeoutExpired:
                return ValidationResult(
                    status=ValidationStatus.TIMEOUT,
                    passed=False,
                    error_output=f"Test execution timed out after {self.timeout}s",
                    execution_time=time.time() - start_time
                )
            except Exception as e:
                return ValidationResult(
                    status=ValidationStatus.ERROR,
                    passed=False,
                    error_output=f"Execution error: {e}",
                    execution_time=time.time() - start_time
                )

    def _parse_test_output(self, output: str, test_framework: str = "pytest") -> tuple:
        """Parse test output to extract test counts."""
        tests_run = 0
        tests_passed = 0
        tests_failed = 0

        import re
        if test_framework == "pytest":
            passed_match = re.search(r'(\d+)\s+passed', output)
            failed_match = re.search(r'(\d+)\s+failed', output)
            error_match = re.search(r'(\d+)\s+error', output)

            if passed_match:
                tests_passed = int(passed_match.group(1))
            if failed_match:
                tests_failed = int(failed_match.group(1))
            if error_match:
                tests_failed += int(error_match.group(1))
        elif test_framework == "unittest":
            # unittest output: "Ran X tests in Ys" and "OK" or "FAILED (failures=N, errors=M)"
            run_match = re.search(r'Ran (\d+) test', output)
            failed_match = re.search(r'failures=(\d+)', output)
            error_match = re.search(r'errors=(\d+)', output)
            ok_match = re.search(r'\bOK\b', output)

            if run_match:
                tests_run = int(run_match.group(1))
            if failed_match:
                tests_failed += int(failed_match.group(1))
            if error_match:
                tests_failed += int(error_match.group(1))
            if ok_match:
                tests_passed = tests_run - tests_failed
            else:
                # If not OK, assume all non-failed/error are passed
                tests_passed = max(0, tests_run - tests_failed)

        tests_run = tests_passed + tests_failed
        return tests_run, tests_passed, tests_failed


class TemplateSolutionGenerator:
    """Generates reference solutions using templates for test tasks."""

    def __init__(self):
        pass

    def generate_for_test_task(self, task_spec, repo_metadata, repo_path: Path) -> ReferenceSolution:
        """
        Generate a reference solution for a test task.

        For test tasks, the "reference solution" is the existing implementation
        in the repository that the tests are meant to test.
        """
        start_time = time.time()

        # For test tasks, the reference solution is the existing code
        # in the files likely involved
        solution_code = {}

        for file_path in task_spec.files_likely_involved:
            full_path = repo_path / file_path
            if full_path.exists():
                solution_code[file_path] = full_path.read_text(encoding="utf-8")
            else:
                # File doesn't exist - this shouldn't happen for test tasks
                pass

        generation_time = time.time() - start_time

        return ReferenceSolution(
            task_id=task_spec.task_id,
            solution_code=solution_code,
            generation_method=GenerationMethod.TEMPLATE,
            generation_metadata={
                "source": "existing_repo_code",
                "files_copied": list(solution_code.keys())
            },
            attempts=1,
            generation_time=generation_time
        )

    def generate_minimal_implementation(self, task_spec, repo_metadata) -> ReferenceSolution:
        """
        Generate a minimal implementation that could satisfy the requirements.
        This is a template-based approach for when no existing code exists.
        """
        start_time = time.time()

        solution_code = {}

        # For each file likely involved, generate minimal stubs
        for file_path in task_spec.files_likely_involved:
            content = self._generate_file_stub(file_path, task_spec)
            solution_code[file_path] = content

        generation_time = time.time() - start_time

        return ReferenceSolution(
            task_id=task_spec.task_id,
            solution_code=solution_code,
            generation_method=GenerationMethod.TEMPLATE,
            generation_metadata={
                "source": "template_generated",
                "strategy": "minimal_stubs"
            },
            attempts=1,
            generation_time=generation_time
        )

    def _generate_file_stub(self, file_path: str, task_spec) -> str:
        """Generate a minimal stub for a Python file."""
        lines = [
            '"""Generated reference solution stub."""',
            "",
        ]

        # Add functions
        for func_name in task_spec.functions_likely_involved:
            lines.append(f"def {func_name}(*args, **kwargs):")
            lines.append(f'    """Stub for {func_name}."""')
            lines.append(f"    raise NotImplementedError('{func_name} not implemented')")
            lines.append("")

        # Add classes
        for class_name in task_spec.classes_likely_involved:
            lines.append(f"class {class_name}:")
            lines.append(f'    """Stub for {class_name}."""')
            lines.append("    pass")
            lines.append("")

        return "\n".join(lines)


class ReferenceSolutionGenerator:
    """Main generator coordinating different solution strategies."""

    def __init__(self, repo_path: str):
        self.repo_path = Path(repo_path)
        self.template_generator = TemplateSolutionGenerator()
        self.sandbox = SandboxExecutor()

    def generate_and_validate(self, task_spec, repo_metadata,
                              test_command: Optional[List[str]] = None,
                              max_retries: int = 3) -> ReferenceSolution:
        """
        Generate a reference solution and validate it.

        Args:
            task_spec: The task specification
            repo_metadata: Repository metadata
            test_command: Command to run tests (default: pytest)
            max_retries: Maximum retry attempts for generation

        Returns:
            ReferenceSolution with validation result
        """
        if test_command is None:
            test_command = ["python", "-m", "pytest", "-v", "--tb=short"]

        # Determine generation strategy based on task type
        if task_spec.task_type == "test":
            # For test tasks, use existing repo code
            solution = self.template_generator.generate_for_test_task(
                task_spec, repo_metadata, self.repo_path
            )
        else:
            # For feature tasks, generate minimal stubs (placeholder for LLM later)
            solution = self.template_generator.generate_minimal_implementation(
                task_spec, repo_metadata
            )

        # Validate the solution
        solution.validation_result = self.sandbox.run_in_sandbox(
            self.repo_path, solution.solution_code, test_command
        )

        # Retry logic for failed validations (only for LLM/template generated)
        attempt = 1
        while (not solution.validation_result.passed and
               attempt < max_retries and
               solution.generation_method != GenerationMethod.TEMPLATE or
               (solution.generation_method == GenerationMethod.TEMPLATE and
                solution.generation_metadata.get("source") == "template_generated")):

            attempt += 1
            solution.attempts = attempt

            # For template-generated, we don't retry (it's deterministic)
            if solution.generation_method == GenerationMethod.TEMPLATE:
                break

            # In future: LLM retry with error feedback
            # solution = self._retry_with_feedback(solution, task_spec, repo_metadata)

        return solution

    def validate_existing_solution(self, task_spec, test_command: Optional[List[str]] = None) -> ValidationResult:
        """Validate that the existing repository code passes tests."""
        if test_command is None:
            test_command = ["python", "-m", "pytest", "-v", "--tb=short"]

        # Empty solution_code means we use the repo as-is
        return self.sandbox.run_in_sandbox(self.repo_path, {}, test_command)


def main():
    """CLI entry point for testing reference solution generation."""
    import sys
    sys.path.insert(0, '.')

    from mutationgate.ingestion import RepositoryIngestor
    from mutationgate.specification import TaskSpecBuilder

    if len(sys.argv) < 2:
        print("Usage: python -m mutationgate.reference_solution <repo_path> [candidate_index]")
        sys.exit(1)

    repo_path = sys.argv[1]
    candidate_index = int(sys.argv[2]) if len(sys.argv) > 2 else 0

    # Ingest and build spec
    ingestor = RepositoryIngestor()
    metadata = ingestor.ingest_repository(repo_path)
    candidates = ingestor.extract_candidate_tasks(metadata)

    if candidate_index >= len(candidates):
        print(f"Candidate index {candidate_index} out of range")
        sys.exit(1)

    builder = TaskSpecBuilder(repo_path)
    spec = builder.build_from_candidate(candidates[candidate_index], metadata)

    print(f"Building reference solution for: {spec.title}")

    # Generate and validate
    generator = ReferenceSolutionGenerator(repo_path)
    solution = generator.generate_and_validate(spec, metadata)

    print(f"\n=== Reference Solution ===")
    print(f"Task ID: {solution.task_id}")
    print(f"Method: {solution.generation_method.value}")
    print(f"Files: {list(solution.solution_code.keys())}")
    print(f"Attempts: {solution.attempts}")
    print(f"Generation time: {solution.generation_time:.3f}s")

    if solution.validation_result:
        vr = solution.validation_result
        print(f"\nValidation: {vr.status.value}")
        print(f"Passed: {vr.passed}")
        print(f"Tests run: {vr.tests_run}, Passed: {vr.tests_passed}, Failed: {vr.tests_failed}")
        print(f"Execution time: {vr.execution_time:.3f}s")
        if vr.error_output:
            print(f"Errors: {vr.error_output[:500]}")

    # Save output
    output_path = Path("reference_solution_output.json")
    output_path.write_text(json.dumps(solution.to_dict(), indent=2))
    print(f"\nOutput saved to {output_path}")


if __name__ == "__main__":
    main()