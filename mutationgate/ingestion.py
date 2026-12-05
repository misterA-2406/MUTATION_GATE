"""Repository ingestion and candidate task extraction for MutationGate."""

import ast
import os
import re
import subprocess
import tempfile
import shutil
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import json

from mutationgate.adapters import get_adapter
from mutationgate.profiles import UnsupportedRepositoryError, detect_repo_profile
from mutationgate.security import validate_local_repo_path, validate_remote_git_url


APPROVED_TRACK1_REPOS: Dict[str, Tuple[str, ...]] = {
    "pallets/click": ("github.com/pallets/click",),
    "fastapi/fastapi": ("github.com/fastapi/fastapi",),
    "pydantic/pydantic": ("github.com/pydantic/pydantic",),
    "colinhacks/zod": ("github.com/colinhacks/zod",),
    "open-source-parsers/jsoncpp": ("github.com/open-source-parsers/jsoncpp",),
}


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
    commit_sha: Optional[str] = None
    remote_url: Optional[str] = None
    is_clean_git: Optional[bool] = None
    approved_repo_id: Optional[str] = None
    is_approved_repo: bool = False
    syntax_errors: List[Dict[str, Any]] = field(default_factory=list)
    unsupported_files: List[str] = field(default_factory=list)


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
            local_path = validate_local_repo_path(repo_path)

        metadata = self._analyze_repository(local_path, RepoType.REMOTE if is_remote else RepoType.LOCAL)
        return metadata

    def _clone_repository(self, repo_url: str, max_size_mb: int = 50) -> Path:
        """Clone a remote HTTPS repository to local workspace with SSRF, allow-list, hook, and size guards."""
        safe_url, _host = validate_remote_git_url(repo_url)

        repo_name = safe_url.rstrip('/').split('/')[-1].replace('.git', '')
        local_path = self.mutationgate_workspace / repo_name

        if local_path.exists():
            shutil.rmtree(local_path)

        result = subprocess.run(
            [
                "git",
                "clone",
                "--depth",
                "1",
                "-c",
                "core.hooksPath=/dev/null",
                "-c",
                "core.symlinks=false",
                "-c",
                "http.followRedirects=false",
                safe_url,
                str(local_path),
            ],
            capture_output=True,
            text=True,
            timeout=120
        )

        if result.returncode != 0:
            raise RuntimeError(f"Failed to clone repository: {result.stderr}")

        total_bytes = sum(f.stat().st_size for f in local_path.rglob("*") if f.is_file())
        if total_bytes > max_size_mb * 1024 * 1024:
            shutil.rmtree(local_path, ignore_errors=True)
            raise ValueError(f"Repository exceeds {max_size_mb} MB size cap.")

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

        commit_sha: Optional[str] = None
        remote_url: Optional[str] = None
        is_clean_git: Optional[bool] = None
        if (repo_path / ".git").exists():
            try:
                sha_res = subprocess.run(["git", "-C", str(repo_path), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=5)
                if sha_res.returncode == 0:
                    commit_sha = sha_res.stdout.strip()
                url_res = subprocess.run(["git", "-C", str(repo_path), "config", "--get", "remote.origin.url"], capture_output=True, text=True, timeout=5)
                if url_res.returncode == 0:
                    remote_url = url_res.stdout.strip()
                clean_res = subprocess.run(["git", "-C", str(repo_path), "status", "--porcelain"], capture_output=True, text=True, timeout=5)
                if clean_res.returncode == 0:
                    is_clean_git = (clean_res.stdout.strip() == "")
            except Exception:
                pass

        approved_repo_id = self._identify_approved_repo(remote_url)
        profile = detect_repo_profile(repo_path, approved_repo_id)

        if profile.language == "typescript":
            ts_index = get_adapter(profile).index_symbols(repo_path, profile)
            modules = ts_index.modules
            test_files = ts_index.test_files
            functions = ts_index.functions
            classes = ts_index.classes
            syntax_errors = ts_index.syntax_errors
            unsupported_files = []
        else:
            modules, functions, classes, syntax_errors = self._extract_code_structure(python_files, repo_path)
            unsupported_files = []
            for f in repo_path.rglob("*"):
                if f.is_file() and ".git" not in f.parts and "__pycache__" not in f.parts:
                    if f.suffix in {".ts", ".tsx", ".js", ".jsx", ".cpp", ".cc", ".cxx", ".h", ".hpp"}:
                        unsupported_files.append(str(f.relative_to(repo_path)))

        return RepoMetadata(
            path=str(repo_path),
            name=name,
            type=repo_type,
            language=profile.language,
            has_tests=len(test_files) > 0,
            has_setup_py=has_setup_py,
            has_pyproject_toml=has_pyproject_toml,
            has_requirements=has_requirements,
            readme_content=readme_content,
            python_files=python_file_paths,
            test_files=test_files,
            modules=modules,
            functions=functions,
            classes=classes,
            commit_sha=commit_sha,
            remote_url=remote_url,
            is_clean_git=is_clean_git,
            approved_repo_id=approved_repo_id,
            is_approved_repo=approved_repo_id is not None,
            syntax_errors=syntax_errors,
            unsupported_files=unsupported_files[:200],
        )

    @staticmethod
    def _identify_approved_repo(remote_url: Optional[str]) -> Optional[str]:
        """Match git remote.origin.url against the Track 1 approved repository allow-list."""
        if not remote_url:
            return None
        norm = remote_url.lower().rstrip("/").removesuffix(".git")
        for repo_id, patterns in APPROVED_TRACK1_REPOS.items():
            if any(pat in norm for pat in patterns):
                return repo_id
        return None

    @staticmethod
    def validate_track1_repository(
        metadata: RepoMetadata,
        expected_base_commit: Optional[str] = None,
    ) -> Tuple[bool, List[str]]:
        """Validate that metadata represents a clean, pinned, approved Track 1 repository."""
        errors: List[str] = []
        if not metadata.is_approved_repo or metadata.approved_repo_id not in APPROVED_TRACK1_REPOS:
            errors.append(
                f"Repository '{metadata.name}' (remote={metadata.remote_url}) is not in Track 1 allow-list: "
                f"{sorted(APPROVED_TRACK1_REPOS.keys())}."
            )
        if not metadata.commit_sha or not re.fullmatch(r"[0-9a-f]{40}", metadata.commit_sha):
            errors.append(f"Invalid or missing 40-character base_commit SHA: '{metadata.commit_sha}'.")
        elif expected_base_commit and metadata.commit_sha != expected_base_commit:
            errors.append(
                f"Base commit mismatch: expected '{expected_base_commit}', got '{metadata.commit_sha}'."
            )
        if metadata.is_clean_git is not True:
            errors.append("Repository working tree is not clean (git status --porcelain must be empty).")
        if not metadata.has_tests:
            errors.append("Repository must contain existing tests.")
        return len(errors) == 0, errors

    def _is_test_file(self, file_path: str) -> bool:
        """Check if a file is a test file."""
        name = Path(file_path).name
        return (
            name.startswith("test_") or
            name.endswith("_test.py") or
            "test" in Path(file_path).parts or
            "tests" in Path(file_path).parts
        )

    @staticmethod
    def _format_signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
        """Format a Python function/method signature from its AST node."""
        parts: List[str] = []
        posonly = [a.arg for a in node.args.posonlyargs]
        regular = [a.arg for a in node.args.args]
        all_pos = posonly + regular
        defaults = [None] * (len(all_pos) - len(node.args.defaults)) + list(node.args.defaults)
        for idx, (arg_name, default) in enumerate(zip(all_pos, defaults)):
            if idx == len(posonly) and posonly:
                parts.append("/")
            parts.append(f"{arg_name}=..." if default is not None else arg_name)
        if posonly and not regular:
            parts.append("/")
        if node.args.vararg:
            parts.append(f"*{node.args.vararg.arg}")
        elif node.args.kwonlyargs:
            parts.append("*")
        for kw, kw_def in zip(node.args.kwonlyargs, node.args.kw_defaults):
            parts.append(f"{kw.arg}=..." if kw_def is not None else kw.arg)
        if node.args.kwarg:
            parts.append(f"**{node.args.kwarg.arg}")
        ret = ""
        if node.returns is not None:
            try:
                ret = f" -> {ast.unparse(node.returns)}"
            except Exception:
                ret = ""
        prefix = "async def " if isinstance(node, ast.AsyncFunctionDef) else "def "
        return f"{prefix}{node.name}({', '.join(parts)}){ret}"

    def _extract_code_structure(self, python_files: List[Path], repo_path: Path) -> Tuple[List[str], List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
        """Extract modules, functions, methods, classes, and signatures using Python ast.parse.

        Note: AST indexing captures syntactic structure and signatures, not runtime semantics.
        """
        modules: List[str] = []
        functions: List[Dict[str, Any]] = []
        classes: List[Dict[str, Any]] = []
        syntax_errors: List[Dict[str, Any]] = []

        for py_file in python_files:
            rel_path = str(py_file.relative_to(repo_path))
            is_test = self._is_test_file(rel_path)
            if not is_test:
                modules.append(rel_path)

            try:
                content = py_file.read_text(encoding="utf-8", errors="ignore")
                tree = ast.parse(content, filename=rel_path)
            except SyntaxError as exc:
                syntax_errors.append({
                    "file": rel_path,
                    "line": exc.lineno,
                    "message": exc.msg,
                })
                continue
            except Exception as exc:
                syntax_errors.append({
                    "file": rel_path,
                    "line": None,
                    "message": str(exc),
                })
                continue

            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    if not node.name.startswith("_"):
                        functions.append({
                            "name": node.name,
                            "file": rel_path,
                            "is_test": is_test,
                            "is_method": False,
                            "class_name": None,
                            "signature": self._format_signature(node),
                            "lineno": node.lineno,
                            "end_lineno": getattr(node, "end_lineno", node.lineno),
                            "docstring": (ast.get_docstring(node) or "")[:200],
                            "is_async": isinstance(node, ast.AsyncFunctionDef),
                        })
                elif isinstance(node, ast.ClassDef):
                    method_names: List[str] = []
                    for item in node.body:
                        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            if not item.name.startswith("_"):
                                method_names.append(item.name)
                                functions.append({
                                    "name": item.name,
                                    "file": rel_path,
                                    "is_test": is_test,
                                    "is_method": True,
                                    "class_name": node.name,
                                    "signature": self._format_signature(item),
                                    "lineno": item.lineno,
                                    "end_lineno": getattr(item, "end_lineno", item.lineno),
                                    "docstring": (ast.get_docstring(item) or "")[:200],
                                    "is_async": isinstance(item, ast.AsyncFunctionDef),
                                })
                    bases: List[str] = []
                    for b in node.bases:
                        try:
                            bases.append(ast.unparse(b))
                        except Exception:
                            pass
                    classes.append({
                        "name": node.name,
                        "file": rel_path,
                        "lineno": node.lineno,
                        "end_lineno": getattr(node, "end_lineno", node.lineno),
                        "bases": bases,
                        "methods": method_names,
                        "docstring": (ast.get_docstring(node) or "")[:200],
                    })

        return modules, functions, classes, syntax_errors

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
                funcs = [f["name"] for f in metadata.functions if f["file"] == module]
                classes = [c["name"] for c in metadata.classes if c["file"] == module]
                symbols = funcs + [f"class {c}" for c in classes]
                symbol_summary = ", ".join(symbols[:6]) if symbols else f"public API of {module_stem}"
                candidates.append(CandidateTask(
                    id=f"task_{len(candidates) + 1}",
                    title=f"Add unit tests for {module_stem} ({module})",
                    description=(
                        f"Module '{module}' in '{metadata.name}' has no dedicated test file. "
                        f"Cover {symbol_summary} including normal inputs, edge cases, and error paths."
                    ),
                    problem_statement=(
                        f"Repository '{metadata.name}' defines {symbol_summary} in '{module}' "
                        f"without a corresponding test_{module_stem}.py suite."
                    ),
                    expected_behavior=(
                        f"Create pytest tests in test_{module_stem}.py verifying {symbol_summary} "
                        f"from '{module}' across normal and boundary inputs."
                    ),
                    files_involved=[module],
                    functions_involved=funcs,
                    complexity_estimate="low",
                    task_type="test",
                    repo_context=f"Repository: {metadata.name}\nModule: {module}\nSymbols: {symbol_summary}",
                    acceptance_criteria=[
                        f"Verify {symbol_summary} from {module} in test_{module_stem}.py",
                        f"Cover normal and boundary cases for {module_stem}",
                        "All tests pass under pytest without mocking core logic"
                    ],
                    constraints=[
                        "Use pytest framework",
                        f"Import targets directly from {module_stem}",
                    ],
                    metadata={
                        "lifecycle_stage": "generated",
                        "repo_name": metadata.name,
                        "source_files": [module],
                        "classes_involved": classes,
                    }
                ))

        # Strategy 2: Functions/classes that look like stubs or have TODO/FIXME
        for func in metadata.functions:
            if func["is_test"]:
                continue
            # We could do deeper AST analysis here, but for MVP keep it simple
            pass

        # Strategy 3: Look for common patterns in README
        if metadata.readme_content:
            readme_lines = [
                ln.strip() for ln in metadata.readme_content.splitlines()
                if any(k in ln.lower() for k in ("todo", "future", "planned"))
            ]
            if readme_lines:
                excerpt = "; ".join(readme_lines[:2])[:180]
                target_files = metadata.modules[:3] if metadata.modules else []
                candidates.append(CandidateTask(
                    id=f"task_{len(candidates) + 1}",
                    title=f"Implement README planned item in {metadata.name}",
                    description=f"README in '{metadata.name}' specifies planned work: {excerpt}",
                    problem_statement=f"Implement planned functionality documented in {metadata.name} README: {excerpt}",
                    expected_behavior=f"Deliver tested implementation for '{excerpt}' in {', '.join(target_files) or metadata.name}.",
                    files_involved=target_files,
                    functions_involved=[],
                    complexity_estimate="medium",
                    task_type="feature",
                    repo_context=f"Repository: {metadata.name}\nREADME excerpt: {excerpt}",
                    acceptance_criteria=[
                        f"Implement documented behavior: {excerpt}",
                        "Add pytest unit tests verifying the new behavior",
                    ],
                    constraints=["Follow existing code style", "Add tests for new functionality"],
                    metadata={
                        "lifecycle_stage": "generated",
                        "repo_name": metadata.name,
                        "source_files": target_files,
                        "readme_excerpt": excerpt,
                    }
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