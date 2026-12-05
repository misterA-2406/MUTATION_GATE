"""Language adapter interfaces for Phase 3 multi-repository generalization."""

from mutationgate.adapters.base import LanguageAdapter, SymbolIndex, TestRunResult
from mutationgate.adapters.python_adapter import PythonAdapter
from mutationgate.adapters.ts_adapter import TypeScriptAdapter
from mutationgate.profiles import RepoProfile


def get_adapter(profile: RepoProfile) -> LanguageAdapter:
    """Return the LanguageAdapter matching profile.language."""
    if profile.language == "python":
        return PythonAdapter()
    if profile.language == "typescript":
        return TypeScriptAdapter()
    raise ValueError(f"Unsupported adapter language: {profile.language!r}")


__all__ = [
    "LanguageAdapter",
    "PythonAdapter",
    "SymbolIndex",
    "TestRunResult",
    "TypeScriptAdapter",
    "get_adapter",
]
