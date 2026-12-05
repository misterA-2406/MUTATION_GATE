# MutationGate — Public GitHub Release Audit

**Date:** December 5, 2026  
**Current Branch:** `master` (`HEAD`: `65431ba`, uncommitted Phase 3 changes present — not committed/pushed)

---

## 1. Repository Hygiene & Secrets Check
- **Secret Scan (`mutationgate/`, `scripts/`, `engineering/`):** `0` real API keys, tokens, or credentials found (`SECRET_HITS: []`).
- **`.gitignore`:** Excludes `.env*`, `.venv/`, `__pycache__/`, `repos/`, `*.db`, `artifacts/mutationgate.db`, `*.log`, `*.tmp`, `artifacts/demo_nop/`, `artifacts/demo_oracle/`.
- **Cleanup Recommended Before Public Push:**
  - Untracked `engineering/FINAL_REGRESSION_REPORT.zip` should be removed before committing.
  - Large root archives (`audit.zip`, `research.zip`, `submission_bundle.zip`, `Innodata AI Hackathon - Participant Submission Process and Guidelines.pdf`) and `demo_output/mutationgate_demo.mp4` exist on disk—decide whether to keep or exclude `*.zip` / `*.mp4` before pushing to GitHub.

## 2. Documentation & Verification Status
- **[README.md](file:///c:/Users/Alence/Downloads/Hackathons/Innodata%20AI%20Hackathon/Innodata%20AI%20Hackathon/README.md):** Updated for Phase 2.1 + Phase 3 (`113` tests, 9-view Workbench, `GET /api/profiles`, Render deployment links); all relative markdown links verified present.
- **Test Suite (verified prior to release-prep doc edits):** `113 passed, 0 failed, 0 skipped` (`.venv\Scripts\python.exe -m pytest mutationgate -q`).
- **Render Container (`Dockerfile.render`):** Built (`mutationgate:render-test`) and smoke-tested (`GET /api/health` 200, `GET /api/profiles` 200, `X-MutationGate-Token` 401/200, Harbor 503).

## 3. Screenshots & Demo Recording
- **Captured Screenshot:** [harbor_centre.png](file:///c:/Users/Alence/Downloads/Hackathons/Innodata%20AI%20Hackathon/Innodata%20AI%20Hackathon/docs/screenshots/harbor_centre.png) (host-verified via `browser` subagent `5164e2c6-e988-4630-a841-2f31bab253b5` on `http://127.0.0.1:3056/`).
- **Existing Video Asset:** `demo_output/mutationgate_demo.mp4` and `demo_output/DEMO_WALKTHROUGH_REPORT.md` already exist in the repository. `ffmpeg` is not installed on PATH in this environment, so automated audio narration/re-encoding was not run.
- **Manual Narration Instructions (if needed):**
  1. Start the server: `.\.venv\Scripts\python.exe -m uvicorn mutationgate.api:app --host 127.0.0.1 --port 3000`
  2. Click **Start Judge Demo** in the top bar to step through all 10 scenes using [DEMO_SCRIPT.md](file:///c:/Users/Alence/Downloads/Hackathons/Innodata%20AI%20Hackathon/Innodata%20AI%20Hackathon/submission/DEMO_SCRIPT.md), recording screen + mic with OBS Studio or Windows Clipchamp.
