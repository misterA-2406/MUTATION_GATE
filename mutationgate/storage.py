"""Lightweight SQLite persistence layer for MutationGate (Phase 6).

Persists ingested repositories, quality-gate evaluation history, background
Track 1 pipeline jobs, and Track 1 task records across server restarts while
keeping all existing artifacts/*.json files readable and compatible.
"""

from __future__ import annotations

import json
import os
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional


DEFAULT_DB_PATH = Path("artifacts/mutationgate.db")


class StateStore:
    """Thread-safe SQLite state store for MutationGate API & workbench."""

    def __init__(self, db_path: Optional[Path] = None):
        env_path = os.environ.get("MUTATIONGATE_DB_PATH")
        self.db_path = Path(env_path) if env_path else (db_path or DEFAULT_DB_PATH)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS ingested_repos (
                    repo_path TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    commit_sha TEXT,
                    payload_json TEXT NOT NULL,
                    updated_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS evaluations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id TEXT NOT NULL,
                    version INTEGER NOT NULL,
                    decision TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at REAL NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_eval_task_id ON evaluations(task_id);
                CREATE TABLE IF NOT EXISTS jobs (
                    job_id TEXT PRIMARY KEY,
                    job_type TEXT NOT NULL,
                    status TEXT NOT NULL,
                    progress TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL,
                    result_json TEXT,
                    error TEXT
                );
                CREATE TABLE IF NOT EXISTS track1_tasks (
                    task_id TEXT PRIMARY KEY,
                    base_commit TEXT NOT NULL,
                    patch_sha256 TEXT NOT NULL,
                    triad_verdict TEXT,
                    harbor_passed INTEGER,
                    payload_json TEXT NOT NULL,
                    updated_at REAL NOT NULL
                );
                """
            )

    # --- Ingested Repos ---
    def save_repo(self, repo_path: str, repository: Dict[str, Any], candidates: List[Dict[str, Any]]) -> None:
        now = time.time()
        payload = json.dumps({"repository": repository, "candidates": candidates})
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO ingested_repos (repo_path, name, commit_sha, payload_json, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(repo_path) DO UPDATE SET
                    name=excluded.name,
                    commit_sha=excluded.commit_sha,
                    payload_json=excluded.payload_json,
                    updated_at=excluded.updated_at
                """,
                (repo_path, repository.get("name", ""), repository.get("commit_sha"), payload, now),
            )

    def list_repos(self) -> Dict[str, Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT repo_path, payload_json FROM ingested_repos ORDER BY updated_at ASC").fetchall()
        return {r["repo_path"]: json.loads(r["payload_json"]) for r in rows}

    # --- Evaluations ---
    def save_evaluation(self, task_id: str, version: int, decision: str, payload: Dict[str, Any]) -> None:
        now = time.time()
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO evaluations (task_id, version, decision, payload_json, created_at) VALUES (?, ?, ?, ?, ?)",
                (task_id, version, decision, json.dumps(payload), now),
            )

    def get_evaluations(self, task_id: str) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT payload_json FROM evaluations WHERE task_id = ? ORDER BY version ASC, id ASC",
                (task_id,),
            ).fetchall()
        return [json.loads(r["payload_json"]) for r in rows]

    def get_all_evaluations(self) -> Dict[str, List[Dict[str, Any]]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT task_id, payload_json FROM evaluations ORDER BY version ASC, id ASC").fetchall()
        out: Dict[str, List[Dict[str, Any]]] = {}
        for r in rows:
            out.setdefault(r["task_id"], []).append(json.loads(r["payload_json"]))
        return out

    # --- Jobs ---
    def create_job(self, job_id: str, job_type: str, progress: str = "queued") -> Dict[str, Any]:
        now = time.time()
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO jobs (job_id, job_type, status, progress, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                (job_id, job_type, "queued", progress, now, now),
            )
        return self.get_job(job_id)  # type: ignore[return-value]

    def update_job(
        self,
        job_id: str,
        *,
        status: Optional[str] = None,
        progress: Optional[str] = None,
        result: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None,
    ) -> None:
        now = time.time()
        with self._lock, self._connect() as conn:
            cur = conn.execute("SELECT * FROM jobs WHERE job_id = ?", (job_id,)).fetchone()
            if not cur:
                return
            conn.execute(
                """
                UPDATE jobs SET status=?, progress=?, updated_at=?, result_json=?, error=? WHERE job_id=?
                """,
                (
                    status or cur["status"],
                    progress or cur["progress"],
                    now,
                    json.dumps(result) if result is not None else cur["result_json"],
                    error if error is not None else cur["error"],
                    job_id,
                ),
            )

    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            r = conn.execute("SELECT * FROM jobs WHERE job_id = ?", (job_id,)).fetchone()
        if not r:
            return None
        return {
            "job_id": r["job_id"],
            "job_type": r["job_type"],
            "status": r["status"],
            "progress": r["progress"],
            "created_at": r["created_at"],
            "updated_at": r["updated_at"],
            "result": json.loads(r["result_json"]) if r["result_json"] else None,
            "error": r["error"],
        }

    def list_jobs(self, limit: int = 20) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT * FROM jobs ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
        return [
            {
                "job_id": r["job_id"],
                "job_type": r["job_type"],
                "status": r["status"],
                "progress": r["progress"],
                "created_at": r["created_at"],
                "updated_at": r["updated_at"],
                "result": json.loads(r["result_json"]) if r["result_json"] else None,
                "error": r["error"],
            }
            for r in rows
        ]

    # --- Track 1 Tasks ---
    def save_track1_task(
        self,
        task_id: str,
        base_commit: str,
        patch_sha256: str,
        triad_verdict: Optional[str],
        harbor_passed: Optional[bool],
        payload: Dict[str, Any],
    ) -> None:
        now = time.time()
        hp = None if harbor_passed is None else (1 if harbor_passed else 0)
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO track1_tasks (task_id, base_commit, patch_sha256, triad_verdict, harbor_passed, payload_json, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(task_id) DO UPDATE SET
                    base_commit=excluded.base_commit,
                    patch_sha256=excluded.patch_sha256,
                    triad_verdict=excluded.triad_verdict,
                    harbor_passed=excluded.harbor_passed,
                    payload_json=excluded.payload_json,
                    updated_at=excluded.updated_at
                """,
                (task_id, base_commit, patch_sha256, triad_verdict, hp, json.dumps(payload), now),
            )

    def list_track1_tasks(self) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT task_id, base_commit, patch_sha256, triad_verdict, harbor_passed, payload_json, updated_at FROM track1_tasks ORDER BY updated_at DESC"
            ).fetchall()
        out: List[Dict[str, Any]] = []
        for r in rows:
            payload = json.loads(r["payload_json"])
            payload.setdefault("task_id", r["task_id"])
            payload.setdefault("base_commit", r["base_commit"])
            payload.setdefault("patch_sha256", r["patch_sha256"])
            payload["triad_verdict"] = r["triad_verdict"]
            payload["harbor_passed"] = None if r["harbor_passed"] is None else bool(r["harbor_passed"])
            payload["updated_at"] = r["updated_at"]
            out.append(payload)
        return out

    def get_track1_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            r = conn.execute(
                "SELECT task_id, base_commit, patch_sha256, triad_verdict, harbor_passed, payload_json, updated_at FROM track1_tasks WHERE task_id = ?",
                (task_id,),
            ).fetchone()
        if not r:
            return None
        payload = json.loads(r["payload_json"])
        payload["triad_verdict"] = r["triad_verdict"]
        payload["harbor_passed"] = None if r["harbor_passed"] is None else bool(r["harbor_passed"])
        payload["updated_at"] = r["updated_at"]
        return payload
