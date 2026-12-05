# MutationGate — Demo Rehearsal Checklist

## Pre-Demo Environment Check
- [ ] Start FastAPI server: `.venv\Scripts\python.exe -m uvicorn mutationgate.api:app --host 127.0.0.1 --port 8000`
- [ ] Open `http://127.0.0.1:8000` in browser (1440x900 or 1366x768 recommended).
- [ ] Verify topbar status badge reads **`Backend: Online`**.
- [ ] Verify mode is set to **`Evidence Mode`** (`ARCHIVED EVIDENCE MODE` banner visible) for instant, reliable judge walkthroughs.
- [ ] Verify `pallets/click 8.5.1` (`cf19179e`) and `5` Track 1 tasks load on **01 Command Centre**.

## Walkthrough Verification
- [ ] Click **"Start Judge Demo"** and step through Scenes 1–10.
- [ ] Confirm `03 Task Studio` shows `track1_core_cli_option_rule_143` (`Option(conflicts_with=...)`) with `fix.patch` diff and `test_feature_conflicts_with.py`.
- [ ] Confirm `04 Adaptive Triad` shows Signal 1 (Mutation), Signal 2 (OracleShield), and Signal 3 (AgentProbe with honest `naive_baseline_stub` note).
- [ ] Confirm `05 Harbor Centre` shows `NOP: 0` and `Oracle: 1` for all 5 tasks and opens the Package Files tree on **Inspect Package**.
- [ ] Confirm `07 Evidence Vault` renders clean `Copy JSON` and `Download` buttons.

## Live Mode Readiness (Optional if Judges Ask)
- [ ] If demonstrating **Live Mode**, toggle `Live Mode` in the topbar.
- [ ] Confirm Docker Desktop is running if demonstrating live Harbor `0.25.0` validation (`Sidebar` shows `Docker: UP | Harbor: 0.25.0`).
- [ ] Confirm `MUTATIONGATE_LLM_API_KEY` is set only if demonstrating live external LLM AgentProbe; otherwise explain the `naive_baseline` / `template-only` modes honestly.
