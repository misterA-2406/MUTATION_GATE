"""Task specification and validation for MutationGate."""

import os
import re
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from enum import Enum
import json


class ValidationSeverity(Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass
class ValidationIssue:
    """A validation issue found during task spec validation."""
    severity: ValidationSeverity
    code: str
    message: str
    field: str
    suggestion: Optional[str] = None


@dataclass
class TaskSpec:
    """A well-defined coding challenge specification derived from a candidate task."""

    # Core identification
    task_id: str
    title: str

    # Repository context
    repository_context: str
    repository_path: str
    repository_name: str

    # Problem definition
    problem_description: str
    existing_behavior: str
    expected_behavior: str

    # Requirements & acceptance
    requirements: List[str] = field(default_factory=list)
    acceptance_criteria: List[str] = field(default_factory=list)

    # Technical details
    files_likely_involved: List[str] = field(default_factory=list)
    functions_likely_involved: List[str] = field(default_factory=list)
    classes_likely_involved: List[str] = field(default_factory=list)

    # Constraints & validation
    constraints: List[str] = field(default_factory=list)
    validation_requirements: List[str] = field(default_factory=list)

    # Metadata
    task_type: str = "feature"  # feature, bugfix, refactor, test
    complexity_estimate: str = "medium"  # low, medium, high
    metadata: Dict[str, Any] = field(default_factory=dict)

    # Validation results
    validation_issues: List[ValidationIssue] = field(default_factory=list)
    is_validated: bool = False
    validation_passed: bool = False

    def add_validation_issue(self, issue: ValidationIssue):
        """Add a validation issue."""
        self.validation_issues.append(issue)

    def has_errors(self) -> bool:
        """Check if any validation errors exist."""
        return any(issue.severity == ValidationSeverity.ERROR for issue in self.validation_issues)

    def has_warnings(self) -> bool:
        """Check if any validation warnings exist."""
        return any(issue.severity == ValidationSeverity.WARNING for issue in self.validation_issues)

    def get_errors(self) -> List[ValidationIssue]:
        """Get all error-level issues."""
        return [i for i in self.validation_issues if i.severity == ValidationSeverity.ERROR]

    def get_warnings(self) -> List[ValidationIssue]:
        """Get all warning-level issues."""
        return [i for i in self.validation_issues if i.severity == ValidationSeverity.WARNING]


class TaskSpecValidator:
    """Validates a TaskSpec for completeness, clarity, and solvability."""

    def __init__(self, repo_path: Optional[str] = None):
        self.repo_path = Path(repo_path) if repo_path else None

    def validate(self, spec: TaskSpec) -> TaskSpec:
        """
        Run all validation checks on a TaskSpec.

        Returns the spec with validation_issues populated and validation_passed set.
        """
        spec.validation_issues = []

        # Run all validation checks
        self._check_required_fields(spec)
        self._check_ambiguity(spec)
        self._check_scope(spec)
        self._check_repository_grounding(spec)
        self._check_solvability(spec)
        self._check_consistency(spec)
        self._check_testability(spec)

        # Determine overall validation result
        spec.is_validated = True
        spec.validation_passed = not spec.has_errors()

        return spec

    def _check_required_fields(self, spec: TaskSpec):
        """Check that all required fields are present and non-empty."""
        required_fields = [
            ("task_id", spec.task_id),
            ("title", spec.title),
            ("problem_description", spec.problem_description),
            ("existing_behavior", spec.existing_behavior),
            ("expected_behavior", spec.expected_behavior),
            ("repository_context", spec.repository_context),
        ]

        for field_name, value in required_fields:
            if not value or not str(value).strip():
                spec.add_validation_issue(ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    code="MISSING_REQUIRED_FIELD",
                    message=f"Required field '{field_name}' is empty",
                    field=field_name,
                    suggestion=f"Provide a meaningful {field_name}"
                ))

        # Check lists have content
        if not spec.requirements:
            spec.add_validation_issue(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                code="EMPTY_REQUIREMENTS",
                message="No requirements specified",
                field="requirements",
                suggestion="Add at least one functional requirement"
            ))

        if not spec.acceptance_criteria:
            spec.add_validation_issue(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                code="EMPTY_ACCEPTANCE_CRITERIA",
                message="No acceptance criteria specified",
                field="acceptance_criteria",
                suggestion="Add measurable acceptance criteria"
            ))

        if not spec.files_likely_involved:
            spec.add_validation_issue(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                code="EMPTY_FILES_INVOLVED",
                message="No files listed as likely involved",
                field="files_likely_involved",
                suggestion="List files that will likely need modification"
            ))

    def _check_ambiguity(self, spec: TaskSpec):
        """Check for ambiguous language in problem description and requirements."""
        ambiguous_patterns = [
            (r"\b(some|several|a few|many)\b", "Vague quantifier"),
            (r"\b(better|improved|enhanced|optimized)\b", "Subjective quality term"),
            (r"\b(fast|quick|efficient|performant)\b", "Unmeasurable performance term"),
            (r"\b(user[- ]friendly|intuitive|easy to use)\b", "Subjective usability term"),
            (r"\b(etc\.?|and so on)\b", "Open-ended requirement"),
            (r"\b(probably|might|could|may)\b", "Uncertain language"),
        ]

        text_to_check = " ".join([
            spec.problem_description,
            spec.expected_behavior,
            " ".join(spec.requirements),
            " ".join(spec.acceptance_criteria)
        ])

        for pattern, issue_type in ambiguous_patterns:
            matches = re.findall(pattern, text_to_check, re.IGNORECASE)
            if matches:
                spec.add_validation_issue(ValidationIssue(
                    severity=ValidationSeverity.WARNING,
                    code="AMBIGUOUS_LANGUAGE",
                    message=f"Ambiguous language detected: {issue_type} - '{matches[0]}'",
                    field="problem_description",
                    suggestion=f"Replace vague terms with specific, measurable requirements"
                ))

    def _check_scope(self, spec: TaskSpec):
        """Check that task scope is appropriate (not too broad/narrow)."""
        # Check number of files involved
        num_files = len(spec.files_likely_involved)
        if num_files == 0:
            spec.add_validation_issue(ValidationIssue(
                severity=ValidationSeverity.ERROR,
                code="NO_FILES_INVOLVED",
                message="No files listed as likely involved",
                field="files_likely_involved"
            ))
        elif num_files > 10:
            spec.add_validation_issue(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                code="SCOPE_TOO_BROAD",
                message=f"Task involves {num_files} files - may be too broad for a single task",
                field="files_likely_involved",
                suggestion="Consider breaking into smaller tasks"
            ))

        # Check requirements count
        num_reqs = len(spec.requirements)
        if num_reqs == 0:
            spec.add_validation_issue(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                code="NO_REQUIREMENTS",
                message="No requirements specified",
                field="requirements"
            ))
        elif num_reqs > 15:
            spec.add_validation_issue(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                code="TOO_MANY_REQUIREMENTS",
                message=f"Task has {num_reqs} requirements - may be too complex",
                field="requirements",
                suggestion="Consider splitting into multiple tasks"
            ))

        # Check if problem and expected behavior are substantially different
        if spec.problem_description.strip() == spec.expected_behavior.strip():
            spec.add_validation_issue(ValidationIssue(
                severity=ValidationSeverity.ERROR,
                code="PROBLEM_EQUALS_EXPECTED",
                message="Problem description and expected behavior are identical",
                field="expected_behavior",
                suggestion="Expected behavior should describe the desired outcome, not restate the problem"
            ))

    def _check_repository_grounding(self, spec: TaskSpec):
        """Check that task is grounded in actual repository structure."""
        if not self.repo_path or not self.repo_path.exists():
            spec.add_validation_issue(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                code="REPO_NOT_AVAILABLE",
                message="Repository path not available for grounding verification",
                field="repository_context"
            ))
            return

        # Verify files exist
        for file_path in spec.files_likely_involved:
            full_path = self.repo_path / file_path
            if not full_path.exists():
                spec.add_validation_issue(ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    code="FILE_NOT_FOUND",
                    message=f"File '{file_path}' does not exist in repository",
                    field="files_likely_involved",
                    suggestion="Verify file paths match repository structure"
                ))

        # Verify at least one file is a Python file
        py_files = [f for f in spec.files_likely_involved if f.endswith('.py')]
        if not py_files:
            spec.add_validation_issue(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                code="NO_PYTHON_FILES",
                message="No Python files in files_likely_involved",
                field="files_likely_involved",
                suggestion="Ensure task involves Python code changes"
            ))

    def _check_solvability(self, spec: TaskSpec):
        """Check that the task appears solvable given the context."""
        # Check if expected behavior is achievable
        if len(spec.expected_behavior.strip()) < 20:
            spec.add_validation_issue(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                code="EXPECTED_BEHAVIOR_TOO_BRIEF",
                message="Expected behavior description is very brief",
                field="expected_behavior",
                suggestion="Provide more detail on what the solution should do"
            ))

        # Check if constraints are reasonable
        for constraint in spec.constraints:
            if "not" in constraint.lower() and "use" in constraint.lower():
                # Negative constraints like "don't use X" - verify alternative exists
                pass  # Could be expanded

        # Check if validation requirements are testable
        untestable_keywords = ["user satisfaction", "code quality", "maintainability", "readability"]
        for req in spec.validation_requirements:
            for keyword in untestable_keywords:
                if keyword in req.lower():
                    spec.add_validation_issue(ValidationIssue(
                        severity=ValidationSeverity.WARNING,
                        code="UNTESTABLE_VALIDATION",
                        message=f"Validation requirement may not be automatically testable: '{keyword}'",
                        field="validation_requirements",
                        suggestion="Use objectively measurable validation criteria"
                    ))

    def _check_consistency(self, spec: TaskSpec):
        """Check internal consistency of the task spec."""
        # Check that acceptance criteria align with requirements
        if spec.requirements and spec.acceptance_criteria:
            # Simple check: each requirement should have at least one related criterion
            # This is a heuristic - full semantic matching would need NLP
            if len(spec.acceptance_criteria) < len(spec.requirements) / 2:
                spec.add_validation_issue(ValidationIssue(
                    severity=ValidationSeverity.WARNING,
                    code="CRITERIA_REQUIREMENTS_MISMATCH",
                    message=f"Only {len(spec.acceptance_criteria)} criteria for {len(spec.requirements)} requirements",
                    field="acceptance_criteria",
                    suggestion="Ensure each requirement has at least one acceptance criterion"
                ))

        # Check complexity estimate matches scope
        if spec.complexity_estimate == "low" and len(spec.files_likely_involved) > 3:
            spec.add_validation_issue(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                code="COMPLEXITY_MISMATCH",
                message="Low complexity estimate but many files involved",
                field="complexity_estimate",
                suggestion="Review complexity estimate"
            ))

        if spec.complexity_estimate == "high" and len(spec.files_likely_involved) <= 1:
            spec.add_validation_issue(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                code="COMPLEXITY_MISMATCH",
                message="High complexity estimate but only one file involved",
                field="complexity_estimate",
                suggestion="Review complexity estimate"
            ))

    def _check_testability(self, spec: TaskSpec):
        """Check that the task can be validated through testing."""
        # Check if acceptance criteria are testable
        testable_patterns = [
            r"test.*pass",
            r"assert",
            r"pytest",
            r"output.*equal",
            r"return.*value",
            r"raise.*error",
            r"exception",
        ]

        untestable_criteria = []
        for criterion in spec.acceptance_criteria:
            is_testable = any(re.search(p, criterion, re.IGNORECASE) for p in testable_patterns)
            if not is_testable and len(criterion) > 10:
                untestable_criteria.append(criterion)

        if untestable_criteria and len(untestable_criteria) == len(spec.acceptance_criteria):
            spec.add_validation_issue(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                code="CRITERIA_NOT_TESTABLE",
                message="Acceptance criteria may not be automatically testable",
                field="acceptance_criteria",
                suggestion="Frame criteria as observable, testable outcomes"
            ))


class TaskSpecBuilder:
    """Builds a TaskSpec from a CandidateTask and repository metadata."""

    def __init__(self, repo_path: str):
        self.repo_path = Path(repo_path)
        self.validator = TaskSpecValidator(repo_path)

    def build_from_candidate(self, candidate, repo_metadata) -> TaskSpec:
        """
        Build a TaskSpec from a CandidateTask and RepoMetadata.

        This is a rule-based transformation. In future milestones, LLM enhancement
        can be added here.
        """
        # Determine files likely involved
        files_involved = list(candidate.files_involved)
        if not files_involved and repo_metadata.python_files:
            # Default to main module files
            files_involved = [f for f in repo_metadata.python_files
                            if not f.startswith("test_") and "test" not in f.split(os.sep)][:3]

        # Extract functions and classes from those files
        functions_involved = []
        classes_involved = []

        for func in repo_metadata.functions:
            if func["file"] in files_involved and not func.get("is_test", False):
                functions_involved.append(func["name"])

        for cls in repo_metadata.classes:
            if cls["file"] in files_involved:
                classes_involved.append(cls["name"])

        # Build problem description based on task type
        if candidate.task_type == "test":
            problem_desc = (
                f"The module(s) {', '.join(files_involved)} lack dedicated test coverage. "
                f"Public functions and classes need comprehensive unit tests to ensure "
                f"correctness and prevent regressions."
            )
            existing_behavior = (
                f"Code exists in {', '.join(files_involved)} but has no corresponding test file. "
                f"Functions: {', '.join(functions_involved) if functions_involved else 'N/A'}. "
                f"Classes: {', '.join(classes_involved) if classes_involved else 'N/A'}."
            )
            expected_behavior = (
                f"A complete test suite is created covering all public functions and classes "
                f"in the target module(s). Tests follow the repository's existing test patterns "
                f"and use pytest. All tests pass."
            )
        elif candidate.task_type == "feature":
            problem_desc = (
                f"The repository documentation (README) mentions planned features that are not yet implemented. "
                f"Specifically: {candidate.description}"
            )
            existing_behavior = (
                f"Current implementation provides basic functionality. "
                f"Planned features from README are not yet available."
            )
            expected_behavior = (
                f"The planned feature is implemented with proper integration into the existing codebase. "
                f"New functionality includes tests and documentation updates."
            )
        else:
            problem_desc = candidate.problem_statement
            existing_behavior = candidate.problem_statement
            expected_behavior = candidate.expected_behavior

        # Build requirements
        requirements = list(candidate.acceptance_criteria)
        if candidate.task_type == "test":
            requirements.extend([
                "Test file follows repository naming conventions (test_*.py or *_test.py)",
                "All public functions have at least one test case",
                "Edge cases and error conditions are tested",
                "Tests are independent and can run in any order"
            ])
        elif candidate.task_type == "feature":
            requirements.extend([
                "Implementation follows existing code style and patterns",
                "New functionality includes appropriate error handling",
                "Tests are added for new functionality",
                "Documentation is updated to reflect new feature"
            ])

        # Build acceptance criteria (more specific than requirements)
        acceptance_criteria = list(candidate.acceptance_criteria)
        if candidate.task_type == "test":
            acceptance_criteria.extend([
                "pytest runs successfully with new test file",
                "All new tests pass",
                "Test coverage for target module increases"
            ])
        elif candidate.task_type == "feature":
            acceptance_criteria.extend([
                "Feature works as described in problem statement",
                "Existing tests still pass (no regressions)",
                "New tests added for feature"
            ])

        # Build validation requirements
        validation_requirements = [
            "Code passes existing test suite",
            "New tests pass",
            "No syntax or runtime errors"
        ]
        if candidate.task_type == "test":
            validation_requirements.append("Test coverage for target module > 80%")
        elif candidate.task_type == "feature":
            validation_requirements.append("Feature behaves as specified in acceptance criteria")

        # Build constraints
        constraints = list(candidate.constraints)
        constraints.extend([
            "Use pytest for testing",
            "Follow repository's existing code style",
            "Do not modify unrelated files",
            "Maintain backward compatibility"
        ])

        spec = TaskSpec(
            task_id=candidate.id,
            title=candidate.title,
            repository_context=candidate.repo_context,
            repository_path=str(self.repo_path),
            repository_name=repo_metadata.name,
            problem_description=problem_desc,
            existing_behavior=existing_behavior,
            expected_behavior=expected_behavior,
            requirements=requirements,
            acceptance_criteria=acceptance_criteria,
            files_likely_involved=files_involved,
            functions_likely_involved=functions_involved,
            classes_likely_involved=classes_involved,
            constraints=constraints,
            validation_requirements=validation_requirements,
            task_type=candidate.task_type,
            complexity_estimate=candidate.complexity_estimate,
            metadata={
                "source_candidate_id": candidate.id,
                "repo_metadata": {
                    "name": repo_metadata.name,
                    "has_tests": repo_metadata.has_tests,
                    "python_files_count": len(repo_metadata.python_files)
                }
            }
        )

        # Run validation
        return self.validator.validate(spec)

    def build_and_export(self, candidate, repo_metadata, output_path: str) -> TaskSpec:
        """Build spec, validate, and export to JSON."""
        spec = self.build_from_candidate(candidate, repo_metadata)

        # Export to JSON
        output = {
            "task_spec": {
                "task_id": spec.task_id,
                "title": spec.title,
                "repository_context": spec.repository_context,
                "repository_path": spec.repository_path,
                "repository_name": spec.repository_name,
                "problem_description": spec.problem_description,
                "existing_behavior": spec.existing_behavior,
                "expected_behavior": spec.expected_behavior,
                "requirements": spec.requirements,
                "acceptance_criteria": spec.acceptance_criteria,
                "files_likely_involved": spec.files_likely_involved,
                "functions_likely_involved": spec.functions_likely_involved,
                "classes_likely_involved": spec.classes_likely_involved,
                "constraints": spec.constraints,
                "validation_requirements": spec.validation_requirements,
                "task_type": spec.task_type,
                "complexity_estimate": spec.complexity_estimate,
                "metadata": spec.metadata,
                "validation": {
                    "is_validated": spec.is_validated,
                    "validation_passed": spec.validation_passed,
                    "issues": [
                        {
                            "severity": issue.severity.value,
                            "code": issue.code,
                            "message": issue.message,
                            "field": issue.field,
                            "suggestion": issue.suggestion
                        }
                        for issue in spec.validation_issues
                    ]
                }
            }
        }

        Path(output_path).write_text(json.dumps(output, indent=2))

        return spec


def main():
    """CLI entry point for testing task specification."""
    import sys
    sys.path.insert(0, '.')

    from mutationgate.ingestion import RepositoryIngestor

    if len(sys.argv) < 2:
        print("Usage: python -m mutationgate.specification <repo_path> [candidate_index]")
        sys.exit(1)

    repo_path = sys.argv[1]
    candidate_index = int(sys.argv[2]) if len(sys.argv) > 2 else 0

    ingestor = RepositoryIngestor()
    metadata = ingestor.ingest_repository(repo_path)
    candidates = ingestor.extract_candidate_tasks(metadata)

    if candidate_index >= len(candidates):
        print(f"Candidate index {candidate_index} out of range (0-{len(candidates)-1})")
        sys.exit(1)

    candidate = candidates[candidate_index]
    print(f"Building spec for candidate: {candidate.title}")

    builder = TaskSpecBuilder(repo_path)
    spec = builder.build_and_export(candidate, metadata, "task_spec_output.json")

    print(f"\n=== Task Specification ===")
    print(f"Task ID: {spec.task_id}")
    print(f"Title: {spec.title}")
    print(f"Type: {spec.task_type}")
    print(f"Complexity: {spec.complexity_estimate}")
    print(f"Validated: {spec.is_validated}")
    print(f"Passed: {spec.validation_passed}")
    print(f"\nProblem: {spec.problem_description[:200]}...")
    print(f"\nRequirements: {len(spec.requirements)}")
    for r in spec.requirements[:5]:
        print(f"  - {r}")
    print(f"\nAcceptance Criteria: {len(spec.acceptance_criteria)}")
    for a in spec.acceptance_criteria[:5]:
        print(f"  - {a}")
    print(f"\nFiles Involved: {spec.files_likely_involved}")
    print(f"\nValidation Issues: {len(spec.validation_issues)}")
    for issue in spec.validation_issues:
        print(f"  [{issue.severity.value}] {issue.code}: {issue.message} (field: {issue.field})")

    print(f"\nOutput saved to task_spec_output.json")


if __name__ == "__main__":
    main()