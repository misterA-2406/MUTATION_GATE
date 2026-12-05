# MutationGate Phase 3 — Test & Acceptance Criteria

**Date:** December 5, 2026

---

## 1. Non-Negotiable Acceptance Gates

1. **Zero Regression on Baseline:**
   - All existing `107` tests in `mutationgate/` continue passing (`0` skipped, `0` failed).
   - `pallets/click` `8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`) Track 1 generation, Triad (`5/5 ACCEPTED`), and Harbor `0.25.0` packages remain bit-for-bit intact.
2. **RepoProfile & LanguageAdapter Unit/Integration Tests:**
   - `PythonAdapter` extracts AST symbols and maps tests accurately on pinned commits of `fastapi/fastapi` and `pydantic/pydantic`.
   - `TypeScriptAdapter` (`colinhacks/zod` experiment) parses exported TS symbols and runs `vitest` (or explicitly reports `node/vitest unavailable` if Node is not installed—never fakes a pass).
   - Unsupported repos (C++, Rust, Go, no-test repos, >cap size) are rejected with clear, structured error codes.
3. **General Task Synthesis & Pre-Flight Tests:**
   - Generated tasks for `fastapi` / `pydantic` pass `check_upstream_novelty`, `git apply --check`, `untouched_feature_fails`, `untouched_regression_passes`, `patched_feature_passes`, `patched_regression_passes`, and `check_instruction_leak` on isolated repo copies.
4. **Harbor Parameterized Export Tests:**
   - Exported Harbor packages for `fastapi`/`pydantic` include valid `task.toml`, `environment/Dockerfile` (with repo-specific dependencies), `solution/fix.patch`, `solution/solve.sh` (LF), and `tests/test.sh` (LF), passing `validate_harbor_package_structure`.
5. **Security & Isolation Regression Tests:**
   - Git clone disables hooks/symlinks and blocks SSRF/redirect-to-private-IP.
   - `scrubbed_env()` strips `RENDER_*`, `DATABASE_URL`, `MUTATIONGATE_*`, and provider API keys.
   - `MUTATIONGATE_PUBLIC_MODE=1` + `MUTATIONGATE_API_TOKEN` enforced on all sensitive endpoints.
6. **Render Container Smoke Test:**
   - `docker build` with web server entrypoint starts `uvicorn` cleanly, `GET /api/health` returns `200` within `2s`, `MUTATIONGATE_DB_PATH` persists state across container restarts, and `docker_daemon_running: false` causes Harbor live validation to return `503` honestly.
