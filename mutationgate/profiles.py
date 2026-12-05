"""Repository profile registry and compatibility detection for MutationGate Phase 3."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple


class UnsupportedRepositoryError(ValueError):
    """Raised when a repository uses an unsupported language, build system, or lacks tests."""


@dataclass(frozen=True)
class RepoProfile:
    """Build, layout, and Harbor container profile for a supported repository."""
    repo_id: str
    language: str  # "python" | "typescript"
    source_root: str  # e.g. "src" or "."
    test_root: str  # e.g. "tests"
    base_image: str
    install_cmd: str
    test_cmd: str
    license: str = "MIT"
    default_version: str = "main"
    max_clone_mb: int = 150
    experimental: bool = False
    notes: str = ""


REPO_PROFILES: Dict[str, RepoProfile] = {
    "pallets/click": RepoProfile(
        repo_id="pallets/click",
        language="python",
        source_root="src",
        test_root="tests",
        base_image="python:3.12-slim",
        install_cmd="pip install --no-cache-dir -e . pytest==9.2.0",
        test_cmd="python -m pytest",
        license="BSD-3-Clause",
        default_version="8.5.1",
        max_clone_mb=50,
        experimental=False,
        notes="Verified Track 1 baseline (commit cf19179e8e2fd54c601378cec9e0d21bb12b6fb1).",
    ),
    "fastapi/fastapi": RepoProfile(
        repo_id="fastapi/fastapi",
        language="python",
        source_root=".",
        test_root="tests",
        base_image="python:3.12-slim",
        install_cmd="pip install --no-cache-dir -e . pytest==9.2.0 httpx==0.28.1 pydantic==2.14.4",
        test_cmd="python -m pytest",
        license="MIT",
        default_version="0.115.x",
        max_clone_mb=150,
        experimental=False,
        notes="Pure-Python web framework; source package resides at repository root (fastapi/).",
    ),
    "pydantic/pydantic": RepoProfile(
        repo_id="pydantic/pydantic",
        language="python",
        source_root=".",
        test_root="tests",
        base_image="python:3.12-slim",
        install_cmd="pip install --no-cache-dir -e . pytest==9.2.0",
        test_cmd="python -m pytest",
        license="MIT",
        default_version="2.x",
        max_clone_mb=150,
        experimental=False,
        notes="Requires prebuilt pydantic-core wheel; source package resides at repository root (pydantic/).",
    ),
    "colinhacks/zod": RepoProfile(
        repo_id="colinhacks/zod",
        language="typescript",
        source_root=".",
        test_root=".",
        base_image="node:20-slim",
        install_cmd="npm ci --ignore-scripts",
        test_cmd="npx vitest run",
        license="MIT",
        default_version="3.x",
        max_clone_mb=100,
        experimental=True,
        notes="Experimental TypeScript profile; requires Node.js 20+ and vitest.",
    ),
}


_UNSUPPORTED_MARKERS: List[Tuple[str, str]] = [
    ("Cargo.toml", "Rust/Cargo repositories are unsupported in Phase 3."),
    ("go.mod", "Go module repositories are unsupported in Phase 3."),
    ("pom.xml", "Java/Maven repositories are unsupported in Phase 3."),
    ("build.gradle", "Java/Gradle repositories are unsupported in Phase 3."),
    ("CMakeLists.txt", "C/C++ CMake repositories are unsupported in Phase 3."),
]


def detect_repo_profile(
    repo_path: Path,
    approved_repo_id: Optional[str] = None,
) -> RepoProfile:
    """Resolve an explicit RepoProfile or infer a Python/TypeScript profile, rejecting unsupported repos."""
    if approved_repo_id and approved_repo_id in REPO_PROFILES:
        return REPO_PROFILES[approved_repo_id]

    has_py = any(p for p in repo_path.rglob("*.py") if ".git" not in p.parts)
    has_ts = any(p for p in repo_path.rglob("*.ts") if ".git" not in p.parts and "node_modules" not in p.parts)

    if not has_py and not has_ts:
        for marker, msg in _UNSUPPORTED_MARKERS:
            if (repo_path / marker).exists():
                raise UnsupportedRepositoryError(msg)
        raise UnsupportedRepositoryError("No supported Python (.py) or TypeScript (.ts) source files found.")

    if has_ts and not has_py:
        return RepoProfile(
            repo_id=approved_repo_id or repo_path.name,
            language="typescript",
            source_root="src" if (repo_path / "src").is_dir() else ".",
            test_root="tests" if (repo_path / "tests").is_dir() else ".",
            base_image="node:20-slim",
            install_cmd="npm ci --ignore-scripts",
            test_cmd="npx vitest run",
            experimental=True,
        )

    return RepoProfile(
        repo_id=approved_repo_id or repo_path.name,
        language="python",
        source_root="src" if (repo_path / "src").is_dir() else ".",
        test_root="tests" if (repo_path / "tests").is_dir() else ".",
        base_image="python:3.12-slim",
        install_cmd="pip install --no-cache-dir -e . pytest==9.2.0",
        test_cmd="python -m pytest",
        experimental=False,
    )
