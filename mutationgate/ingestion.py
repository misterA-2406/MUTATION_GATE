"""Repository ingestion and candidate task extraction for MutationGate."""

import os
import subprocess
import tempfile
import shutil
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from enum import Enum
import json


class RepoType(Enum):
    LOCAL = "local"
    REMOTE = "remote"


@dataclass
class RepoMetadata:
    """Metadata extracted from a repository."""
    path: str
    name: str
    type: RepoType
    language: str = "python"
    has_tests: bool = False
    has_setup_py: bool = False
    has_pyproject_toml: bool = False
    has_requirements: bool = False
    readme_content: str = ""
    python_files: List[str] = field(default_factory=list)
    test_files: List[str] = field(default_factory=list)
    modules: List[str] = field(default_factory=list)
    functions: List[Dict[str, Any]] = field(default_factory=list)
    classes: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class CandidateTask:
    """A candidate task extracted from repository analysis."""
    id: str
    title: str
    description: str
    problem_statement: str
    expected_behavior: str
    files_involved: List[str]
    functions_involved: List[str]
    complexity_estimate: str  # "low", "medium", "high"
    task_type: str  # "feature", "bugfix", "refactor", "test"
    repo_context: str
    acceptance_criteria: List[str] = field(default_factory=list)
    constraints: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


class RepositoryIngestor:
    """Handles repository cloning, analysis, and candidate task extraction."""

    def __init__(self, workspace_dir: Optional[str] = None):
        self.workspace_dir = workspace_dir or tempfile.gettempdir()
        self.mutationgate_workspace = Path(self.workspace_dir) / "mutationgate_repos"
        self.mutationgate_workspace.mkdir(parents=True, exist_ok=True)

    def ingest_repository(self, repo_path: str, is_remote: bool = False) -> RepoMetadata:
        """
        Ingest a repository (local path or remote URL) and extract metadata.

        Args:
            repo_path: Local path or remote Git URL
            is_remote: Whether the path is a remote Git URL

        Returns:
            RepoMetadata with extracted information
        """
        if is_remote:
            local_path = self._clone_repository(repo_path)
        else:
            local_path = Path(repo_path).resolve()
            if not local_path.exists():
                raise ValueError(f"Repository path does not exist: {repo_path}")

        metadata = self._analyze_repository(local_path, RepoType.REMOTE if is_remote else RepoType.LOCAL)
        return metadata

    def _clone_repository(self, repo_url: str) -> Path:
        """Clone a remote repository to local workspace."""
        repo_name = repo_url.rstrip('/').split('/')[-1].replace('.git', '')
        local_path = self.mutationgate_workspace / repo_name

        if local_path.exists():
            shutil.rmtree(local_path)

        result = subprocess.run(
            ["git", "clone", "--depth", "1", repo_url, str(local_path)],
            capture_output=True,
            text=True,
            timeout=120
        )

        if result.returncode != 0:
            raise RuntimeError(f"Failed to clone repository: {result.stderr}")

        return local_path

    def _analyze_repository(self, repo_path: Path, repo_type: RepoType) -> RepoMetadata:
        """Analyze a local repository and extract metadata."""
        name = repo_path.name

        # Find Python files
        python_files = list(repo_path.rglob("*.py"))
        python_file_paths = [str(f.relative_to(repo_path)) for f in python_files]

        # Find test files
        test_files = [f for f in python_file_paths if self._is_test_file(f)]

        # Check for project configuration files
        has_setup_py = (repo_path / "setup.py").exists()
        has_pyproject_toml = (repo_path / "pyproject.toml").exists()
        has_requirements = any(
            (repo_path / f).exists() for f in ["requirements.txt", "requirements-dev.txt", "requirements-test.txt"]
        )

        # Read README
        readme_content = ""
        for readme_name in ["README.md", "README.rst", "README.txt", "README"]:
            readme_path = repo_path / readme_name
            if readme_path.exists():
                readme_content = readme_path.read_text(encoding="utf-8", errors="ignore")[:5000]
                break

        # Extract modules, functions, classes using simple AST parsing
        modules, functions, classes = self._extract_code_structure(python_files, repo_path)

        return RepoMetadata(
            path=str(repo_path),
            name=name,
            type=repo_type,
            language="python",
            has_tests=len(test_files) > 0,
            has_setup_py=has_setup_py,
            has_pyproject_toml=has_pyproject_toml,
            has_requirements=has_requirements,
            readme_content=readme_content,
            python_files=python_file_paths,
            test_files=test_files,
            modules=modules,
            functions=functions,
            classes=classes
        )

    def _is_test_file(self, file_path: str) -> bool:
        """Check if a file is a test file."""
        name = Path(file_path).name
        return (
            name.startswith("test_") or
            name.endswith("_test.py") or
            "test" in Path(file_path).parts
        )

    def _extract_code_structure(self, python_files: List[Path], repo_path: Path) -> tuple:
        """Extract modules, functions, and classes from Python files using AST."""
        modules = []
        functions = []
        classes = []

        for py_file in python_files:
            try:
                rel_path = str(py_file.relative_to(repo_path))
                content = py_file.read_text(encoding="utf-8", errors="ignore")

                # Simple module detection
                if not rel_path.startswith("test_") and "test" not in rel_path.split(os.sep):
                    modules.append(rel_path)

                # Simple function/class extraction using regex as fallback
                import re
                # Match module-level functions (with optional type hints)
                func_matches = re.findall(r'^def\s+(\w+)\s*\([^)]*\)\s*(?:->\s*[^:]+)?\s*:', content, re.MULTILINE)
                # Match class methods (indented def, with optional type hints)
                method_matches = re.findall(r'^\s{4}def\s+(\w+)\s*\([^)]*\)\s*(?:->\s*[^:]+)?\s*:', content, re.MULTILINE)
                class_matches = re.findall(r'^class\s+(\w+)\s*[\(:]', content, re.MULTILINE)

                for func in func_matches:
                    if not func.startswith("_"):
                        functions.append({
                            "name": func,
                            "file": rel_path,
                            "is_test": self._is_test_file(rel_path),
                            "is_method": False
                        })

                for method in method_matches:
                    if not method.startswith("_"):
                        functions.append({
                            "name": method,
                            "file": rel_path,
                            "is_test": self._is_test_file(rel_path),
                            "is_method": True
                        })

                for cls in class_matches:
                    classes.append({
                        "name": cls,
                        "file": rel_path
                    })

            except Exception:
                continue

        return modules, functions, classes

    def extract_candidate_tasks(self, metadata: RepoMetadata) -> List[CandidateTask]:
        """
        Extract candidate tasks from repository metadata.

        This uses heuristics based on:
        - Repository structure (modules without tests)
        - README mentions of TODO/FIXME
        - Missing functionality patterns
        - Test coverage gaps
        """
        candidates = []

        # Strategy 1: Modules without corresponding test files
        tested_modules = set()
        for test_file in metadata.test_files:
            # Try to infer which module is being tested
            test_name = Path(test_file).stem
            if test_name.startswith("test_"):
                module_name = test_name[5:]  # Remove "test_"
                tested_modules.add(module_name)
            elif test_name.endswith("_test"):
                module_name = test_name[:-5]  # Remove "_test"
                tested_modules.add(module_name)

        for module in metadata.modules:
            module_stem = Path(module).stem
            if module_stem not in tested_modules and not module_stem.startswith("_"):
                candidates.append(CandidateTask(
                    id=f"task_{len(candidates) + 1}",
                    title=f"Add tests for {module_stem} module",
                    description=f"The {module_stem} module lacks dedicated test coverage.",
                    problem_statement=f"Module {module_stem} ({module}) has no corresponding test file.",
                    expected_behavior=f"Create comprehensive tests for {module_stem} module covering public functions and classes.",
                    files_involved=[module],
                    functions_involved=[f["name"] for f in metadata.functions if f["file"] == module],
                    complexity_estimate="low",
                    task_type="test",
                    repo_context=f"Repository: {metadata.name}\nModule: {module}",
                    acceptance_criteria=[
                        f"Test file created for {module_stem}",
                        "All public functions have at least one test",
                        "Tests pass with pytest"
                    ],
                    constraints=["Use pytest framework", "Follow existing test patterns in repo"]
                ))

        # Strategy 2: Functions/classes that look like stubs or have TODO/FIXME
        for func in metadata.functions:
            if func["is_test"]:
                continue
            # We could do deeper AST analysis here, but for MVP keep it simple
            pass

        # Strategy 3: Look for common patterns in README
        if metadata.readme_content:
            readme_lower = metadata.readme_content.lower()
            if "todo" in readme_lower or "future" in readme_lower or "planned" in readme_lower:
                candidates.append(CandidateTask(
                    id=f"task_{len(candidates) + 1}",
                    title="Implement planned feature from README",
                    description="README mentions planned features or TODOs.",
                    problem_statement="Repository documentation indicates planned functionality not yet implemented.",
                    expected_behavior="Implement one of the planned features mentioned in documentation.",
                    files_involved=metadata.modules[:3] if metadata.modules else [],
                    functions_involved=[],
                    complexity_estimate="medium",
                    task_type="feature",
                    repo_context=f"Repository: {metadata.name}\nREADME mentions planned features",
                    acceptance_criteria=["Feature implemented", "Tests pass", "Documentation updated"],
                    constraints=["Follow existing code style", "Add tests for new functionality"]
                ))

        return candidates


def main():
    """CLI entry point for testing repository ingestion."""
    import sys

    if len(sys.argv) < 2:
        print("Usage: python -m mutationgate.ingestion <repo_path> [--remote]")
        sys.exit(1)

    repo_path = sys.argv[1]
    is_remote = "--remote" in sys.argv

    ingestor = RepositoryIngestor()

    try:
        print(f"Ingesting repository: {repo_path}")
        metadata = ingestor.ingest_repository(repo_path, is_remote)

        print(f"\n=== Repository Metadata ===")
        print(f"Name: {metadata.name}")
        print(f"Path: {metadata.path}")
        print(f"Type: {metadata.type.value}")
        print(f"Language: {metadata.language}")
        print(f"Has tests: {metadata.has_tests}")
        print(f"Has setup.py: {metadata.has_setup_py}")
        print(f"Has pyproject.toml: {metadata.has_pyproject_toml}")
        print(f"Has requirements: {metadata.has_requirements}")
        print(f"Python files: {len(metadata.python_files)}")
        print(f"Test files: {len(metadata.test_files)}")
        print(f"Modules: {len(metadata.modules)}")
        print(f"Functions: {len(metadata.functions)}")
        print(f"Classes: {len(metadata.classes)}")

        print(f"\n=== Candidate Tasks ===")
        candidates = ingestor.extract_candidate_tasks(metadata)
        for i, candidate in enumerate(candidates):
            print(f"\n--- Candidate {i+1} ---")
            print(f"ID: {candidate.id}")
            print(f"Title: {candidate.title}")
            print(f"Type: {candidate.task_type}")
            print(f"Complexity: {candidate.complexity_estimate}")
            print(f"Files involved: {candidate.files_involved}")
            print(f"Description: {candidate.description[:200]}...")

        # Save results
        output = {
            "metadata": {
                "name": metadata.name,
                "path": metadata.path,
                "type": metadata.type.value,
                "language": metadata.language,
                "has_tests": metadata.has_tests,
                "python_files": metadata.python_files,
                "test_files": metadata.test_files,
                "modules": metadata.modules,
                "functions": metadata.functions,
                "classes": metadata.classes
            },
            "candidates": [
                {
                    "id": c.id,
                    "title": c.title,
                    "description": c.description,
                    "problem_statement": c.problem_statement,
                    "expected_behavior": c.expected_behavior,
                    "files_involved": c.files_involved,
                    "functions_involved": c.functions_involved,
                    "complexity_estimate": c.complexity_estimate,
                    "task_type": c.task_type,
                    "repo_context": c.repo_context,
                    "acceptance_criteria": c.acceptance_criteria,
                    "constraints": c.constraints
                }
                for c in candidates
            ]
        }

        output_path = Path("ingestion_output.json")
        output_path.write_text(json.dumps(output, indent=2))
        print(f"\nResults saved to {output_path}")

    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()