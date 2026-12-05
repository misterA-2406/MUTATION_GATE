# MutationGate — Render Deployment Instructions

## 1. Render Dashboard Settings (Web Service — Docker)

- **Repository:** Your GitHub repository (`main` / `master`)
- **Runtime:** `Docker`
- **Dockerfile Path:** `./Dockerfile.render`
- **Plan:** `Starter` (required for Persistent Disk; Free tier has ephemeral disk and spin-down)
- **Health Check Path:** `/api/health`
- **Persistent Disk:**
  - **Name:** `mutationgate-data`
  - **Mount Path:** `/var/data`
  - **Size:** `2 GB`

*(Alternatively, deploy directly via [render.yaml](file:///c:/Users/Alence/Downloads/Hackathons/Innodata%20AI%20Hackathon/Innodata%20AI%20Hackathon/render.yaml) as a Render Blueprint.)*

---

## 2. Required Environment Variables

| Key | Value | Secret? | Notes |
| :--- | :--- | :---: | :--- |
| `MUTATIONGATE_DB_PATH` | `/var/data/mutationgate.db` | No | Persists SQLite state on Render Disk |
| `MUTATIONGATE_PUBLIC_MODE` | `1` | No | Blocks arbitrary local filesystem ingestion |
| `MUTATIONGATE_API_TOKEN` | `<strong-random-token>` | **Yes** | Required for UI Settings & protected API calls |
| `MUTATIONGATE_CORS_ORIGINS` | `https://<your-service>.onrender.com` | No | Restricts browser CORS to your Render URL |
| `MUTATIONGATE_LLM_API_KEY` | `<optional-openai-compatible-key>` | **Yes** | Optional; enables live `AgentProbe(runner_name="llm")` |

---

## 3. Post-Deploy Verification

1. `curl https://<your-service>.onrender.com/api/health` → expect `200` with `"approved_click_repo_present": true`, `"docker_daemon_running": false`.
2. Open `https://<your-service>.onrender.com/` → open **09 Settings** → paste `MUTATIONGATE_API_TOKEN` into **API Token** to unlock live/protected views.
3. Verify **01 Command Centre** and **05 Harbor Centre** display all 5 archived `pallets/click` `8.5.1` tasks (`ARCHIVED` badges).
