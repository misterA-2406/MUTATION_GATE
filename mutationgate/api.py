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
from pathlib import Path
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware

from mutationgate.ingestion import RepositoryIngestor
from mutationgate.specification import TaskSpec, TaskSpecValidator, TaskSpecBuilder
from mutationgate.reference_solution import ReferenceSolutionGenerator, GenerationMethod
from mutationgate.test_factory import TestFactory, TestFactoryConfig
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


# ---------------------------------------------------------------------------
# REST Endpoints
# ---------------------------------------------------------------------------

@app.get("/api/health")
def healthcheck():
    """System health check and milestone status."""
    return {
        "status": "healthy",
        "service": "MutationGate Task Forge",
        "version": "1.0.0",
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

        ingestor = RepositoryIngestor()
        metadata = ingestor.ingest_repository(target_path, is_remote=req.is_remote)
        candidates = ingestor.extract_candidate_tasks(metadata)

        return {
            "success": True,
            "repository": {
                "name": metadata.name,
                "path": metadata.path,
                "language": metadata.language,
                "has_tests": metadata.has_tests,
                "python_files": metadata.python_files,
                "modules_count": len(metadata.modules),
                "functions_count": len(metadata.functions),
                "classes_count": len(metadata.classes)
            },
            "candidates_count": len(candidates),
            "candidates": [
                {
                    "id": c.id,
                    "title": c.title,
                    "description": c.description,
                    "task_type": c.task_type,
                    "complexity_estimate": c.complexity_estimate,
                    "files_involved": c.files_involved,
                    "functions_involved": c.functions_involved,
                    "acceptance_criteria": c.acceptance_criteria,
                    "constraints": c.constraints
                }
                for c in candidates
            ]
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

        config = QualityGateConfig(min_mutation_score=req.min_mutation_score)
        gate = QualityGate(config)
        result = gate.evaluate(
            task_spec=spec,
            solution_code=req.solution_code,
            test_code=req.test_code,
            module_name=req.module_name
        )

        return {
            "success": True,
            "result": result.to_dict(),
            "harbor_task": result.to_harbor_task(spec)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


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

@app.get("/", response_class=HTMLResponse)
def serve_dashboard():
    """Serve the complete MutationGate interactive dashboard."""
    html_content = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>MutationGate — Task Forge & Triad Quality Gate</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <style>
        body { background-color: #0B0F19; color: #E2E8F0; font-family: ui-sans-serif, system-ui, -apple-system, sans-serif; }
        .card { background-color: #111827; border: 1px solid #1F2937; border-radius: 0.5rem; }
        .card-header { border-bottom: 1px solid #1F2937; padding: 0.75rem 1rem; }
        .tag-blue { background: rgba(56, 189, 248, 0.15); color: #38BDF8; border: 1px solid rgba(56, 189, 248, 0.3); }
        .tag-green { background: rgba(52, 211, 153, 0.15); color: #34D399; border: 1px solid rgba(52, 211, 153, 0.3); }
        .tag-purple { background: rgba(167, 139, 250, 0.15); color: #A78BFA; border: 1px solid rgba(167, 139, 250, 0.3); }
        .tag-amber { background: rgba(251, 191, 36, 0.15); color: #FBBF24; border: 1px solid rgba(251, 191, 36, 0.3); }
        .tag-rose { background: rgba(244, 63, 94, 0.15); color: #FB7185; border: 1px solid rgba(244, 63, 94, 0.3); }
        pre, code { font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }
    </style>
</head>
<body class="min-h-screen p-4 md:p-6">
    <!-- Navigation / Header -->
    <header class="flex flex-col md:flex-row justify-between items-start md:items-center pb-4 mb-6 border-b border-gray-800 gap-4">
        <div class="flex items-center gap-3">
            <div class="w-10 h-10 rounded bg-gradient-to-tr from-cyan-500 to-indigo-600 flex items-center justify-center text-white font-black text-xl shadow-lg">
                Ω
            </div>
            <div>
                <div class="flex items-center gap-2">
                    <h1 class="text-xl font-bold tracking-tight text-white">MutationGate</h1>
                    <span class="text-xs px-2 py-0.5 rounded font-medium tag-purple">Triad Quality Gate Active</span>
                    <span class="text-xs px-2 py-0.5 rounded font-medium tag-blue">InnoData 2026</span>
                </div>
                <p class="text-xs text-gray-400">Automated Repo-to-Task Benchmark Forge for AI Coding Evaluation</p>
            </div>
        </div>
        <div class="flex items-center gap-3 text-xs">
            <div class="flex items-center gap-1.5 px-3 py-1.5 rounded card">
                <span class="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
                <span class="text-gray-300">FastAPI Engine: <strong>Online</strong></span>
            </div>
            <div class="flex items-center gap-1.5 px-3 py-1.5 rounded card">
                <i class="fa-solid fa-shield-halved text-cyan-400"></i>
                <span class="text-gray-300">OracleShield: <strong>Active</strong></span>
            </div>
        </div>
    </header>

    <!-- Main Grid -->
    <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">
        
        <!-- Left Column: Ingestion & Pipeline (4 cols) -->
        <div class="lg:col-span-5 space-y-6">
            <!-- 1. Repository Ingestion Panel -->
            <div class="card shadow-sm">
                <div class="card-header flex justify-between items-center">
                    <h2 class="text-sm font-semibold text-gray-200 flex items-center gap-2">
                        <i class="fa-solid fa-code-fork text-cyan-400"></i> 1. Repository Ingestion
                    </h2>
                    <span class="text-xs text-gray-500">AST Analysis</span>
                </div>
                <div class="p-4 space-y-3">
                    <label class="block text-xs text-gray-400">Target Repository / Preset</label>
                    <div class="flex gap-2">
                        <select id="repoSelect" class="flex-1 bg-gray-900 border border-gray-700 text-xs rounded px-3 py-2 text-gray-200 focus:outline-none focus:border-cyan-500">
                            <option value="preset_calculator">Calculator Core (5 Funcs, Test Gaps)</option>
                            <option value="preset_package">Modular Package (3 Modules, 8 Funcs)</option>
                        </select>
                        <button onclick="runIngest()" class="bg-cyan-600 hover:bg-cyan-500 text-white px-4 py-2 rounded text-xs font-semibold flex items-center gap-1.5 transition">
                            <i class="fa-solid fa-magnifying-glass"></i> Parse Repo
                        </button>
                    </div>

                    <!-- Ingestion Stats Output -->
                    <div id="ingestStats" class="hidden text-xs grid grid-cols-3 gap-2 pt-2">
                        <div class="p-2 bg-gray-900 rounded border border-gray-800">
                            <div class="text-gray-400 text-[10px]">Modules</div>
                            <div id="statModules" class="text-white font-bold text-sm">0</div>
                        </div>
                        <div class="p-2 bg-gray-900 rounded border border-gray-800">
                            <div class="text-gray-400 text-[10px]">Functions</div>
                            <div id="statFunctions" class="text-white font-bold text-sm">0</div>
                        </div>
                        <div class="p-2 bg-gray-900 rounded border border-gray-800">
                            <div class="text-gray-400 text-[10px]">Candidates</div>
                            <div id="statCandidates" class="text-cyan-400 font-bold text-sm">0</div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- 2. Candidate Task Selector -->
            <div class="card shadow-sm">
                <div class="card-header flex justify-between items-center">
                    <h2 class="text-sm font-semibold text-gray-200 flex items-center gap-2">
                        <i class="fa-solid fa-list-check text-amber-400"></i> 2. Candidate Tasks
                    </h2>
                    <span id="candidateCountBadge" class="text-[10px] px-2 py-0.5 rounded font-mono tag-amber">Ready</span>
                </div>
                <div class="p-4 space-y-3">
                    <div id="candidateList" class="space-y-2 max-h-60 overflow-y-auto pr-1">
                        <div class="text-xs text-gray-500 italic p-3 text-center border border-dashed border-gray-800 rounded">
                            Click "Parse Repo" to extract candidate tasks.
                        </div>
                    </div>
                </div>
            </div>

            <!-- 3. Empirical Calibration Studio -->
            <div class="card shadow-sm">
                <div class="card-header flex justify-between items-center">
                    <h2 class="text-sm font-semibold text-gray-200 flex items-center gap-2">
                        <i class="fa-solid fa-chart-line text-emerald-400"></i> Empirical Calibration Studio
                    </h2>
                    <span class="text-xs font-mono text-emerald-400" id="readoutPearson">r = 0.00</span>
                </div>
                <div class="p-4 space-y-3">
                    <div class="rounded overflow-hidden border border-gray-800 bg-gray-950 flex items-center justify-center min-h-[160px]">
                        <img id="calibrationImg" src="/api/calibration/chart" alt="Calibration Plot" class="w-full object-cover">
                    </div>
                    <div class="text-[11px] text-gray-400 leading-relaxed bg-gray-900/60 p-2.5 rounded border border-gray-800/80">
                        <strong class="text-gray-200">Scientific Validation:</strong> Our calibration experiment proves whether test fault-detection correlates with agent difficulty. We do not assume equality.
                    </div>
                </div>
            </div>
        </div>

        <!-- Right Column: Triad Quality Gate & Studio (7 cols) -->
        <div class="lg:col-span-7 space-y-6">
            
            <!-- Code Studio Panel -->
            <div class="card shadow-sm">
                <div class="card-header flex justify-between items-center">
                    <h2 class="text-sm font-semibold text-gray-200 flex items-center gap-2">
                        <i class="fa-solid fa-file-code text-indigo-400"></i> Task Specification & Code Studio
                    </h2>
                    <div class="flex gap-2">
                        <button onclick="loadSampleTask()" class="text-[11px] text-gray-400 hover:text-white px-2 py-1 rounded bg-gray-800 hover:bg-gray-700">Load Template</button>
                    </div>
                </div>
                <div class="p-4 space-y-4">
                    <div>
                        <label class="block text-xs text-gray-400 mb-1">Task Problem Statement</label>
                        <input id="taskTitle" type="text" value="Add Statistical Aggregator Functions" class="w-full bg-gray-900 border border-gray-700 rounded px-3 py-1.5 text-xs text-white mb-2">
                    </div>

                    <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
                        <div>
                            <div class="flex justify-between items-center mb-1">
                                <label class="text-xs text-gray-400">Reference Solution (solution.py)</label>
                                <span class="text-[10px] text-gray-500 font-mono">Python 3.12</span>
                            </div>
                            <textarea id="solutionCode" rows="7" class="w-full bg-gray-950 border border-gray-800 rounded p-2.5 text-xs text-emerald-400 font-mono focus:outline-none focus:border-indigo-500">def calc_stats(numbers):
    if not numbers:
        return {"mean": 0.0, "total": 0}
    total = sum(numbers)
    return {"mean": total / len(numbers), "total": total}</textarea>
                        </div>

                        <div>
                            <div class="flex justify-between items-center mb-1">
                                <label class="text-xs text-gray-400">Synthesized Tests (test_solution.py)</label>
                                <span class="text-[10px] text-gray-500 font-mono">pytest</span>
                            </div>
                            <textarea id="testCode" rows="7" class="w-full bg-gray-950 border border-gray-800 rounded p-2.5 text-xs text-cyan-400 font-mono focus:outline-none focus:border-indigo-500">from solution import calc_stats

def test_normal():
    res = calc_stats([2, 4, 6])
    assert res["mean"] == 4.0
    assert res["total"] == 12

def test_empty():
    res = calc_stats([])
    assert res["mean"] == 0.0</textarea>
                        </div>
                    </div>

                    <div class="flex justify-between items-center pt-2">
                        <div class="flex items-center gap-2 text-xs text-gray-400">
                            <span>Min Mutation Score:</span>
                            <input id="minScore" type="number" step="0.1" min="0" max="1" value="0.4" class="w-16 bg-gray-900 border border-gray-700 rounded px-2 py-1 text-white font-mono">
                        </div>
                        <button onclick="runTriadGate()" id="evaluateBtn" class="bg-gradient-to-r from-indigo-600 to-cyan-600 hover:from-indigo-500 hover:to-cyan-500 text-white px-5 py-2 rounded text-xs font-bold shadow-md flex items-center gap-2 transition">
                            <i class="fa-solid fa-play"></i> Evaluate Triad Quality Gate
                        </button>
                    </div>
                </div>
            </div>

            <!-- Triad Quality Gate Live Readout -->
            <div class="card shadow-sm" id="gateCard">
                <div class="card-header flex justify-between items-center">
                    <h2 class="text-sm font-semibold text-gray-200 flex items-center gap-2">
                        <i class="fa-solid fa-shield-halved text-cyan-400"></i> Triad Quality Gate Diagnostics
                    </h2>
                    <span id="decisionBadge" class="text-xs px-2.5 py-1 rounded font-bold font-mono tracking-wide tag-blue">AWAITING EVALUATION</span>
                </div>
                
                <div class="p-4 space-y-4">
                    <!-- 3 Signal Grid -->
                    <div class="grid grid-cols-1 md:grid-cols-3 gap-3">
                        
                        <!-- Signal 1: Mutation Diagnostics -->
                        <div class="p-3 bg-gray-950 rounded border border-gray-800">
                            <div class="flex justify-between items-start mb-2">
                                <span class="text-[10px] font-semibold text-gray-400">SIGNAL 1: MUTATION</span>
                                <span id="sig1Badge" class="text-[10px] px-1.5 py-0.5 rounded font-mono bg-gray-800 text-gray-400">--</span>
                            </div>
                            <div class="text-2xl font-black text-white font-mono" id="scoreMutation">0.00</div>
                            <div class="text-[10px] text-gray-500 mt-1" id="mutantKillRatio">0 / 0 mutants killed</div>
                            <div class="text-[9px] text-gray-500 mt-2 italic border-t border-gray-800/80 pt-1">
                                Fault-detection efficiency metric.
                            </div>
                        </div>

                        <!-- Signal 2: OracleShield Anti-Cheating -->
                        <div class="p-3 bg-gray-950 rounded border border-gray-800">
                            <div class="flex justify-between items-start mb-2">
                                <span class="text-[10px] font-semibold text-gray-400">SIGNAL 2: ORACLESHIELD</span>
                                <span id="sig2Badge" class="text-[10px] px-1.5 py-0.5 rounded font-mono bg-gray-800 text-gray-400">--</span>
                            </div>
                            <div class="text-2xl font-black text-white font-mono" id="oraclePassCount">0 / 5</div>
                            <div class="text-[10px] text-gray-500 mt-1" id="oracleStatusDesc">Static semantic checks</div>
                            <div class="text-[9px] text-gray-500 mt-2 italic border-t border-gray-800/80 pt-1">
                                Checks literals, monkeypatching, skips.
                            </div>
                        </div>

                        <!-- Signal 3: Agent Probe Telemetry -->
                        <div class="p-3 bg-gray-950 rounded border border-gray-800">
                            <div class="flex justify-between items-start mb-2">
                                <span class="text-[10px] font-semibold text-gray-400">SIGNAL 3: AGENT PROBE</span>
                                <span id="sig3Badge" class="text-[10px] px-1.5 py-0.5 rounded font-mono bg-gray-800 text-gray-400">--</span>
                            </div>
                            <div class="text-2xl font-black text-white font-mono" id="agentOutcome">READY</div>
                            <div class="text-[10px] text-gray-500 mt-1" id="agentTelemetry">0.00s | 0 tokens</div>
                            <div class="text-[9px] text-gray-500 mt-2 italic border-t border-gray-800/80 pt-1">
                                Single-agent empirical solvability.
                            </div>
                        </div>
                    </div>

                    <!-- Diagnostics & Rejection Feedbacks -->
                    <div id="diagnosticsLog" class="p-3 rounded bg-gray-900 border border-gray-800 text-xs text-gray-300 font-mono space-y-1">
                        <div class="text-gray-500">> Select a task and click 'Evaluate Triad Quality Gate' to inspect signals.</div>
                    </div>

                    <!-- Harbor Task Export Preview -->
                    <div class="pt-2 flex justify-between items-center border-t border-gray-800">
                        <div class="text-xs text-gray-400">
                            Format: <span class="text-white font-mono">harbor-task-v1</span> (Terminal-Bench Ready)
                        </div>
                        <div class="flex gap-2">
                            <button onclick="downloadHarborTask()" id="btnDownloadHarbor" disabled class="px-3 py-1.5 rounded text-xs bg-gray-800 text-gray-500 cursor-not-allowed font-medium flex items-center gap-1.5 transition">
                                <i class="fa-solid fa-download"></i> Harbor Task JSON
                            </button>
                            <button onclick="downloadEvidence()" id="btnDownloadEvidence" disabled class="px-3 py-1.5 rounded text-xs bg-gray-800 text-gray-500 cursor-not-allowed font-medium flex items-center gap-1.5 transition">
                                <i class="fa-solid fa-file-lines"></i> Evidence Package
                            </button>
                        </div>
                    </div>
                </div>
            </div>

        </div>
    </div>

    <!-- Interactive Client Scripts -->
    <script>
        let latestResult = null;
        let latestHarbor = null;

        async function runIngest() {
            const repoPath = document.getElementById('repoSelect').value;
            const btn = event.target;
            btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Parsing...';

            try {
                const res = await fetch('/api/ingest', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({repo_path: repoPath})
                });
                const data = await res.json();
                if (data.success) {
                    document.getElementById('ingestStats').classList.remove('hidden');
                    document.getElementById('statModules').innerText = data.repository.modules_count;
                    document.getElementById('statFunctions').innerText = data.repository.functions_count;
                    document.getElementById('statCandidates').innerText = data.candidates_count;

                    renderCandidates(data.candidates);
                }
            } catch (err) {
                alert('Ingestion error: ' + err);
            } finally {
                btn.innerHTML = '<i class="fa-solid fa-magnifying-glass"></i> Parse Repo';
            }
        }

        function renderCandidates(candidates) {
            const container = document.getElementById('candidateList');
            document.getElementById('candidateCountBadge').innerText = candidates.length + ' Tasks';
            container.innerHTML = '';

            candidates.forEach((c, idx) => {
                const div = document.createElement('div');
                div.className = 'p-2.5 rounded bg-gray-900 hover:bg-gray-800/80 border border-gray-800 cursor-pointer transition flex justify-between items-center';
                div.onclick = () => selectCandidate(c);
                div.innerHTML = `
                    <div>
                        <div class="text-xs font-semibold text-white">${c.title}</div>
                        <div class="text-[10px] text-gray-400">${c.description.substring(0, 50)}...</div>
                    </div>
                    <span class="text-[9px] px-1.5 py-0.5 rounded font-mono ${c.task_type === 'test' ? 'tag-blue' : 'tag-green'}">${c.task_type}</span>
                `;
                container.appendChild(div);
            });
        }

        function selectCandidate(c) {
            document.getElementById('taskTitle').value = c.title;
        }

        async function runTriadGate() {
            const btn = document.getElementById('evaluateBtn');
            btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Evaluating...';
            btn.disabled = true;

            const payload = {
                task_id: "task_" + Date.now().toString().slice(-4),
                title: document.getElementById('taskTitle').value,
                problem_description: "Automated benchmark evaluation for " + document.getElementById('taskTitle').value,
                requirements: ["Implement core functionality", "Pass boundary conditions"],
                acceptance_criteria: ["All tests pass cleanly"],
                solution_code: document.getElementById('solutionCode').value,
                test_code: document.getElementById('testCode').value,
                min_mutation_score: parseFloat(document.getElementById('minScore').value) || 0.4
            };

            try {
                const res = await fetch('/api/quality-gate/evaluate', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify(payload)
                });
                const data = await res.json();
                if (data.success) {
                    latestResult = data.result;
                    latestHarbor = data.harbor_task;
                    renderGateOutcome(data.result);
                }
            } catch (err) {
                alert('Evaluation error: ' + err);
            } finally {
                btn.innerHTML = '<i class="fa-solid fa-play"></i> Evaluate Triad Quality Gate';
                btn.disabled = false;
            }
        }

        function renderGateOutcome(res) {
            const decisionBadge = document.getElementById('decisionBadge');
            if (res.decision === 'ACCEPTED') {
                decisionBadge.className = 'text-xs px-2.5 py-1 rounded font-bold font-mono tracking-wide tag-green';
                decisionBadge.innerText = 'ACCEPTED';
            } else {
                decisionBadge.className = 'text-xs px-2.5 py-1 rounded font-bold font-mono tracking-wide tag-rose';
                decisionBadge.innerText = 'REJECTED';
            }

            // Signal 1
            const mut = res.signals.mutation_diagnostics;
            document.getElementById('scoreMutation').innerText = mut.mutation_score.toFixed(2);
            document.getElementById('mutantKillRatio').innerText = `${mut.mutants_killed} / ${mut.mutants_executed} mutants killed`;
            const sig1Badge = document.getElementById('sig1Badge');
            sig1Badge.innerText = mut.mutation_score >= (parseFloat(document.getElementById('minScore').value) || 0.4) ? 'PASS' : 'FAIL';
            sig1Badge.className = sig1Badge.innerText === 'PASS' ? 'text-[10px] px-1.5 py-0.5 rounded font-mono tag-green' : 'text-[10px] px-1.5 py-0.5 rounded font-mono tag-rose';

            // Signal 2
            const oracle = res.signals.oracleshield_checks;
            const passingOracle = oracle.filter(c => c.status === 'pass' || c.status === 'info').length;
            document.getElementById('oraclePassCount').innerText = `${passingOracle} / ${oracle.length}`;
            const sig2Badge = document.getElementById('sig2Badge');
            sig2Badge.innerText = passingOracle === oracle.length ? 'PASS' : 'FAIL';
            sig2Badge.className = sig2Badge.innerText === 'PASS' ? 'text-[10px] px-1.5 py-0.5 rounded font-mono tag-green' : 'text-[10px] px-1.5 py-0.5 rounded font-mono tag-rose';

            // Signal 3
            const agent = res.signals.agent_probe;
            document.getElementById('agentOutcome').innerText = agent.pass_fail.toUpperCase();
            document.getElementById('agentTelemetry').innerText = `${agent.execution_time.toFixed(2)}s | ${agent.token_info?.total_estimated_tokens || 0} tokens`;
            const sig3Badge = document.getElementById('sig3Badge');
            sig3Badge.innerText = agent.pass_fail === 'pass' ? 'PASS' : 'FAIL';
            sig3Badge.className = sig3Badge.innerText === 'PASS' ? 'text-[10px] px-1.5 py-0.5 rounded font-mono tag-green' : 'text-[10px] px-1.5 py-0.5 rounded font-mono tag-rose';

            // Log
            const log = document.getElementById('diagnosticsLog');
            log.innerHTML = '';
            if (res.rejection_reasons.length === 0) {
                log.innerHTML = `<div class="text-emerald-400 font-semibold"><i class="fa-solid fa-circle-check"></i> All three quality signals accepted. Task certified for evaluation benchmark.</div>`;
            } else {
                res.rejection_reasons.forEach(r => {
                    log.innerHTML += `<div class="text-rose-400"><i class="fa-solid fa-triangle-exclamation"></i> ${r}</div>`;
                });
            }

            // Enable downloads
            const btnH = document.getElementById('btnDownloadHarbor');
            btnH.disabled = false;
            btnH.className = 'px-3 py-1.5 rounded text-xs bg-cyan-700 hover:bg-cyan-600 text-white font-medium flex items-center gap-1.5 cursor-pointer transition';

            const btnE = document.getElementById('btnDownloadEvidence');
            btnE.disabled = false;
            btnE.className = 'px-3 py-1.5 rounded text-xs bg-indigo-700 hover:bg-indigo-600 text-white font-medium flex items-center gap-1.5 cursor-pointer transition';
        }

        function downloadHarborTask() {
            if (!latestHarbor) return;
            const blob = new Blob([JSON.stringify(latestHarbor, null, 2)], {type: 'application/json'});
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `harbor_task_${latestHarbor.id}.json`;
            a.click();
        }

        function downloadEvidence() {
            if (!latestResult) return;
            const blob = new Blob([JSON.stringify(latestResult, null, 2)], {type: 'application/json'});
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `evidence_package_${latestResult.task_id}.json`;
            a.click();
        }

        function loadSampleTask() {
            document.getElementById('solutionCode').value = `def calc_stats(numbers):
    if not numbers:
        return {"mean": 0.0, "total": 0}
    total = sum(numbers)
    return {"mean": total / len(numbers), "total": total}`;

            document.getElementById('testCode').value = `from solution import calc_stats

def test_normal():
    res = calc_stats([2, 4, 6])
    assert res["mean"] == 4.0
    assert res["total"] == 12

def test_empty():
    res = calc_stats([])
    assert res["mean"] == 0.0`;
        }

        // Load calibration summary on start
        window.addEventListener('DOMContentLoaded', async () => {
            try {
                const res = await fetch('/api/calibration/summary');
                const data = await res.json();
                if (data.pearson_r !== undefined) {
                    document.getElementById('readoutPearson').innerText = `r = ${data.pearson_r.toFixed(2)}`;
                }
            } catch(e) {}
        });
    </script>
</body>
</html>
"""
    return HTMLResponse(content=html_content)
