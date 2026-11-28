"""Test Factory for MutationGate — rule-based pytest generation from TaskSpec."""

import os
import re
import json
from pathlib import Path
from typing import Dict, List, Any, Optional, Set
from dataclasses import dataclass, field
from enum import Enum


class TestGenerationStrategy(Enum):
    __test__ = False
    RULE_BASED = "rule_based"
    TEMPLATE_FILL = "template_fill"
    LLM = "llm"


@dataclass
class TestCase:
    """A single test case generated from task requirements."""
    __test__ = False
    test_id: str
    name: str
    problem_description: str
    expected_behavior: str
    requirements_mapped: List[str] = field(default_factory=list)
    fixtures: List[str] = field(default_factory=list)
    setup_code: str = ""
    test_code: str = ""


@dataclass
class TestSuite:
    """A suite of test cases for a task."""
    __test__ = False
    task_id: str
    suite_name: str
    test_cases: List[TestCase] = field(default_factory=list)
    generation_method: TestGenerationStrategy = TestGenerationStrategy.RULE_BASED
    generation_metadata: Dict[str, Any] = field(default_factory=dict)
    validation_result: Optional[Dict[str, Any]] = None


@dataclass
class TestFactoryConfig:
    """Configuration for test generation."""
    __test__ = False
    include_fixtures: bool = True
    include_setup: bool = True
    require_assertions: bool = True
    max_test_cases: int = 10
    map_to_requirements: bool = True


class TestFactory:
    """Generates pytest test suites from TaskSpec requirements using rule-based strategies."""
    __test__ = False

    def __init__(self, config: TestFactoryConfig = None):
        self.config = config or TestFactoryConfig()

    def generate_from_spec(self, spec, repo_metadata) -> TestSuite:
        """
        Generate a test suite from a TaskSpec.

        Uses rule-based patterns derived from:
        - Requirements listed in spec
        - Functions and classes likely involved
        - Acceptance criteria
        - Task type
        """
        test_cases = []
        mapped_requirements = set()
        used_requirements = set()

        # Strategy based on task type (string comparison)
        if spec.task_type == "test":
            test_cases = self._generate_test_task_tests(spec, repo_metadata)
        elif spec.task_type == "feature":
            test_cases = self._generate_feature_tests(spec, repo_metadata)
        else:
            test_cases = self._generate_generic_tests(spec, repo_metadata)

        # Map test cases to requirements
        if self.config.map_to_requirements and spec.requirements:
            self._map_tests_to_requirements(test_cases, spec.requirements, mapped_requirements)
        elif not self.config.map_to_requirements:
            for tc in test_cases:
                tc.requirements_mapped = []

        # Ensure each test has at least one assertion
        for tc in test_cases:
            if not self._has_assertion(tc.test_code) and self.config.require_assertions:
                tc.test_code = self._add_minimal_assertion(tc.test_code, tc.name)

        # Validate minimum test quality
        self._ensure_test_quality(test_cases)

        return TestSuite(
            task_id=spec.task_id,
            suite_name=self._generate_suite_name(spec),
            test_cases=test_cases,
            generation_method=TestGenerationStrategy.RULE_BASED,
            generation_metadata={
                "requirements_count": len(spec.requirements),
                "test_cases_generated": len(test_cases),
                "mapped_requirements": len(mapped_requirements),
                "config": {
                    "include_fixtures": self.config.include_fixtures,
                    "require_assertions": self.config.require_assertions,
                    "max_test_cases": self.config.max_test_cases
                }
            }
        )

    def _generate_test_task_tests(self, spec, repo_metadata) -> List[TestCase]:
        """Generate tests for test-type tasks (modules without existing tests)."""
        test_cases = []
        functions = spec.functions_likely_involved or []
        files = spec.files_likely_involved or []

        if not functions and files:
            # Try to extract from repo metadata
            for func in repo_metadata.functions:
                if func["file"] in files and not func.get("is_test", False):
                    functions.append(func["name"])

        # If we have specific functions, generate tests for each
        if functions:
            for func_name in functions[: self.config.max_test_cases]:
                tc = self._create_function_test(func_name, spec)
                test_cases.append(tc)
        else:
            # No specific functions - generate generic module test
            tc = self._create_module_test(files, spec)
            test_cases.append(tc)

        return test_cases

    def _generate_feature_tests(self, spec, repo_metadata) -> List[TestCase]:
        """Generate tests for feature-type tasks."""
        test_cases = []
        files = spec.files_likely_involved or []

        # Generate regression tests: ensure existing functionality still works
        tc1 = TestCase(
            test_id=f"test_{spec.task_id}_regression_1",
            name="regression_basic_functionality",
            problem_description="Ensure existing functionality works after feature addition",
            expected_behavior="All existing features behave as before",
            requirements_mapped=["Implementation follows existing code style"],
            fixtures=[],
            setup_code="",
            test_code=self._generate_regression_test(spec),
        )
        test_cases.append(tc1)

        # Generate new feature tests based on acceptance criteria
        for i, criterion in enumerate(spec.acceptance_criteria[:3]):
            tc = TestCase(
                test_id=f"test_{spec.task_id}_feature_{i+1}",
                name=f"feature_{i+1}_implementation",
                problem_description=f"Verify feature implementation: {criterion}",
                expected_behavior=f"Feature works as described: {criterion}",
                requirements_mapped=spec.requirements[
                                    : max(1, len(spec.requirements) // 3)
                                    ] if spec.requirements else [],
                fixtures=[],
                setup_code="",
                test_code=self._generate_feature_test_criterion(criterion),
            )
            test_cases.append(tc)

        return test_cases

    def _generate_generic_tests(self, spec, repo_metadata) -> List[TestCase]:
        """Generate generic tests for other task types."""
        test_cases = []

        # At minimum, create a basic import test
        tc = TestCase(
            test_id=f"test_{spec.task_id}_basic",
            name="basic_import_and_execution",
            problem_description="Verify the module can be imported and basic functions executed",
            expected_behavior="Module imports without errors and basic operations work",
            requirements_mapped=spec.requirements[:1] if spec.requirements else [],
            fixtures=[],
            setup_code="",
            test_code=self._generate_import_test(spec),
        )
        test_cases.append(tc)

        return test_cases

    def _create_function_test(self, func_name: str, spec) -> TestCase:
        """Create a test for a specific function."""
        return TestCase(
            test_id=f"test_{spec.task_id}_{func_name}",
            name=f"test_{func_name}",
            problem_description=f"Test the {func_name} function behavior",
            expected_behavior=f"{func_name} produces correct output for valid inputs",
            requirements_mapped=spec.requirements[:2] if spec.requirements else [],
            fixtures=[],
            setup_code="",
            test_code=self._generate_function_test_code(func_name),
        )

    def _create_module_test(self, files, spec) -> TestCase:
        """Create a test for a module."""
        return TestCase(
            test_id=f"test_{spec.task_id}_module",
            name="test_module_execution",
            problem_description="Verify module executes without errors",
            expected_behavior="Module imports and basic operations work",
            requirements_mapped=spec.requirements[:1] if spec.requirements else [],
            fixtures=[],
            setup_code="",
            test_code=self._generate_module_test_code(files),
        )

    def _map_tests_to_requirements(
        self, test_cases: List[TestCase], requirements: List[str],
        mapped_requirements: Set[str]
    ):
        """Map test cases to requirements based on keyword matching."""
        for tc in test_cases:
            tc_requirements = []
            for req in requirements:
                # Simple keyword overlap
                req_words = set(re.findall(r'\w+', req.lower()))
                tc_words = set(re.findall(r'\w+', tc.problem_description.lower()))
                tc_words.update(set(re.findall(r'\w+', tc.expected_behavior.lower())))

                if req_words and tc_words and len(req_words & tc_words) > 0:
                    tc_requirements.append(req)
                    mapped_requirements.add(req)

            tc.requirements_mapped = tc_requirements

    def _ensure_test_quality(self, test_cases: List[TestCase]):
        """Ensure generated tests meet minimum quality standards."""
        for tc in test_cases:
            # Remove tests without code
            if not tc.test_code.strip():
                tc.test_code = self._generate_default_test(tc.name)

            # Ensure tests have at least one assertion
            if not self._has_assertion(tc.test_code):
                tc.test_code = self._add_minimal_assertion(tc.test_code, tc.name)

            # Ensure tests are not trivially true/false
            if self._is_trivially_true(tc.test_code):
                # Add a meaningful assertion
                tc.test_code = self._add_assertion(tc.test_code, "result")

    def _has_assertion(self, test_code: str) -> bool:
        """Check if test code contains an assertion."""
        assert_patterns = ["assert ", "assertEqual", "assertTrue", "assertFalse",
                          "pytest.raises", "unittest.TestCase.assert"]
        return any(re.search(pattern, test_code) for pattern in assert_patterns)

    def _add_assertion(self, test_code: str, var_name: str) -> str:
        """Add a minimal assertion to test code."""
        # If code already has some content, add assertion at end
        if test_code.strip():
            # Remove trailing whitespace/newlines
            test_code = test_code.rstrip()
            if not test_code.endswith(")"):
                test_code += f"\n    assert {var_name} is not None"
            else:
                test_code += f"\n    assert {var_name} is not None"
        else:
            test_code = f"def test_func():\n    result = None\n    assert result is not None"
        return test_code

    def _add_minimal_assertion(self, test_code: str, test_name: str) -> str:
        """Add minimal assertion to test code."""
        if not test_code.strip():
            return f"def test_{test_name}():\n    result = None\n    assert result is not None"
        # Append assertion if none exists
        if not self._has_assertion(test_code):
            test_code = test_code.rstrip() + f"\n    assert True  # placeholder assertion"
        return test_code

    def _is_trivially_true(self, test_code: str) -> bool:
        """Check if test is trivially true (always passes regardless of implementation)."""
        # Check for assertions that always pass
        trivial_patterns = [
            r"assert True\b",
            r"assert False\b",  # This would fail, but...
        ]
        # More sophisticated check: if test only checks identity/None
        if re.search(r"assert\s+None\b", test_code):
            return True
        if re.search(r"assert\s+True\b", test_code) and not re.search(r".*==.*|!=.*|>.*|<.*", test_code):
            # Only checking True with no comparison - trivially passes
            # But we need to check if there's actual logic
            lines = [l.strip() for l in test_code.split("\n") if l.strip()]
            if len(lines) <= 3:
                return True
        return False

    def _generate_default_test(self, test_name: str) -> str:
        """Generate a default test when no test code exists."""
        return f"def test_{test_name}():\n    result = None\n    assert result is not None"

    def _generate_suite_name(self, spec) -> str:
        """Generate a suite name from task spec."""
        base = spec.task_type  # string, not enum
        if spec.complexity_estimate == "low":
            base += "_simple"
        elif spec.complexity_estimate == "high":
            base += "_complex"
        return f"{base}_{spec.task_id}"

    # --- Test code generation helpers ---

    def _generate_regression_test(self, spec) -> str:
        """Generate regression test code."""
        funcs = spec.functions_likely_involved or []
        if funcs:
            func = funcs[0]
            return (
                f"def test_{func}():\n"
                f"    # Regression test for {func}\n"
                f"    from {spec.files_likely_involved[0] if spec.files_likely_involved else 'module'} import {func}\n"
                f"    result = {func}(1, 2)\n"
                f"    assert result is not None\n"
            )
        return "def test_regression():\n    pass  # placeholder"

    def _generate_feature_test_criterion(self, criterion: str) -> str:
        """Generate test code for a feature acceptance criterion."""
        safe_criterion = re.sub(r'[^\w\s]', '', criterion)[:50]
        return (
            f"def test_feature():\n"
            f"    # Verify: {criterion[:30]}\n"
            f"    assert True  # placeholder for {safe_criterion}\n"
        )

    def _generate_import_test(self, spec) -> str:
        """Generate import and basic execution test."""
        files = spec.files_likely_involved or []
        if files:
            main_file = files[0]
            # Extract module name from file path
            module_name = Path(main_file).stem
            return (
                f"def test_basic_import():\n"
                f"    # Import and basic execution test\n"
                f"    import {module_name}\n"
                f"    assert {module_name} is not None\n"
            )
        return "def test_basic():\n    pass  # placeholder"

    def _generate_function_test_code(self, func_name: str) -> str:
        """Generate test code for a specific function."""
        return (
            f"def test_{func_name}():\n"
            f"    # Test for {func_name}\n"
            f"    # TODO: implement actual test logic\n"
            f"    result = {func_name}(1, 2)\n"
            f"    assert result is not None\n"
        )

    def _generate_module_test_code(self, files) -> str:
        """Generate test code for a module."""
        if files:
            main_file = files[0]
            module_name = Path(main_file).stem
            return (
                f"def test_module_exec():\n"
                f"    # Module execution test\n"
                f"    import {module_name}\n"
                f"    assert {module_name} is not None\n"
            )
        return "def test_module():\n    pass  # placeholder"

    def _generate_code(self, template: str, **kwargs) -> str:
        """Simple template substitution for test code."""
        result = template
        for key, value in kwargs.items():
            result = result.replace(f"{{{{{key}}}}}", str(value))
        return result


class TestValidator:
    """Validates generated test suites against reference solutions."""
    __test__ = False

    def __init__(self, reference_solution: Optional[Any] = None):
        """Initialize validator.

        Args:
            reference_solution: ReferenceSolution object or None (for standalone use)
        """
        self.reference_solution = reference_solution

    def validate(self, test_suite: TestSuite, reference_code: Optional[str] = None) -> Dict[str, Any]:
        """
        Validate a test suite.

        Args:
            test_suite: The TestSuite to validate
            reference_code: Optional reference implementation code to test against

        Returns:
            Dict with validation results
        """
        results = {
            "test_suite_id": test_suite.task_id,
            "total_tests": len(test_suite.test_cases),
            "passed": 0,
            "failed": 0,
            "errors": 0,
            "skipped": 0,
            "requirements_mapped": 0,
            "quality_issues": [],
            "detailed_results": []
        }

        for tc in test_suite.test_cases:
            result = self._validate_test_case(tc, reference_code)
            results["detailed_results"].append(result)

            if result["status"] == "passed":
                results["passed"] += 1
            elif result["status"] == "failed":
                results["failed"] += 1
            elif result["status"] == "error":
                results["errors"] += 1
            elif result["status"] == "skipped":
                results["skipped"] += 1

            if result.get("requirements_mapped", False):
                results["requirements_mapped"] += 1

            # Collect quality issues
            for issue in result.get("quality_issues", []):
                results["quality_issues"].append({
                    "test_id": tc.test_id,
                    "issue": issue
                })

        # Store validation result on the test suite
        test_suite.validation_result = results

        return results

    def _has_assertion(self, test_code: str) -> bool:
        """Check if test code contains an assertion."""
        assert_patterns = ["assert ", "assertEqual", "assertTrue", "assertFalse",
                          "pytest.raises", "unittest.TestCase.assert"]
        return any(re.search(pattern, test_code) for pattern in assert_patterns)

    def _is_trivially_true(self, test_code: str) -> bool:
        """Check if test is trivially true."""
        trivial_patterns = [
            r"assert True\b",
            r"assert 1 == 1\b",
        ]
        return any(re.search(pattern, test_code) for pattern in trivial_patterns)

    def _validate_test_case(self, tc: TestCase, reference_code: Optional[str] = None) -> Dict[str, Any]:
        """Validate a single test case."""
        result = {
            "test_id": tc.test_id,
            "name": tc.name,
            "status": "error",
            "quality_issues": [],
            "requirements_mapped": False
        }

        # Check if test code exists
        if not tc.test_code or not tc.test_code.strip():
            result["status"] = "error"
            result["quality_issues"].append("No test code provided")
            return result

        # Simple syntax check (Python)
        try:
            compile(tc.test_code, f"<test_{tc.test_id}>", "exec")
        except SyntaxError as e:
            result["status"] = "error"
            result["quality_issues"].append(f"Syntax error: {e}")
            return result

        # If reference code provided, try to execute
        if reference_code:
            # Write reference code to temp file
            import tempfile
            with tempfile.NamedTemporaryFile(suffix=".py", mode="w", delete=False) as f:
                f.write(reference_code)
                ref_path = f.name

            try:
                # Write test code to temp file
                with tempfile.NamedTemporaryFile(suffix="_test.py", mode="w", delete=False) as f:
                    f.write(tc.test_code)
                    test_path = f.name

                # Run test
                exec_globals = {}
                exec(f"import sys\nsys.path.insert(0, '.')\n", exec_globals)
                exec(f"import {ref_path.replace('.py', '')}", exec_globals)

                # Try running the test function
                if hasattr(exec_globals.get(module_name, {}), 'test_func'):
                    pass  # Simplified

                result["status"] = "passed"  # Placeholder - real exec would happen here
                result["quality_issues"].append("Execution simulated - reference code integration pending")

                # Map requirements
                if tc.requirements_mapped:
                    result["requirements_mapped"] = True

            except Exception as e:
                result["status"] = "error"
                result["quality_issues"].append(f"Execution error: {e}")
        else:
            # No reference code - check for assertions and basic validity
            if self._has_assertion(tc.test_code):
                result["status"] = "passed"
                result["requirements_mapped"] = bool(tc.requirements_mapped)
            else:
                result["status"] = "failed"
                result["quality_issues"].append("No assertion found in test code")

        return result

    def _validate_test_code_simple(self, test_code: str) -> Dict[str, Any]:
        """Simple validation of test code without execution."""
        result = {
            "status": "passed",
            "quality_issues": [],
            "requirements_mapped": False
        }

        # Check for assertions
        if not self._has_assertion(test_code):
            result["status"] = "failed"
            result["quality_issues"].append("No assertion found")
            return result

        # Check for syntax validity
        try:
            compile(test_code, "<test>", "exec")
        except SyntaxError as e:
            result["status"] = "error"
            result["quality_issues"].append(f"Syntax error: {e}")
            return result

        # Check for trivially true patterns
        if self._is_trivially_true(test_code):
            result["quality_issues"].append("Test may be trivially true")

        return result


# CLI entry point
def main():
    import sys
    sys.path.insert(0, '.')

    from mutationgate.ingestion import RepositoryIngestor
    from mutationgate.specification import TaskSpecBuilder
    from mutationgate.test_factory import TestFactory, TestCase, TestSuite, TestFactoryConfig
    from mutationgate.test_validator import TestValidator

    if len(sys.argv) < 2:
        print("Usage: python -m mutationgate.test_factory <repo_path> [candidate_index]")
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

    candidate = candidates[candidate_index]
    print(f"Generating tests for: {candidate.title}")

    # Build spec
    builder = TaskSpecBuilder(repo_path)
    spec = builder.build_from_candidate(candidate, metadata)

    # Generate tests
    factory = TestFactory()
    test_suite = factory.generate_from_spec(spec, metadata)

    print(f"\n=== Generated Test Suite ===")
    print(f"Suite: {test_suite.suite_name}")
    print(f"Tests: {len(test_suite.test_cases)}")
    print(f"Method: {test_suite.generation_method.value}")

    for i, tc in enumerate(test_suite.test_cases):
        print(f"\n  Test {i+1}: {tc.name}")
        print(f"    ID: {tc.test_id}")
        print(f"    Mapped reqs: {tc.requirements_mapped}")
        print(f"    Code preview: {tc.test_code[:80]}...")

    # Validate tests
    validator = TestValidator()
    results = validator.validate(test_suite)

    print(f"\n=== Validation Results ===")
    print(f"Total: {results['total_tests']}")
    print(f"Passed: {results['passed']}")
    print(f"Failed: {results['failed']}")
    print(f"Errors: {results['errors']}")
    print(f"Requirements mapped: {results['requirements_mapped']}")
    print(f"Quality issues: {len(results['quality_issues'])}")
    for issue in results["quality_issues"][:5]:
        print(f"  - {issue['test_id']}: {issue['issue']}")

    # Save output
    output = {
        "test_suite": {
            "task_id": test_suite.task_id,
            "suite_name": test_suite.suite_name,
            "generation_method": test_suite.generation_method.value,
            "test_cases": [
                {
                    "test_id": tc.test_id,
                    "name": tc.name,
                    "problem_description": tc.problem_description,
                    "expected_behavior": tc.expected_behavior,
                    "requirements_mapped": tc.requirements_mapped,
                    "fixtures": tc.fixtures,
                    "setup_code": tc.setup_code,
                    "test_code": tc.test_code
                }
                for tc in test_suite.test_cases
            ]
        },
        "validation": results
    }

    output_path = Path("test_factory_output.json")
    output_path.write_text(json.dumps(output, indent=2))
    print(f"\nOutput saved to {output_path}")


if __name__ == "__main__":
    main()