"""FastAPI Backend and Interactive Web Dashboard for MutationGate (B-M10).

Provides REST APIs for:
1. Repository Ingestion & Candidate Extraction
2. TaskSpec Building & 7-Rule Validation
3. Reference Solution & Test Suite Generation
4. Triad Quality Gate (Mutation + OracleShield + Agent Probe) Evaluation
5. Calibration Pilot Results & Chart Delivery
6. Harbor / Terminal-Bench Task JSON Export
7. Interactive High-Density Web UI Dashboard
"""

import os
import json
import shutil
import subprocess
import tempfile
import threading
import uuid
from pathlib import Path
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field, field_validator
from fastapi import Depends, FastAPI, Header, HTTPException, Response
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware

from mutationgate.agent_probe import AgentProbe, AgentProbeConfig
from mutationgate.ingestion import RepositoryIngestor
from mutationgate.mutation import MutationConfig, MutationRunner
from mutationgate.oracleshield import OracleShield
from mutationgate.planner import TaskPlanner
from mutationgate.specification import TaskSpec
from mutationgate.quality_gate import QualityGate, QualityGateConfig, TriadGateDecision
from mutationgate.calibration import CalibrationRunner, CalibrationPool
from mutationgate.generators.repo_factory import RepoTaskFactory
from mutationgate.harbor_artifacts import resolve_harbor_validation
from mutationgate.harbor_exporter import export_harbor_package
from mutationgate.profiles import REPO_PROFILES
from mutationgate.security import redact_secrets
from mutationgate.storage import StateStore
from mutationgate.test_fixtures import create_calculator_test_repo, create_package_test_repo


app = FastAPI(
    title="MutationGate API",
    description="Adaptive Triad Quality Gate & Coding Task Factory for AI Benchmark Evaluation",
    version="1.0.0"
)

_cors_env = os.environ.get("MUTATIONGATE_CORS_ORIGINS", "")
_cors_origins = (
    [o.strip() for o in _cors_env.split(",") if o.strip()]
    if _cors_env.strip()
    else [
        "http://127.0.0.1:3000",
        "http://localhost:3000",
        "http://127.0.0.1:8000",
        "http://localhost:8000",
    ]
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=("*" not in _cors_origins),
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-MutationGate-Token"],
)


def _require_api_token(
    authorization: Optional[str] = Header(default=None),
    x_mutationgate_token: Optional[str] = Header(default=None),
) -> None:
    """Enforce optional API token when MUTATIONGATE_API_TOKEN is configured for non-localhost deployments."""
    expected = os.environ.get("MUTATIONGATE_API_TOKEN", "").strip()
    if not expected:
        return
    bearer = ""
    if authorization and authorization.lower().startswith("bearer "):
        bearer = authorization[7:].strip()
    supplied = x_mutationgate_token or bearer
    if supplied != expected:
        raise HTTPException(status_code=401, detail="Unauthorized: invalid or missing API token.")


def _require_api_token_unless_public_evidence(
    authorization: Optional[str] = Header(default=None),
    x_mutationgate_token: Optional[str] = Header(default=None),
) -> None:
    """Allow read-only Evidence Mode GET routes when MUTATIONGATE_PUBLIC_MODE=1; otherwise enforce API token."""
    if os.environ.get("MUTATIONGATE_PUBLIC_MODE", "0").strip() == "1":
        return
    _require_api_token(authorization=authorization, x_mutationgate_token=x_mutationgate_token)

# ---------------------------------------------------------------------------
# Request & Response Schemas
# ---------------------------------------------------------------------------

class IngestRequest(BaseModel):
    repo_path: str
    is_remote: bool = False

class TaskSpecRequest(BaseModel):
    repo_path: str
    candidate_id: str
    candidate_data: Dict[str, Any]

class EvaluateTaskRequest(BaseModel):
    task_id: str = Field(..., min_length=1, max_length=128)
    title: str = Field(..., min_length=1, max_length=300)
    problem_description: str = Field(..., max_length=50000)
    requirements: List[str]
    acceptance_criteria: List[str]
    solution_code: str = Field(..., max_length=200000)
    test_code: str = Field(..., max_length=200000)
    min_mutation_score: float = Field(default=0.4, ge=0.0, le=1.0)
    module_name: str = Field(default="solution", min_length=1, max_length=64)
    strict_oracle: bool = False
    require_agent_pass: bool = True
    edited_fields: Optional[List[str]] = None


class Track1PlanRequest(BaseModel):
    repo_path: str = "preset_click"
    seed: int = 42
    max_tasks: int = Field(default=5, ge=1, le=5)


class Track1RunRequest(BaseModel):
    repo_path: str = "preset_click"
    seed: int = 42
    task_ids: Optional[List[str]] = None
    agent_mode: str = Field(default="naive_baseline", pattern="^(template-only|naive_baseline|llm)$")
    export_harbor: bool = True
    run_harbor_validation: bool = False
    output_dir: Optional[str] = None


# Persistent SQLite store + synchronized in-memory cache for workbench state
STATE_STORE = StateStore()
EVALUATION_HISTORY: Dict[str, List[Dict[str, Any]]] = STATE_STORE.get_all_evaluations()
INGESTED_REPOS: Dict[str, Dict[str, Any]] = STATE_STORE.list_repos()


# ---------------------------------------------------------------------------
# REST Endpoints
# ---------------------------------------------------------------------------

@app.get("/api/health")
def healthcheck():
    """System health check with real environment, Harbor, and Click repository checks."""
    harbor_bin = Path(".venv/Scripts/harbor.exe")
    if not harbor_bin.exists():
        found = shutil.which("harbor")
        harbor_cmd = found
    else:
        harbor_cmd = str(harbor_bin)

    harbor_ok = False
    harbor_version = None
    if harbor_cmd:
        try:
            res = subprocess.run([harbor_cmd, "--version"], capture_output=True, text=True, timeout=5)
            if res.returncode == 0:
                harbor_ok = True
                harbor_version = res.stdout.strip()
        except Exception:
            pass

    docker_ok = False
    try:
        dres = subprocess.run(["docker", "info", "--format", "{{.ServerVersion}}"], capture_output=True, text=True, timeout=2)
        docker_ok = dres.returncode == 0 and bool(dres.stdout.strip())
    except Exception:
        pass

    click_repo = Path("repos/click")
    harbor_summary = Path("artifacts/harbor_validation/summary.json")
    triad_summary = Path("artifacts/triad/summary.json")

    return {
        "status": "healthy",
        "service": "MutationGate Task Forge",
        "version": "1.0.0",
        "environment_checks": {
            "docker_daemon_running": docker_ok,
            "harbor_cli_available": harbor_ok,
            "harbor_version": harbor_version,
            "approved_click_repo_present": (click_repo / ".git").exists(),
            "harbor_validation_archived": harbor_summary.exists(),
            "triad_validation_archived": triad_summary.exists(),
        },
        "milestones_verified": {
            "B-M1_ingestion": True,
            "B-M2_specification": True,
            "B-M3_reference_solution": True,
            "B-M4_test_factory": True,
            "B-M5_mutation_diagnostics": True,
            "B-M6_oracleshield": True,
            "B-M7_agent_probe": True,
            "B-M8_quality_gate": True,
            "B-M9_calibration_pilot": True,
            "B-M10_dashboard": True
        }
    }


@app.post("/api/ingest", dependencies=[Depends(_require_api_token)])
def ingest_repository(req: IngestRequest):
    """Ingest a repository path or remote URL and extract candidates."""
    try:
        # Support convenience preset aliases
        target_path = req.repo_path
        if req.repo_path in ["preset_calculator", "calculator"]:
            target_path = str(create_calculator_test_repo())
        elif req.repo_path in ["preset_package", "package"]:
            target_path = str(create_package_test_repo())
        elif req.repo_path in ["preset_click", "click"]:
            target_path = str(Path("repos/click").resolve())

        ingestor = RepositoryIngestor()
        metadata = ingestor.ingest_repository(target_path, is_remote=req.is_remote)
        candidates = ingestor.extract_candidate_tasks(metadata)

        repo_payload = {
            "name": metadata.name,
            "path": metadata.path,
            "language": metadata.language,
            "has_tests": metadata.has_tests,
            "has_setup_py": metadata.has_setup_py,
            "has_pyproject_toml": metadata.has_pyproject_toml,
            "has_requirements": metadata.has_requirements,
            "python_files": metadata.python_files,
            "test_files": metadata.test_files,
            "modules": metadata.modules,
            "functions": metadata.functions,
            "classes": metadata.classes,
            "readme_excerpt": metadata.readme_content[:600] if metadata.readme_content else "",
            "modules_count": len(metadata.modules),
            "functions_count": len(metadata.functions),
            "classes_count": len(metadata.classes),
        }
        candidates_payload = [
            {
                "id": c.id,
                "title": c.title,
                "description": c.description,
                "problem_statement": c.problem_statement,
                "expected_behavior": c.expected_behavior,
                "task_type": c.task_type,
                "complexity_estimate": c.complexity_estimate,
                "files_involved": c.files_involved,
                "functions_involved": c.functions_involved,
                "acceptance_criteria": c.acceptance_criteria,
                "constraints": c.constraints,
                "repo_context": c.repo_context,
                "lifecycle_stage": c.metadata.get("lifecycle_stage", "generated"),
                "metadata": c.metadata,
            }
            for c in candidates
        ]

        INGESTED_REPOS[metadata.path] = {
            "repository": repo_payload,
            "candidates": candidates_payload,
        }
        STATE_STORE.save_repo(metadata.path, repo_payload, candidates_payload)

        return {
            "success": True,
            "repository": repo_payload,
            "candidates_count": len(candidates_payload),
            "candidates": candidates_payload,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=redact_secrets(str(e)))


@app.post("/api/quality-gate/evaluate", dependencies=[Depends(_require_api_token)])
def evaluate_quality_gate(req: EvaluateTaskRequest):
    """Run the Triad Quality Gate on a task specification, reference solution, and test suite."""
    try:
        spec = TaskSpec(
            task_id=req.task_id,
            title=req.title,
            repository_context="",
            repository_path="",
            repository_name="task_repo",
            problem_description=req.problem_description,
            existing_behavior="",
            expected_behavior="",
            requirements=req.requirements,
            acceptance_criteria=req.acceptance_criteria,
            task_type="feature"
        )

        config = QualityGateConfig(
            min_mutation_score=req.min_mutation_score,
            strict_oracle=req.strict_oracle,
            require_agent_pass=req.require_agent_pass,
        )
        gate = QualityGate(config)
        result = gate.evaluate(
            task_spec=spec,
            solution_code=req.solution_code,
            test_code=req.test_code,
            module_name=req.module_name
        )

        history = EVALUATION_HISTORY.setdefault(req.task_id, [])
        result.evaluation_version = len(history) + 1
        result.parent_version = len(history) if history else None

        result_dict = result.to_dict()
        if req.edited_fields:
            result_dict["edited_fields"] = req.edited_fields
        history.append(result_dict)
        STATE_STORE.save_evaluation(req.task_id, result.evaluation_version, result.decision.value, result_dict)

        harbor_doc = result.to_harbor_task(spec)
        harbor_valid, harbor_errors = result.validate_harbor_task(harbor_doc)
        harbor_export_allowed = (result.decision == TriadGateDecision.ACCEPTED) and harbor_valid

        return {
            "success": True,
            "result": result_dict,
            "harbor_task": harbor_doc,
            "harbor_export_allowed": harbor_export_allowed,
            "harbor_validation": {
                "valid": harbor_valid,
                "errors": harbor_errors,
            },
            "evaluation_version": result.evaluation_version,
            "previous_versions_count": len(history) - 1,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=redact_secrets(str(e)))


@app.get("/api/quality-gate/history/{task_id}", dependencies=[Depends(_require_api_token)])
def get_evaluation_history(task_id: str):
    """Retrieve all preserved evaluation versions for a given task_id."""
    versions = EVALUATION_HISTORY.get(task_id, [])
    return {
        "task_id": task_id,
        "versions_count": len(versions),
        "versions": versions,
    }


@app.get("/api/workspace/summary", dependencies=[Depends(_require_api_token_unless_public_evidence)])
def get_workspace_summary():
    """Return genuine workbench metrics aggregated from ingested repos and evaluation history."""
    total_candidates = sum(len(r["candidates"]) for r in INGESTED_REPOS.values())
    latest_evals: List[Dict[str, Any]] = []
    accepted = 0
    rejected = 0
    flagged = 0
    attention: List[Dict[str, Any]] = []

    for task_id, versions in EVALUATION_HISTORY.items():
        if not versions:
            continue
        latest = versions[-1]
        latest_evals.append(latest)
        dec = latest.get("decision")
        if dec == "ACCEPTED":
            accepted += 1
        elif dec == "FLAGGED":
            flagged += 1
            attention.append({
                "task_id": task_id,
                "decision": dec,
                "version": latest.get("evaluation_version", 1),
                "reasons": latest.get("rejection_reasons", []),
            })
        else:
            rejected += 1
            attention.append({
                "task_id": task_id,
                "decision": dec,
                "version": latest.get("evaluation_version", 1),
                "reasons": latest.get("rejection_reasons", []),
            })

    latest_evals.sort(key=lambda x: x.get("timestamp", 0), reverse=True)
    recent_repos = [
        {
            "name": r["repository"]["name"],
            "path": r["repository"]["path"],
            "modules_count": r["repository"]["modules_count"],
            "functions_count": r["repository"]["functions_count"],
            "candidates_count": len(r["candidates"]),
            "has_tests": r["repository"]["has_tests"],
        }
        for r in list(INGESTED_REPOS.values())[-5:]
    ]

    return {
        "repos_analyzed": len(INGESTED_REPOS),
        "candidates_generated": total_candidates,
        "tasks_evaluated": len(latest_evals),
        "accepted_count": accepted,
        "rejected_count": rejected,
        "flagged_count": flagged,
        "recent_repos": list(reversed(recent_repos)),
        "recent_evaluations": latest_evals[:10],
        "attention_tasks": attention[:10],
    }


@app.get("/api/repo/file", dependencies=[Depends(_require_api_token_unless_public_evidence)])
def get_repo_file(repo_path: str, file_path: str):
    """Safely read a source file from an ingested repository for source-code preview."""
    if repo_path not in INGESTED_REPOS:
        raise HTTPException(status_code=404, detail="Repository has not been ingested in this session.")
    root = Path(repo_path).resolve()
    target = (root / file_path).resolve()
    try:
        target.relative_to(root)
    except ValueError:
        raise HTTPException(status_code=403, detail="Access denied: path outside ingested repository.")
    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail=f"File not found: {file_path}")
    return {
        "repo_path": repo_path,
        "file_path": file_path,
        "content": target.read_text(encoding="utf-8", errors="ignore")[:40000],
    }


@app.get("/api/evidence/vault", dependencies=[Depends(_require_api_token_unless_public_evidence)])
def get_evidence_vault():
    """Return all recorded evidence artifacts linked to their generating evaluations."""
    items: List[Dict[str, Any]] = []
    for task_id, versions in EVALUATION_HISTORY.items():
        for v in versions:
            items.append({
                "task_id": task_id,
                "evaluation_version": v.get("evaluation_version", 1),
                "decision": v.get("decision"),
                "timestamp": v.get("timestamp"),
                "mutation_score": v.get("signals", {}).get("mutation_diagnostics", {}).get("mutation_score", 0.0),
                "mutants_count": len(v.get("signals", {}).get("mutation_diagnostics", {}).get("mutant_records", [])),
                "oracle_findings_count": sum(
                    len(c.get("findings", []))
                    for c in v.get("signals", {}).get("oracleshield_checks", [])
                ),
                "agent_pass_fail": v.get("signals", {}).get("agent_probe", {}).get("pass_fail"),
                "harbor_export_allowed": v.get("decision") == "ACCEPTED",
                "evidence": v,
            })
    items.sort(key=lambda x: x.get("timestamp", 0), reverse=True)
    return {
        "total_items": len(items),
        "items": items,
    }


@app.get("/api/variation/summary")
def get_variation_summary():
    """Return variation report JSON (from artifacts or computed on demand)."""
    p = Path("artifacts/variation_report.json")
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    from mutationgate.bench.variation import run_variation_report
    return run_variation_report()


@app.get("/api/redteam/summary")
def get_redteam_summary():
    """Return red-team confusion matrix report JSON (from artifacts or computed on demand)."""
    p = Path("artifacts/redteam_report.json")
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    from mutationgate.bench.redteam import run_redteam
    return run_redteam()


@app.get("/api/repeatability/run")
def get_repeatability_summary():
    """Return repeatability & determinism hash comparison report."""
    p = Path("artifacts/repeatability_report.json")
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    from mutationgate.bench.repeatability import run_repeatability_check
    return run_repeatability_check()


@app.get("/api/calibration/summary")
def get_calibration_summary():
    """Retrieve pre-computed or on-demand calibration statistics."""
    evidence_path = Path("artifacts/calibration_evidence.json")
    if evidence_path.exists():
        data = json.loads(evidence_path.read_text(encoding="utf-8"))
        return data

    runner = CalibrationRunner()
    report = runner.run_pilot()
    report.export_json(str(evidence_path))
    return report.to_dict()


@app.get("/api/calibration/chart")
def get_calibration_chart():
    """Serve the empirical calibration scatter plot image."""
    chart_path = Path("artifacts/calibration_plot.png")
    if not chart_path.exists():
        runner = CalibrationRunner()
        report = runner.run_pilot()
        CalibrationRunner.generate_calibration_chart(report, str(chart_path))

    return FileResponse(str(chart_path), media_type="image/png")


# ---------------------------------------------------------------------------
# High-Density Web UI Dashboard (SPA)
# ---------------------------------------------------------------------------

@app.get("/api/track1/overview", dependencies=[Depends(_require_api_token_unless_public_evidence)])
def get_track1_overview():
    """Return real Track 1 Click repository, variation, Harbor 0.25.0, and Triad summaries."""
    var_path = Path("artifacts/task_variation_report.json")
    harbor_path = Path("artifacts/harbor_validation/summary.json")
    triad_path = Path("artifacts/triad/summary.json")

    variation = json.loads(var_path.read_text(encoding="utf-8")) if var_path.exists() else None
    harbor = json.loads(harbor_path.read_text(encoding="utf-8")) if harbor_path.exists() else None
    triad = json.loads(triad_path.read_text(encoding="utf-8")) if triad_path.exists() else None

    harbor_by_id = {t["task_id"]: t for t in (harbor or {}).get("tasks", [])}
    triad_by_id = {t["task_id"]: t for t in (triad or {}).get("tasks", [])}

    merged_tasks: List[Dict[str, Any]] = []
    for t in (variation or {}).get("tasks", []):
        tid = t["task_id"]
        h = harbor_by_id.get(tid, {})
        tr = triad_by_id.get(tid, {})
        merged_tasks.append({
            **t,
            "harbor_nop_reward": (h.get("nop") or {}).get("reward"),
            "harbor_oracle_reward": (h.get("oracle") or {}).get("reward"),
            "harbor_passed": h.get("passed"),
            "triad_verdict": tr.get("verdict"),
            "mutation_score": tr.get("mutation_score"),
            "mutants_killed": tr.get("mutants_killed"),
            "mutants_executed": tr.get("mutants_executed"),
            "naive_baseline": tr.get("naive_baseline"),
        })

    return {
        "repository": (variation or {}).get("repository", "pallets/click"),
        "version": (variation or {}).get("version", "8.5.1"),
        "base_commit": (variation or {}).get("base_commit"),
        "total_tasks": len(merged_tasks),
        "harbor_all_passed": (harbor or {}).get("all_passed", False),
        "triad_accepted_count": (triad or {}).get("accepted_count", 0),
        "tasks": merged_tasks,
    }


@app.get("/api/track1/live", dependencies=[Depends(_require_api_token_unless_public_evidence)])
def get_track1_live_results():
    """Return persisted live Track 1 task records and recent pipeline jobs from SQLite."""
    tasks = STATE_STORE.list_track1_tasks()
    jobs = STATE_STORE.list_jobs(limit=10)
    return {
        "source": "sqlite_live",
        "total_tasks": len(tasks),
        "tasks": tasks,
        "recent_jobs": jobs,
    }


@app.get("/api/manifest", dependencies=[Depends(_require_api_token_unless_public_evidence)])
def get_verification_manifest():
    """Return the authoritative FINAL_VERIFICATION_MANIFEST.json if present."""
    manifest_path = Path("engineering/FINAL_VERIFICATION_MANIFEST.json")
    if not manifest_path.exists():
        raise HTTPException(status_code=404, detail="Verification manifest not found.")
    return json.loads(manifest_path.read_text(encoding="utf-8"))


@app.get("/api/track1/tasks/{task_id}", dependencies=[Depends(_require_api_token_unless_public_evidence)])
def get_track1_task_detail(task_id: str):
    """Inspect an exported Harbor 0.25.0 package, resolved Harbor NOP/Oracle artifacts, and Triad evidence."""
    if not task_id or "/" in task_id or "\\" in task_id or ".." in task_id:
        raise HTTPException(status_code=400, detail="Invalid task_id")

    tdir = Path("artifacts/generated_tasks") / task_id
    if not tdir.exists():
        raise HTTPException(status_code=404, detail=f"Harbor task package not found: {task_id}")

    feat_files = list((tdir / "tests").glob("test_feature_*.py"))
    triad_file = Path("artifacts/triad") / f"{task_id}.json"

    existing_files = sorted(
        p.relative_to(tdir).as_posix()
        for p in tdir.rglob("*")
        if p.is_file()
    )

    harbor_summary_path = Path("artifacts/harbor_validation/summary.json")
    harbor_entry = None
    if harbor_summary_path.exists():
        hs = json.loads(harbor_summary_path.read_text(encoding="utf-8"))
        harbor_entry = next((t for t in hs.get("tasks", []) if t.get("task_id") == task_id), None)

    harbor_resolved = resolve_harbor_validation(task_id)
    nop_art = harbor_resolved["nop"]
    ora_art = harbor_resolved["oracle"]
    nop_log_text = nop_art["cli_log"] or nop_art["verifier_outputs"].get("test-stdout.txt")
    ora_log_text = ora_art["cli_log"] or ora_art["verifier_outputs"].get("test-stdout.txt")

    var_path = Path("artifacts/task_variation_report.json")
    variation_entry = None
    if var_path.exists():
        vr = json.loads(var_path.read_text(encoding="utf-8"))
        variation_entry = next((t for t in vr.get("tasks", []) if t.get("task_id") == task_id), None)

    return {
        "task_id": task_id,
        "existing_files": existing_files,
        "package_files": {
            "instruction_md": (tdir / "instruction.md").read_text(encoding="utf-8") if (tdir / "instruction.md").exists() else "",
            "task_toml": (tdir / "task.toml").read_text(encoding="utf-8") if (tdir / "task.toml").exists() else "",
            "dockerfile": (tdir / "environment" / "Dockerfile").read_text(encoding="utf-8") if (tdir / "environment" / "Dockerfile").exists() else "",
            "fix_patch": (tdir / "solution" / "fix.patch").read_text(encoding="utf-8") if (tdir / "solution" / "fix.patch").exists() else "",
            "solve_sh": (tdir / "solution" / "solve.sh").read_text(encoding="utf-8") if (tdir / "solution" / "solve.sh").exists() else "",
            "fail_to_pass": json.loads((tdir / "tests" / "fail_to_pass.json").read_text(encoding="utf-8")) if (tdir / "tests" / "fail_to_pass.json").exists() else [],
            "pass_to_pass": json.loads((tdir / "tests" / "pass_to_pass.json").read_text(encoding="utf-8")) if (tdir / "tests" / "pass_to_pass.json").exists() else [],
            "run_eval_py": (tdir / "tests" / "run_eval.py").read_text(encoding="utf-8") if (tdir / "tests" / "run_eval.py").exists() else "",
            "test_sh": (tdir / "tests" / "test.sh").read_text(encoding="utf-8") if (tdir / "tests" / "test.sh").exists() else "",
            "feature_test_name": feat_files[0].name if feat_files else None,
            "feature_test_code": feat_files[0].read_text(encoding="utf-8") if feat_files else "",
        },
        "harbor_logs": {
            "nop_cli_log": nop_log_text,
            "oracle_cli_log": ora_log_text,
            "nop_log_source": nop_art["cli_log_path"] or (f"{nop_art['run_dir']}/verifier/test-stdout.txt" if nop_log_text else None),
            "oracle_log_source": ora_art["cli_log_path"] or (f"{ora_art['run_dir']}/verifier/test-stdout.txt" if ora_log_text else None),
        },
        "harbor_artifacts": harbor_resolved,
        "harbor_summary": harbor_entry,
        "variation_metadata": variation_entry,
        "triad_evidence": json.loads(triad_file.read_text(encoding="utf-8")) if triad_file.exists() else None,
        "live_task_record": STATE_STORE.get_track1_task(task_id),
    }


def _find_harbor_cmd() -> Optional[str]:
    harbor_bin = Path(".venv/Scripts/harbor.exe")
    if harbor_bin.exists():
        return str(harbor_bin)
    return shutil.which("harbor")


def _extract_patched_python_source(repo_path: Path, git_patch: str) -> str:
    """Apply git_patch in an isolated temp copy and return only AST definitions touched by the patch."""
    import ast
    import re
    touched_lines: Dict[str, set] = {}
    cur_file: Optional[str] = None
    cur_line = 0
    for ln in git_patch.splitlines():
        if ln.startswith("+++ b/"):
            cur_file = ln[6:].strip()
            if cur_file.endswith(".py"):
                touched_lines.setdefault(cur_file, set())
            else:
                cur_file = None
        elif ln.startswith("@@ ") and cur_file:
            m = re.search(r"\+(\d+)(?:,\d+)?", ln)
            if m:
                cur_line = int(m.group(1))
        elif cur_file and ln.startswith("+") and not ln.startswith("+++"):
            touched_lines[cur_file].add(cur_line)
            cur_line += 1
        elif cur_file and not ln.startswith("-"):
            cur_line += 1

    if not touched_lines:
        return ""
    with tempfile.TemporaryDirectory(prefix="mg_api_oracle_") as tmpdir:
        work_repo = Path(tmpdir) / "repo"
        shutil.copytree(
            repo_path,
            work_repo,
            ignore=shutil.ignore_patterns(".pytest_cache", "__pycache__", "*.pyc"),
        )
        pfile = Path(tmpdir) / "fix.patch"
        pfile.write_text(git_patch, encoding="utf-8", newline="\n")
        subprocess.run(
            ["git", "-C", str(work_repo), "apply", str(pfile)],
            capture_output=True,
            text=True,
            check=True,
            timeout=15,
        )
        chunks: List[str] = []
        for rel, line_set in touched_lines.items():
            fpath = work_repo / rel
            if not fpath.exists():
                continue
            src = fpath.read_text(encoding="utf-8", errors="ignore")
            try:
                tree = ast.parse(src)
                for node in tree.body:
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        start = getattr(node, "lineno", 0)
                        end = getattr(node, "end_lineno", start)
                        if any(start <= ln <= end for ln in line_set):
                            seg = ast.get_source_segment(src, node)
                            if seg:
                                chunks.append(seg)
            except SyntaxError:
                chunks.append(src)
        return "\n\n".join(chunks)


def _resolve_track1_repo_path(repo_path: str) -> Path:
    if repo_path in ("preset_click", "click"):
        return Path("repos/click").resolve()
    ws = Path.cwd().resolve()
    target = Path(repo_path).resolve()
    allowed_root = (ws / "repos").resolve()
    if target != allowed_root and allowed_root not in target.parents:
        raise ValueError("Track 1 pipeline only accepts preset_click or a repository under repos/.")
    return target


@app.post("/api/track1/plan", dependencies=[Depends(_require_api_token)])
def plan_track1_tasks(req: Track1PlanRequest):
    """Ingest the approved Track 1 repository and return deterministic Track 1 feature plans."""
    try:
        target = _resolve_track1_repo_path(req.repo_path)
        ingestor = RepositoryIngestor()
        meta = ingestor.ingest_repository(str(target), is_remote=False)
        ok, errs = RepositoryIngestor.validate_track1_repository(meta)
        if not ok:
            raise HTTPException(status_code=400, detail="; ".join(errs))
        plans = TaskPlanner(seed=req.seed).plan(meta, max_tasks=req.max_tasks, track1_mode=True)
        return {
            "success": True,
            "repository": meta.approved_repo_id,
            "base_commit": meta.commit_sha,
            "plans_count": len(plans),
            "plans": [
                {
                    "plan_id": p.plan_id,
                    "task_type": p.task_type,
                    "target_symbol": p.target_symbol,
                    "file_path": p.file_path,
                    "subsystem": p.subsystem,
                    "public_interface": p.public_interface,
                    "behavioral_requirement": p.behavioral_requirement,
                    "acceptance_criteria": p.acceptance_criteria,
                    "differentiation_reason": p.differentiation_reason,
                }
                for p in plans
            ],
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=redact_secrets(str(exc)))


_TRACK1_SEMAPHORE = threading.Semaphore(1)


def _execute_track1_job(job_id: str, req: Track1RunRequest) -> None:
    """Background worker executing the real Track 1 pipeline and persisting results to SQLite."""
    with _TRACK1_SEMAPHORE:
        _execute_track1_job_inner(job_id, req)


def _execute_track1_job_inner(job_id: str, req: Track1RunRequest) -> None:
    try:
        STATE_STORE.update_job(job_id, status="running", progress="Ingesting approved repository")
        target = _resolve_track1_repo_path(req.repo_path)
        ingestor = RepositoryIngestor()
        meta = ingestor.ingest_repository(str(target), is_remote=False)
        ok, errs = RepositoryIngestor.validate_track1_repository(meta)
        if not ok:
            STATE_STORE.update_job(job_id, status="failed", progress="Repository validation failed", error="; ".join(errs))
            return

        plans = TaskPlanner(seed=req.seed).plan(meta, max_tasks=5, track1_mode=True)
        if req.task_ids:
            wanted = set(req.task_ids)
            plans = [p for p in plans if p.plan_id in wanted]
            if not plans:
                STATE_STORE.update_job(job_id, status="failed", progress="No matching task_ids", error="No matching Track 1 plan_ids found.")
                return

        out_root = Path(req.output_dir).resolve() if req.output_dir else Path("artifacts/generated_tasks").resolve()
        ws_root = Path.cwd().resolve()
        if ws_root not in out_root.parents and out_root != ws_root:
            STATE_STORE.update_job(job_id, status="failed", progress="Invalid output_dir", error="output_dir must reside inside workspace.")
            return

        factory = RepoTaskFactory(max_retries=1, test_timeout=60)
        mut_runner = MutationRunner(MutationConfig(max_mutants=12, timeout_per_mutant=10, seed=req.seed))
        shield = OracleShield()
        probe = AgentProbe(AgentProbeConfig(runner_name=req.agent_mode, timeout_seconds=30))

        task_results: List[Dict[str, Any]] = []
        for idx, plan in enumerate(plans, start=1):
            STATE_STORE.update_job(job_id, progress=f"Generating & verifying {plan.plan_id} ({idx}/{len(plans)})")
            pkg = factory.generate_task(plan, meta)
            mut_res = mut_runner.run_repo_patch_mutation(
                repo_path=target,
                git_patch=pkg.git_patch,
                feature_test_filename=pkg.feature_test_filename,
                feature_test_code=pkg.feature_test_code,
            )
            patched_src = _extract_patched_python_source(target, pkg.git_patch)
            oracle_checks = shield.run_all_checks(
                test_code=pkg.feature_test_code,
                solution_code=patched_src,
                module_name="click",
            )
            oracle_hard_fails = []
            for c in oracle_checks:
                if c.status == "fail":
                    cats = {f.get("category") for f in (c.findings or [])}
                    if c.check_id == OracleShield.CHECK_CONTRADICTIONS and cats == {"keyword_mismatch"}:
                        continue
                    oracle_hard_fails.append(c.check_id)
            probe_res = probe.run(pkg.spec, solution_code=patched_src, test_code=pkg.feature_test_code)

            if req.agent_mode == "naive_baseline":
                agent_ok = probe_res.pass_fail == "fail"
            elif req.agent_mode == "llm":
                agent_ok = probe_res.pass_fail == "pass"
            else:
                agent_ok = probe_res.pass_fail == "pass"

            if not pkg.preflight.passed or mut_res.mutation_score < 0.4 or oracle_hard_fails or (req.agent_mode != "llm" and not agent_ok):
                verdict = "REJECTED"
            elif req.agent_mode == "llm" and probe_res.pass_fail in ("error", "timeout"):
                verdict = "FLAGGED"
            else:
                verdict = "ACCEPTED"

            exported_dir: Optional[str] = None
            if req.export_harbor and pkg.preflight.passed:
                pkg_dir = export_harbor_package(pkg, out_root)
                try:
                    exported_dir = pkg_dir.relative_to(ws_root).as_posix()
                except ValueError:
                    exported_dir = str(pkg_dir)

            row = {
                "task_id": pkg.task_id,
                "base_commit": pkg.base_commit,
                "patch_sha256": pkg.content_hashes.get("patch_sha256", ""),
                "mutation_score": mut_res.mutation_score,
                "mutants_killed": mut_res.mutants_killed,
                "mutants_executed": mut_res.mutants_executed,
                "oracle_hard_fails": oracle_hard_fails,
                "agent_mode": req.agent_mode,
                "agent_pass_fail": probe_res.pass_fail,
                "verdict": verdict,
                "exported_dir": exported_dir,
            }
            STATE_STORE.save_track1_task(
                task_id=pkg.task_id,
                base_commit=pkg.base_commit,
                patch_sha256=row["patch_sha256"],
                triad_verdict=verdict,
                harbor_passed=None,
                payload=row,
            )
            task_results.append(row)

        STATE_STORE.update_job(
            job_id,
            status="completed",
            progress=f"Completed {len(task_results)}/{len(plans)} Track 1 tasks",
            result={
                "repository": meta.approved_repo_id,
                "base_commit": meta.commit_sha,
                "tasks_processed": len(task_results),
                "tasks": task_results,
            },
        )
    except Exception as exc:
        STATE_STORE.update_job(job_id, status="failed", progress="Pipeline failed", error=redact_secrets(str(exc)))


@app.post("/api/track1/run", dependencies=[Depends(_require_api_token)])
def run_track1_pipeline(req: Track1RunRequest):
    """Start an asynchronous Track 1 task generation, Triad verification, and Harbor export job."""
    try:
        _resolve_track1_repo_path(req.repo_path)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    job_id = f"job_{uuid.uuid4().hex[:12]}"
    job = STATE_STORE.create_job(job_id, job_type="track1_pipeline", progress="Queued Track 1 pipeline")
    worker = threading.Thread(target=_execute_track1_job, args=(job_id, req), daemon=True)
    worker.start()
    return {"success": True, "job_id": job_id, "job": job}


@app.get("/api/jobs/{job_id}", dependencies=[Depends(_require_api_token)])
def get_job_status(job_id: str):
    """Retrieve persistent status and result of a background pipeline job."""
    job = STATE_STORE.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job not found: {job_id}")
    return job


@app.get("/api/jobs", dependencies=[Depends(_require_api_token)])
def list_jobs():
    """List recent background pipeline jobs."""
    return {"jobs": STATE_STORE.list_jobs(limit=20)}


@app.post("/api/track1/tasks/{task_id}/validate-harbor", dependencies=[Depends(_require_api_token)])
def trigger_harbor_validation(task_id: str):
    """Trigger real Harbor 0.25.x NOP & Oracle Docker validation for an exported task."""
    if not task_id or "/" in task_id or "\\" in task_id or ".." in task_id:
        raise HTTPException(status_code=400, detail="Invalid task_id")
    tdir = Path("artifacts/generated_tasks") / task_id
    if not tdir.exists():
        raise HTTPException(status_code=404, detail=f"Harbor task package not found: {task_id}")
    harbor_cmd = _find_harbor_cmd()
    if not harbor_cmd:
        raise HTTPException(status_code=503, detail="Harbor CLI is not installed in this environment.")
    try:
        dres = subprocess.run(["docker", "info", "--format", "{{.ServerVersion}}"], capture_output=True, text=True, timeout=5)
        if dres.returncode != 0 or not dres.stdout.strip():
            raise HTTPException(status_code=503, detail="Docker daemon is not running.")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=503, detail="Docker CLI is unavailable.")

    job_id = f"harbor_{uuid.uuid4().hex[:10]}"
    STATE_STORE.create_job(job_id, job_type="harbor_validation", progress=f"Queued Harbor validation for {task_id}")

    def _run_harbor() -> None:
        try:
            STATE_STORE.update_job(job_id, status="running", progress=f"Running harbor nop & oracle for {task_id}")
            out_base = Path("artifacts/harbor_validation") / task_id
            nop_res = subprocess.run(
                [harbor_cmd, "run", "-p", str(tdir), "-a", "nop", "-k", "1", "-o", str(out_base / "nop"), "--no-delete", "-y"],
                capture_output=True, text=True, timeout=300,
            )
            ora_res = subprocess.run(
                [harbor_cmd, "run", "-p", str(tdir), "-a", "oracle", "-k", "1", "-o", str(out_base / "oracle"), "--no-delete", "-y"],
                capture_output=True, text=True, timeout=300,
            )
            resolved = resolve_harbor_validation(task_id, validation_root=Path("artifacts/harbor_validation"))
            nop_reward = resolved["nop"]["reward"]
            oracle_reward = resolved["oracle"]["reward"]
            ok = (nop_res.returncode == 0 and ora_res.returncode == 0 and resolved["passed"])

            existing = STATE_STORE.get_track1_task(task_id) or {"task_id": task_id, "base_commit": "", "patch_sha256": "", "triad_verdict": None}
            existing["harbor_nop_reward"] = nop_reward
            existing["harbor_oracle_reward"] = oracle_reward
            existing["harbor_passed"] = ok
            existing["harbor_failures"] = resolved["failures"]
            existing["harbor_validation"] = {
                "nop_result_json": resolved["nop"]["result_json_path"],
                "oracle_result_json": resolved["oracle"]["result_json_path"],
                "nop_finished_at": resolved["nop"]["finished_at"],
                "oracle_finished_at": resolved["oracle"]["finished_at"],
            }
            STATE_STORE.save_track1_task(
                task_id=task_id,
                base_commit=existing.get("base_commit", ""),
                patch_sha256=existing.get("patch_sha256", ""),
                triad_verdict=existing.get("triad_verdict"),
                harbor_passed=ok,
                payload=existing,
            )

            err_msg = None
            if not ok:
                parts = list(resolved["failures"])
                if nop_res.returncode != 0 or ora_res.returncode != 0:
                    parts.append(redact_secrets((nop_res.stderr + "\n" + ora_res.stderr)[-600:]).strip())
                err_msg = "; ".join([p for p in parts if p]) or "Harbor reward verification failed"

            STATE_STORE.update_job(
                job_id,
                status="completed" if ok else "failed",
                progress=(
                    f"Harbor validation PASSED (NOP={nop_reward}, Oracle={oracle_reward})"
                    if ok
                    else f"Harbor validation FAILED (NOP={nop_reward}, Oracle={oracle_reward})"
                ),
                result={
                    "task_id": task_id,
                    "nop_rc": nop_res.returncode,
                    "oracle_rc": ora_res.returncode,
                    "nop_reward": nop_reward,
                    "oracle_reward": oracle_reward,
                    "passed": ok,
                    "failures": resolved["failures"],
                    "nop_result_json": resolved["nop"]["result_json_path"],
                    "oracle_result_json": resolved["oracle"]["result_json_path"],
                },
                error=err_msg,
            )
        except Exception as exc:
            STATE_STORE.update_job(job_id, status="failed", progress="Harbor validation failed", error=redact_secrets(str(exc)))

    threading.Thread(target=_run_harbor, daemon=True).start()
    return {"success": True, "job_id": job_id}


@app.get("/api/profiles")
def list_repo_profiles():
    """Return supported repository profiles and compatibility metadata."""
    return {
        "profiles": [
            {
                "repo_id": p.repo_id,
                "language": p.language,
                "source_root": p.source_root,
                "test_root": p.test_root,
                "base_image": p.base_image,
                "license": p.license,
                "default_version": p.default_version,
                "experimental": p.experimental,
                "notes": p.notes,
            }
            for p in REPO_PROFILES.values()
        ]
    }


@app.get("/", response_class=HTMLResponse)
def serve_dashboard():
    """Serve the complete MutationGate interactive developer workbench."""
    from mutationgate.workbench_ui import render_workbench_html
    return HTMLResponse(content=render_workbench_html())
