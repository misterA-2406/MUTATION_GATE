"""Canonical setup script for the approved Track 1 pallets/click repository.

Clones https://github.com/pallets/click.git into repos/click, checks out the
exact pinned commit cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 (v8.5.1), and
verifies both the commit SHA and clean working tree.

Network requirement:
    Requires HTTPS access to https://github.com/pallets/click.git on initial setup.
    If repos/click already exists at the exact pinned commit with a clean tree,
    no network call is made.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

CLICK_REPO_URL = "https://github.com/pallets/click.git"
CLICK_COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
DEFAULT_TARGET = Path("repos/click")


def _git(repo_dir: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo_dir), *args],
        capture_output=True,
        text=True,
        check=check,
        timeout=180,
    )


def verify_click_repo(target: Path) -> bool:
    """Return True iff target is a clean git checkout at CLICK_COMMIT."""
    if not (target / ".git").exists():
        return False
    head = _git(target, "rev-parse", "HEAD", check=False)
    if head.returncode != 0 or head.stdout.strip() != CLICK_COMMIT:
        return False
    status = _git(target, "status", "--porcelain", check=False)
    return status.returncode == 0 and status.stdout.strip() == ""


def setup_click_repo(target: Path = DEFAULT_TARGET) -> Path:
    """Ensure target exists as a clean checkout of pallets/click at CLICK_COMMIT."""
    target = target.resolve()
    if verify_click_repo(target):
        print(f"Verified existing click checkout at {target} ({CLICK_COMMIT})")
        return target

    if not (target / ".git").exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        print(f"Cloning {CLICK_REPO_URL} into {target}...")
        subprocess.run(
            ["git", "clone", CLICK_REPO_URL, str(target)],
            check=True,
            timeout=300,
        )

    print(f"Checking out pinned commit {CLICK_COMMIT}...")
    _git(target, "fetch", "origin", check=False)
    _git(target, "checkout", "--force", CLICK_COMMIT)
    _git(target, "clean", "-fd")

    if not verify_click_repo(target):
        head = _git(target, "rev-parse", "HEAD", check=False).stdout.strip()
        raise RuntimeError(
            f"Click repository verification failed at {target}: "
            f"expected {CLICK_COMMIT}, got {head!r}"
        )

    print(f"Verified click checkout at {target} ({CLICK_COMMIT})")
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description="Setup pinned pallets/click repository.")
    parser.add_argument("--target", type=Path, default=DEFAULT_TARGET, help="Destination directory (default: repos/click)")
    parser.add_argument("--verify-only", action="store_true", help="Only verify existing checkout without cloning")
    args = parser.parse_args()

    if args.verify_only:
        if not verify_click_repo(args.target.resolve()):
            print(f"ERROR: {args.target} is not a clean checkout of {CLICK_COMMIT}", file=sys.stderr)
            sys.exit(1)
        print(f"OK: {args.target} verified at {CLICK_COMMIT}")
        return

    setup_click_repo(args.target)


if __name__ == "__main__":
    main()
