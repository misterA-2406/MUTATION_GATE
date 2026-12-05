# MutationGate — Judge Demo Script (3–5 Minutes)

**Core Message:** *"Don't just generate coding tasks. Prove they are worth solving."*  
**Target Repository:** `pallets/click` `8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)  
**Entry Point:** Click **"Start Judge Demo"** in the top bar (or **"30s Overview"** on the Command Centre for a rapid 5-step summary).

---

### Scene 1 — The Problem (`01 Command Centre`)
> "Real-world repositories like `pallets/click` have thousands of lines of interdependent code. Generating toy coding exercises is easy, but how do we generate genuine engineering challenges from real software—and prove they are valid, solvable, and properly tested?"

### Scene 2 — Repository Intelligence (`02 Repo Intelligence`)
> "MutationGate starts by parsing Click's AST and subsystem structure across `core.py`, `types.py`, and `decorators.py`. Instead of random snippets, it grounds each task in an unaddressed public API and maps its existing regression test suite."

### Scene 3 — Track 1 Task Generation (`03 Task Studio`)
> "Here are all five Track 1 Click tasks, each targeting a distinct subsystem. Let's inspect `Option(conflicts_with=...)` (`track1_core_cli_option_rule_143`): we have the user problem, behavioral requirement, the exact `fix.patch` diff, feature tests, and Click's regression tests."

### Scene 4 — The Verification Challenge (`04 Adaptive Triad`)
> "Generating a task and a patch isn't enough. How do we know the tests actually catch bugs, don't cheat, and require a real implementation? That's why we built the **Adaptive Triad Quality Gate**."

### Scene 5 — Signal 1: Mutation Diagnostics (`06 Mutation Explorer`)
> "First, Mutation Diagnostics injects synthetic code faults—like flipping conditional operators—into the patched code. On `conflicts_with`, the feature tests kill 100% of executed mutants (and 41.7% to 100% across all five tasks)."

### Scene 6 — Signal 2: OracleShield (`04 Adaptive Triad`)
> "Second, OracleShield runs five static AST checks scoped to patch-touched definitions—detecting hardcoded expected values, monkeypatching, skipped assertions, suspicious behavior, and spec contradictions. All five tasks pass with zero hard fails."

### Scene 7 — Signal 3: AgentProbe — Honest Mode (`04 Adaptive Triad`)
> "Third, AgentProbe checks solvability. We are completely transparent here: our archived runs used `naive_baseline_stub` (which fails as expected), while live independent LLM coding-agent evaluation requires `MUTATIONGATE_LLM_API_KEY`. MutationGate never fakes LLM runs."

### Scene 8 — Triad Decisions (`01 Command Centre`)
> "Combining all three orthogonal signals, all five Track 1 Click tasks earn an **ACCEPTED** verdict."

### Scene 9 — Harbor 0.25.0 Validation (`05 Harbor Centre`)
> "Next, we export each task into a standard **Harbor 0.25.0** container package and run both `NOP` (unpatched repo) and `Oracle` (reference patch). In our archived Docker runs, every single task scored **NOP = 0.0** and **Oracle = 1.0**—and judges can inspect every file and CLI log right here."

### Scene 10 — Final Proof (`07 Evidence Vault`)
> "Finally, everything lands in the Forensic Evidence Vault: base commit SHA, `patch_sha256`, Triad JSON, and Harbor rewards, all inspectable and downloadable. **MutationGate doesn't just create coding challenges—it creates challenges with inspectable evidence.**"
