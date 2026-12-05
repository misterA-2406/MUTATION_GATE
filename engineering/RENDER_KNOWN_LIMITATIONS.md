# MutationGate — Render Known Limitations

1. **No Docker-in-Docker / Harbor Live Execution on Render:**
   - Standard Render Web Services do not provide `/var/run/docker.sock`. `POST /api/track1/tasks/{task_id}/validate-harbor` returns `HTTP 503` on Render. Live Harbor Docker validation requires a local Docker Desktop / Linux Docker host or a separate external Docker worker.
2. **Single-Worker Concurrency (`--workers 1`, `Semaphore(1)`):**
   - To prevent SQLite lock contention and OOM on 512 MB–2 GB Render instances, background Track 1 jobs are serialized one at a time.
3. **Render Free Tier Ephemerality:**
   - Render Free tier does not support Persistent Disks; SQLite (`/var/data/mutationgate.db`) and any live-exported files are lost on container restart or 15-minute idle spin-down. Use Render Starter (`render.yaml`) for persistent state.
4. **General Repo Synthesis Requires LLM Key:**
   - Generating novel tasks for `fastapi/fastapi` or `pydantic/pydantic` via `RepoGroundedGenerator` requires `MUTATIONGATE_LLM_API_KEY` or `OPENAI_API_KEY`; without it, synthesis raises an explicit error rather than fabricating tasks.
5. **TypeScript (`colinhacks/zod`) Experimental Status:**
   - `TypeScriptAdapter` reports `status="unavailable"` when Node.js / `node_modules` is absent (as in `Dockerfile.render`) and has not been validated end-to-end against a full live `colinhacks/zod` Harbor container.
