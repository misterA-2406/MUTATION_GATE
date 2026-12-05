"""Python LanguageAdapter wrapping AST indexing, pytest execution, and repo-patch mutation."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import List, Optional

from mutationgate.adapters.base import LanguageAdapter, SymbolIndex, TestRunResult
from mutationgate.mutation import MutationConfig, MutationResult, MutationRunner
from mutationgate.profiles import RepoProfile
from mutationgate.sandbox import run_sandboxed_command, scrubbed_env


class PythonAdapter(LanguageAdapter):
    """LanguageAdapter for Python repositories (pallets/click, fastapi/fastapi, pydantic/pydantic)."""

    language = "python"

    def index_symbols(self, repo_path: Path, profile: RepoProfile) -> SymbolIndex:
        from mutationgate.ingestion import RepositoryIngestor

        ingestor = RepositoryIngestor()
        python_files = [
            p for p in repo_path.rglob("*.py")
            if ".git" not in p.parts and "__pycache__" not in p.parts and ".venv" not in p.parts
        ]
        test_files = [
            str(p.relative_to(repo_path).as_posix())
            for p in python_files
            if ingestor._is_test_file(str(p.relative_to(repo_path)))
        ]
        modules, functions, classes, syntax_errors = ingestor._extract_code_structure(python_files, repo_path)
        return SymbolIndex(
            language="python",
            modules=modules,
            test_files=test_files,
            functions=functions,
            classes=classes,
            syntax_errors=syntax_errors,
        )

    def run_tests(
        self,
        work_repo: Path,
        test_targets: List[str],
        profile: RepoProfile,
        timeout: int = 60,
    ) -> TestRunResult:
        py_root = (work_repo / profile.source_root).resolve() if profile.source_root != "." else work_repo.resolve()
        env = scrubbed_env(pythonpath=py_root)
        res = run_sandboxed_command(
            [sys.executable, "-m", "pytest", *test_targets, "-q"],
            cwd=work_repo,
            timeout=timeout,
            env=env,
            cpu_limit_s=timeout + 5,
        )
        if res.timed_out:
            status = "timeout"
        elif res.error is not None:
            status = "error"
        elif res.returncode == 0:
            status = "pass"
        else:
            status = "fail"
        return TestRunResult(
            status=status,
            returncode=res.returncode,
            stdout=res.stdout,
            stderr=res.stderr,
            execution_time=res.execution_time,
        )

    def mutate_patch(
        self,
        work_repo: Path,
        git_patch: str,
        feature_test_paths: List[str],
        profile: RepoProfile,
        config: Optional[MutationConfig] = None,
    ) -> MutationResult:
        runner = MutationRunner(config or MutationConfig(max_mutants=12, timeout_per_mutant=10, seed=42))
        feat_file = Path(feature_test_paths[0])
        feat_code = (work_repo / feat_file).read_text(encoding="utf-8") if (work_repo / feat_file).exists() else ""
        return runner.run_repo_patch_mutation(
            repo_path=work_repo,
            git_patch=git_patch,
            feature_test_filename=feat_file.name,
            feature_test_code=feat_code,
            source_root=profile.source_root,
        )
