# MutationGate — Demo Walkthrough Report

**Server URL:** `http://127.0.0.1:3001/` *(port 3000 was occupied by a stale process from an earlier session, so a fresh server was started on port 3001)*  
**Viewport:** `1920x1080` *(browser tool API does not support 125% CSS zoom; set 125% zoom manually in Chrome/Edge when recording)*

---

## 1. Browser Walkthrough Observations (Scenes 1–3)

- **Scene 1 (Overview):**
  - Track 1 Environment Badge: `Docker: UP | Harbor: 0.25.0 | Click: pinned`
  - Repository Metadata: `pallets/click 8.5.1 | base_commit=cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 | tasks=5 | harbor_all_passed=true | triad_accepted=5`
- **Scene 2 (Track 1 Panel — 5 Tasks):**
  1. `track1_types_new_param_type_42` — `NOP 0`, `Oracle 1`, `Triad: ACCEPTED (mut=0.417)`
  2. `track1_core_cli_option_rule_143` — `NOP 0`, `Oracle 1`, `Triad: ACCEPTED (mut=1)`
  3. `track1_core_group_hook_244` — `NOP 0`, `Oracle 1`, `Triad: ACCEPTED (mut=0.667)`
  4. `track1_decorators_help_introspection_345` — `NOP 0`, `Oracle 1`, `Triad: ACCEPTED (mut=0.5)`
  5. `track1_core_context_lifecycle_446` — `NOP 0`, `Oracle 1`, `Triad: ACCEPTED (mut=1)`
- **Scene 3 (Package Inspector on `track1_types_new_param_type_42`):**
  - Displayed `instruction.md`, `solution/fix.patch` (`class ByteSize(ParamType)`), `task.toml` (`schema_version = "1.4"`, `base_commit = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"`), `fail_to_pass` (3 tests), `pass_to_pass` (4 files), and Harbor NOP/Oracle Docker logs.
- **Discrepancies vs. Script Text:**
  1. Badges render `NOP 0` and `Oracle 1` (JavaScript strips `.0` on float `0.0` / `1.0`), and Triad badges show `mut=0.417`, `mut=1`, `mut=0.667`, `mut=0.5`, `mut=1`.
  2. Metadata line includes `| tasks=5 | harbor_all_passed=true | triad_accepted=5`.
  3. Antigravity's browser subagent captures screenshots (`demo_output/browser_inspector_screenshot.png`) rather than an `.mp4` video file; use OBS or Win+G on `http://127.0.0.1:3001/` + terminal for the final video recording.

---

## 2. Live Harbor Terminal Scene (`demo_output/nop.log` & `demo_output/oracle.log`)

- **NOP (`harbor run -p artifacts\generated_tasks\track1_types_new_param_type_42 -a nop -k 1 -o artifacts\demo_nop --no-delete -y`):**
  - **Observed Reward:** **`0.0`** (`Mean: 0.000`, `Trials: 1`, `Exceptions: 0`, runtime `38s`)
- **Oracle (`harbor run -p artifacts\generated_tasks\track1_types_new_param_type_42 -a oracle -k 1 -o artifacts\demo_oracle --no-delete -y`):**
  - **Observed Reward:** **`1.0`** (`Mean: 1.000`, `Trials: 1`, `Exceptions: 0`, runtime `51s`)
