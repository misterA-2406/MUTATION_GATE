"""Security validation helpers for repository ingestion, execution isolation, and API safety."""

from __future__ import annotations

import ipaddress
import os
import socket
from pathlib import Path
from typing import Optional, Tuple
from urllib.parse import urlparse


APPROVED_REMOTE_HOSTS = {
    "github.com",
}

APPROVED_REPO_PATH_PREFIXES = (
    "/pallets/click",
    "/fastapi/fastapi",
    "/pydantic/pydantic",
    "/colinhacks/zod",
    "/open-source-parsers/jsoncpp",
)


_NAT64_NET = ipaddress.IPv6Network("64:ff9b::/96")


def _is_disallowed_ip(ip_str: str) -> bool:
    """Return True if IP is loopback, private, link-local, multicast, or reserved."""
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return True
    if isinstance(ip, ipaddress.IPv6Address) and ip in _NAT64_NET:
        embedded_v4 = ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF)
        ip = embedded_v4
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def validate_remote_git_url(repo_url: str, enforce_allowlist: Optional[bool] = None) -> Tuple[str, str]:
    """Validate an HTTPS Git URL against SSRF, credential injection, and optional allowlist.

    Returns (normalized_url, host) or raises ValueError.
    """
    if not repo_url or not isinstance(repo_url, str):
        raise ValueError("Repository URL must be a non-empty string.")

    parsed = urlparse(repo_url.strip())
    if parsed.scheme.lower() != "https" or not parsed.netloc:
        raise ValueError(f"Rejected git URL '{repo_url}': only https:// URLs are allow-listed.")

    if parsed.username or parsed.password:
        raise ValueError("Rejected git URL: embedded credentials are not permitted.")

    host = (parsed.hostname or "").lower()
    if not host:
        raise ValueError("Rejected git URL: missing hostname.")

    if host in {"localhost", "127.0.0.1", "::1"} or host.endswith(".local"):
        raise ValueError(f"Rejected git URL host '{host}': loopback/local hosts are blocked.")

    # Resolve DNS and block private/loopback/link-local/reserved IPs (SSRF protection)
    try:
        infos = socket.getaddrinfo(host, parsed.port or 443, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise ValueError(f"Cannot resolve git host '{host}': {exc}") from exc

    if not infos:
        raise ValueError(f"No DNS records resolved for git host '{host}'.")

    for info in infos:
        ip_str = info[4][0]
        if _is_disallowed_ip(ip_str):
            raise ValueError(f"Rejected git URL host '{host}': resolves to non-public IP {ip_str}.")

    if enforce_allowlist is None:
        enforce_allowlist = os.environ.get("MUTATIONGATE_ALLOW_UNLISTED_REMOTES", "0") != "1"

    if enforce_allowlist:
        path_norm = parsed.path.rstrip("/").removesuffix(".git").lower()
        if host not in APPROVED_REMOTE_HOSTS or not any(
            path_norm == p or path_norm.startswith(p + "/") for p in APPROVED_REPO_PATH_PREFIXES
        ):
            raise ValueError(
                f"Rejected git URL '{repo_url}': only approved Track 1 repositories are allowed "
                f"when MUTATIONGATE_ALLOW_UNLISTED_REMOTES!=1."
            )

    return repo_url.strip(), host


def validate_local_repo_path(repo_path: str, workspace_root: Optional[Path] = None) -> Path:
    """Validate a local repository path against system-directory access and public-mode restrictions."""
    if not repo_path or not isinstance(repo_path, str):
        raise ValueError("Repository path must be a non-empty string.")

    resolved = Path(repo_path).resolve()
    if not resolved.exists() or not resolved.is_dir():
        raise ValueError(f"Repository path does not exist or is not a directory: {repo_path}")

    # Block obvious sensitive OS roots
    blocked_roots = [
        Path("/etc"),
        Path("/proc"),
        Path("/sys"),
        Path("/root"),
        Path("C:/Windows"),
        Path("C:/Program Files"),
    ]
    for root in blocked_roots:
        try:
            if resolved == root.resolve() or root.resolve() in resolved.parents:
                raise ValueError(f"Access denied: '{repo_path}' is inside a restricted system directory.")
        except Exception:
            pass

    if os.environ.get("MUTATIONGATE_PUBLIC_MODE", "0") == "1":
        ws = (workspace_root or Path.cwd()).resolve()
        allowed_bases = [ws / "repos", ws / "sample_repos"]
        if not any(resolved == b.resolve() or b.resolve() in resolved.parents for b in allowed_bases):
            raise ValueError("Access denied in public mode: only workspace repos/ and sample_repos/ are allowed.")

    return resolved


def redact_secrets(text: str) -> str:
    """Redact common API key / token patterns from logs or error messages."""
    import re
    patterns = [
        (r"sk-[A-Za-z0-9_\-]{10,}", "sk-[REDACTED]"),
        (r"Bearer\s+[A-Za-z0-9_\-\.]{10,}", "Bearer [REDACTED]"),
        (r"(?i)(api[_-]?key|token|secret|password)\s*[=:]\s*['\"]?[^\s'\";]+", r"\1=[REDACTED]"),
    ]
    out = text
    for pat, rep in patterns:
        out = re.sub(pat, rep, out)
    return out
