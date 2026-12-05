# MutationGate — Frontend Known Limitations

1. **Archived vs. Live LLM AgentProbe:**
   - The 5 archived Track 1 `pallets/click` tasks were evaluated with `AgentProbe` in `naive_baseline_stub` mode (`fail`), not an external live LLM coding agent. Live LLM evaluation requires `MUTATIONGATE_LLM_API_KEY` in **Live Mode** and is explicitly disclosed in the UI.
2. **Track 1 Mutation Explorer Detail Granularity:**
   - `artifacts/triad/{task_id}.json` stores aggregate mutation counts (`mutants_generated`, `mutants_executed`, `mutants_killed`, `mutants_surviving`), `operator_mix`, and `surviving_examples`, rather than per-mutant line diffs for every killed mutant. Live custom evaluations in `03 Task Studio` → `04 Adaptive Triad` display individual mutant line diffs.
3. **Live Harbor 0.25.0 Execution:**
   - Triggering live `POST /api/track1/tasks/{task_id}/validate-harbor` requires Docker Desktop running and the `harbor` CLI installed; otherwise the backend returns HTTP `503` and the UI surfaces the error cleanly without faking completion.
4. **Statistical Scope in Calibration Lab:**
   - The Calibration Lab displays the `n=40` exploratory pilot (`pearson_r = 0.0`, `spearman_rho = 0.0`). As stated in the UI, this sample cannot establish universal statistical causality.
5. **No Build Pipeline / External CDN:**
   - By design, the frontend is a self-contained FastAPI SPA with inline SVGs and zero external CDN dependencies (such as external icon/chart libraries) so it works reliably offline during live judging.
