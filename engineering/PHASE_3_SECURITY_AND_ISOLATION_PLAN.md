# MutationGate Phase 3 — Security and Isolation Plan

**Date:** December 5, 2026

---

## 1. Threat Model for Untrusted GitHub Repositories

When MutationGate ingests and executes tests/patches from external GitHub repositories (`fastapi`, `pydantic`, `zod`, or user-submitted URLs), untrusted repository code can attempt:
- **Code execution on import/test:** Malicious `setup.py`, `pyproject.toml` build hooks, `conftest.py`, or `package.json` `postinstall` scripts.
- **SSRF & Git abuse:** Redirects to private/loopback IPs, `.git/hooks`, or symlink traversal outside the workspace.
- **Resource exhaustion:** Fork bombs, infinite loops, or multi-GB repository clones.
- **Secret exfiltration:** Reading `MUTATIONGATE_LLM_API_KEY`, `MUTATIONGATE_API_TOKEN`, or cloud credentials from environment variables or host files.

---

## 2. Preserved & Extended Controls

| Layer | Control | Implementation Target |
| :--- | :--- | :--- |
| **Commit Pinning & Provenance** | Require 40-char `commit_sha`, clean tree, and `patch_sha256` in all manifests and SQLite records | `ingestion.py`, `storage.py` (preserve) |
| **Git Clone Hardening** | HTTPS-only, no embedded credentials, DNS/private-IP SSRF check, `-c core.hooksPath=/dev/null -c core.symlinks=false`, `git -c http.followRedirects=false` (or re-validate redirect target), `max_size_mb` cap | `security.py`, `ingestion.py` |
| **Dependency Install Safety** | For untrusted Python/Node repos: never run `npm install` without `--ignore-scripts`; prefer pre-built Harbor Docker images or isolated worker containers over host `pip install` | `profiles.py`, `harbor_exporter.py` |
| **Isolated Execution Workers** | Separate **Control Plane** (FastAPI + SQLite) from **Execution Workers** (ephemeral Docker container or `--network=none` worker subprocess with non-root UID, read-only rootfs where possible, `RLIMIT_CPU`, `RLIMIT_AS`, `RLIMIT_NPROC`) | `sandbox.py` + `worker.py` (proposed) |
| **Credential Isolation** | Keep `scrubbed_env()` stripping all `KEY`, `TOKEN`, `SECRET`, `PASSWORD`, `AWS_`, `OPENAI_`, `RENDER_` env vars; never pass API keys into test/mutant subprocesses or Docker build args | `sandbox.py` (extend with `RENDER_`, `DATABASE_URL`) |
| **API & Public Mode Guards** | Require `MUTATIONGATE_API_TOKEN` + `MUTATIONGATE_PUBLIC_MODE=1` on any exposed deployment; block arbitrary local filesystem paths; enforce request size & concurrency limits (`max_concurrent_jobs`) | `api.py`, `security.py` |

---

## 3. Honest Isolation Boundaries

- **Host Subprocess (`sandbox.py`):** Provides env scrubbing, timeout/process-tree kill, and POSIX `RLIMIT_*`, but **shares the host kernel and network** on Render/Linux and lacks memory/network limits on Windows. Must only run trusted/allowlisted repos unless wrapped in a container/VM.
- **Containerized Worker (Docker / Harbor):** Provides filesystem, PID, and `--network=none` isolation for untrusted test execution.
- **No Paid Sandbox SaaS Required:** Uses standard Docker `--network=none --cap-drop=ALL --read-only` (with tmpfs `/tmp`) when Docker is available, and falls back to `sandbox.py` with strict `APPROVED_TRACK1_REPOS` allowlisting when Docker is unavailable.
