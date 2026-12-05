# MutationGate Phase 3 — Repository Capability Matrix

**Date:** December 5, 2026

| Repository | Ingestion & AST Indexing | Task Planning (`TaskPlanner`) | Task Generation & Pre-Flight | Triad Quality Gate | Harbor 0.25.0 Export | Harbor Docker Validation | Overall Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`pallets/click`** (`8.5.1`, `cf19179e`) | **Verified** (`PythonAdapter`, `ast.parse`) | **Verified** (`plan_track1_features`, 5 subsystems) | **Verified** (`RepoTaskFactory`, 5 blueprints) | **Verified** (`5/5 ACCEPTED`) | **Verified** (`5/5` packages) | **Verified** (`5/5` NOP `0.0` / Oracle `1.0`) | **Production Baseline** |
| **`fastapi/fastapi`** | **Supported** (`PythonAdapter`, `source_root="."`) | **Supported** (`plan_general_features`) | **LLM-gated** (`RepoGroundedGenerator`, requires `MUTATIONGATE_LLM_API_KEY`; tested with local fixture) | **Supported** (`MutationRunner` + `OracleShield`) | **Supported** (parameterized `Dockerfile` + `task.toml`) | **Docker-only** (not run on Render; requires Docker host) | **Beta (Fixture Tested)** |
| **`pydantic/pydantic`** | **Supported** (`PythonAdapter`, `source_root="."`) | **Supported** (`plan_general_features`) | **LLM-gated** (`RepoGroundedGenerator`, requires `MUTATIONGATE_LLM_API_KEY`; tested with local fixture) | **Supported** (`MutationRunner` + `OracleShield`) | **Supported** (parameterized `Dockerfile` + `task.toml`) | **Docker-only** (requires prebuilt `pydantic-core` wheel) | **Beta (Fixture Tested)** |
| **`colinhacks/zod`** | **Experimental** (`TypeScriptAdapter`, regex/TS export scan) | **Supported** (`plan_general_features`) | **Experimental / Tool-gated** (requires Node + `vitest` + `MUTATIONGATE_LLM_API_KEY`) | **Partial** (TS line mutator; `OracleShield` is Python-only) | **Experimental** (`node:20-slim`, `npm ci --ignore-scripts`) | **Not Tested End-to-End** | **Experimental (Not Production-Ready)** |
| **Rust / Go / Java / C++** | **Rejected** (`UnsupportedRepositoryError`) | **N/A** | **N/A** | **N/A** | **N/A** | **N/A** | **Explicitly Unsupported** |
