# MutationGate — Track 1 End-to-End Live Demo Script

**Event:** Innodata AI Hackathon 2026 — Track 1: Coding Task Factory  
**Team:** ProofForge  

## 1. Launch Workbench
```powershell
.\.venv\Scripts\python.exe -m uvicorn mutationgate.api:app --host 127.0.0.1 --port 3000
```
Open `http://127.0.0.1:3000`.

## 2. Walkthrough Sequence (Real Data Only)
1. **Environment & Approved Repo Status (01 Command Centre):** Point out the `Evidence Mode` / `Live Mode` toggle, `pallets/click 8.5.1` (`cf19179e`), the 9-node Interactive Verification Graph, and click **Start Judge Demo** for the 10-scene guided walkthrough.
2. **Five Distinct Click Tasks:** Show all 5 generated tasks in the **Track 1 Harbor 0.25.0 Task Factory & Verification Matrix** (`ByteSize`, `Option(conflicts_with=...)`, `Group.pre_invoke()`, `click.help_json_option`, `Context(default_map_file=...)`), each showing **NOP `0.0`**, **Oracle `1.0`**, and **Triad `ACCEPTED`**.
3. **Package & Harbor Log Inspection (05 Harbor Centre):** Click **Inspect Package** on `track1_core_cli_option_rule_143` to show all real package files (`instruction.md`, `solution/fix.patch`, `solution/solve.sh`, `task.toml`, `tests/run_eval.py`, `tests/test.sh`, `fail_to_pass.json`, `pass_to_pass.json`) and resolved Harbor `nop_cli.log` / `oracle_cli.log`.
4. **Live Harbor CLI Proof (Terminal):**
   ```powershell
   .\.venv\Scripts\harbor.exe run -p artifacts\generated_tasks\track1_types_new_param_type_42 -a nop -k 1 -o artifacts\demo_nop --no-delete -y
   .\.venv\Scripts\harbor.exe run -p artifacts\generated_tasks\track1_types_new_param_type_42 -a oracle -k 1 -o artifacts\demo_oracle --no-delete -y
   ```
5. **Triad Anti-Cheat & Mutation Proof:** Show `artifacts/triad/summary.json` (mutation kill rates `0.417`–`1.000`, OracleShield `0` hard fails, `naive_baseline = fail`).
