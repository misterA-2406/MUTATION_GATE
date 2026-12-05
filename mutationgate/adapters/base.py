"""Abstract LanguageAdapter interface for symbol indexing, test execution, and mutation."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from mutationgate.mutation import MutationConfig, MutationResult
from mutationgate.profiles import RepoProfile


@dataclass
class SymbolIndex:
    """Language-agnostic AST/syntactic symbol inventory."""
    language: str
    modules: List[str] = field(default_factory=list)
    test_files: List[str] = field(default_factory=list)
    functions: List[Dict[str, Any]] = field(default_factory=list)
    classes: List[Dict[str, Any]] = field(default_factory=list)
    syntax_errors: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class TestRunResult:
    """Outcome of executing a language-specific test runner in a sandbox."""
    status: str  # "pass" | "fail" | "timeout" | "error" | "unavailable"
    returncode: Optional[int]
    stdout: str
    stderr: str
    execution_time: float


class LanguageAdapter(ABC):
    """Interface for language-specific analysis, test execution, and patch mutation."""

    language: str = "base"

    @abstractmethod
    def index_symbols(self, repo_path: Path, profile: RepoProfile) -> SymbolIndex:
        """Extract modules, test files, functions, and classes."""

    @abstractmethod
    def run_tests(
        self,
        work_repo: Path,
        test_targets: List[str],
        profile: RepoProfile,
        timeout: int = 60,
    ) -> TestRunResult:
        """Execute targeted tests inside an isolated working copy."""

    @abstractmethod
    def mutate_patch(
        self,
        work_repo: Path,
        git_patch: str,
        feature_test_paths: List[str],
        profile: RepoProfile,
        config: Optional[MutationConfig] = None,
    ) -> MutationResult:
        """Apply bounded mutations to lines added by git_patch and run feature tests."""
