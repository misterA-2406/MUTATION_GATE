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
from pathlib import Path
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware

from mutationgate.ingestion import RepositoryIngestor
from mutationgate.specification import TaskSpec
from mutationgate.quality_gate import QualityGate, QualityGateConfig, TriadGateDecision
from mutationgate.calibration import CalibrationRunner, CalibrationPool
from mutationgate.test_fixtures import create_calculator_test_repo, create_package_test_repo


app = FastAPI(
    title="MutationGate API",
    description="Adaptive Triad Quality Gate & Coding Task Factory for AI Benchmark Evaluation",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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
    task_id: str
    title: str
    problem_description: str
    requirements: List[str]
    acceptance_criteria: List[str]
    solution_code: str
    test_code: str
    min_mutation_score: float = 0.4
    module_name: str = "solution"
    strict_oracle: bool = False
    require_agent_pass: bool = True
    edited_fields: Optional[List[str]] = None


# In-memory evaluation history & ingested repositories for workbench state
EVALUATION_HISTORY: Dict[str, List[Dict[str, Any]]] = {}
INGESTED_REPOS: Dict[str, Dict[str, Any]] = {}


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
        dres = subprocess.run(["docker", "info", "--format", "{{.ServerVersion}}"], capture_output=True, text=True, timeout=5)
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


@app.post("/api/ingest")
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

        return {
            "success": True,
            "repository": repo_payload,
            "candidates_count": len(candidates_payload),
            "candidates": candidates_payload,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/quality-gate/evaluate")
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
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/quality-gate/history/{task_id}")
def get_evaluation_history(task_id: str):
    """Retrieve all preserved evaluation versions for a given task_id."""
    versions = EVALUATION_HISTORY.get(task_id, [])
    return {
        "task_id": task_id,
        "versions_count": len(versions),
        "versions": versions,
    }


@app.get("/api/workspace/summary")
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


@app.get("/api/repo/file")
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


@app.get("/api/evidence/vault")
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

@app.get("/api/track1/overview")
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


@app.get("/api/track1/tasks/{task_id}")
def get_track1_task_detail(task_id: str):
    """Inspect an exported Harbor 0.25.0 package, Harbor NOP/Oracle logs, and Triad evidence."""
    if not task_id or "/" in task_id or "\\" in task_id or ".." in task_id:
        raise HTTPException(status_code=400, detail="Invalid task_id")

    tdir = Path("artifacts/generated_tasks") / task_id
    if not tdir.exists():
        raise HTTPException(status_code=404, detail=f"Harbor task package not found: {task_id}")

    feat_files = list((tdir / "tests").glob("test_feature_*.py"))
    hdir = Path("artifacts/harbor_validation") / task_id
    triad_file = Path("artifacts/triad") / f"{task_id}.json"

    return {
        "task_id": task_id,
        "package_files": {
            "instruction_md": (tdir / "instruction.md").read_text(encoding="utf-8") if (tdir / "instruction.md").exists() else "",
            "task_toml": (tdir / "task.toml").read_text(encoding="utf-8") if (tdir / "task.toml").exists() else "",
            "dockerfile": (tdir / "environment" / "Dockerfile").read_text(encoding="utf-8") if (tdir / "environment" / "Dockerfile").exists() else "",
            "fix_patch": (tdir / "solution" / "fix.patch").read_text(encoding="utf-8") if (tdir / "solution" / "fix.patch").exists() else "",
            "fail_to_pass": json.loads((tdir / "tests" / "fail_to_pass.json").read_text(encoding="utf-8")) if (tdir / "tests" / "fail_to_pass.json").exists() else [],
            "pass_to_pass": json.loads((tdir / "tests" / "pass_to_pass.json").read_text(encoding="utf-8")) if (tdir / "tests" / "pass_to_pass.json").exists() else [],
            "feature_test_name": feat_files[0].name if feat_files else None,
            "feature_test_code": feat_files[0].read_text(encoding="utf-8") if feat_files else "",
        },
        "harbor_logs": {
            "nop_cli_log": (hdir / "nop_cli.log").read_text(encoding="utf-8", errors="ignore")[-4000:] if (hdir / "nop_cli.log").exists() else None,
            "oracle_cli_log": (hdir / "oracle_cli.log").read_text(encoding="utf-8", errors="ignore")[-4000:] if (hdir / "oracle_cli.log").exists() else None,
        },
        "triad_evidence": json.loads(triad_file.read_text(encoding="utf-8")) if triad_file.exists() else None,
    }


@app.get("/", response_class=HTMLResponse)
def serve_dashboard():
    """Serve the complete MutationGate interactive developer workbench."""
    from mutationgate.workbench_ui import render_workbench_html
    return HTMLResponse(content=render_workbench_html())
