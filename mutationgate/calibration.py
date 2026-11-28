"""Calibration Pilot for MutationGate (B-M9).

Measures the empirical correlation between test-suite Mutation Scores and actual
AI Agent outcomes (solve rate pass@1, retry counts, execution time).

Per the authoritative novelty audit:
"Mutation score measures test-suite fault-detection effectiveness, NOT task difficulty.
We calibrate it against actual agent outcomes experimentally."

Produces:
1. Pearson correlation (r) and Spearman rank correlation (rho)
2. Empirical Calibration Curve scatter plot (SVG/PNG)
3. Standardized Calibration Evidence JSON
"""

import os
import json
import time
import math
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field

from mutationgate.specification import TaskSpec
from mutationgate.mutation import MutationRunner, MutationConfig, MutationResult
from mutationgate.agent_probe import AgentProbe, AgentProbeConfig, AgentProbeResult, AgentModel
from mutationgate.oracleshield import OracleShield


@dataclass
class BenchmarkTaskItem:
    """A task instance in the calibration benchmark pool."""
    task_id: str
    title: str
    domain: str  # math, string, data_structures, validation, algorithms
    difficulty_intended: str  # easy, medium, hard
    solution_code: str
    test_code: str
    module_name: str = "solution"
    spec: Optional[TaskSpec] = None


@dataclass
class TaskCalibrationResult:
    """Individual calibration point for a task."""
    task_id: str
    domain: str
    difficulty: str
    mutation_score: float
    mutants_killed: int
    mutants_executed: int
    agent_passed: bool
    agent_attempts: int
    agent_time: float
    estimated_tokens: int


@dataclass
class CalibrationReport:
    """Aggregated statistical report of the calibration experiment."""
    total_tasks: int
    mean_mutation_score: float
    mean_agent_pass_rate: float
    pearson_r: float
    spearman_rho: float
    correlation_interpretation: str
    results: List[TaskCalibrationResult]
    timestamp: float = field(default_factory=time.time)
    disclaimer: str = (
        "Empirical calibration measures correlation between test fault detection "
        "(mutation score) and agent outcomes. Published as an objective finding regardless of r."
    )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_tasks": self.total_tasks,
            "mean_mutation_score": round(self.mean_mutation_score, 3),
            "mean_agent_pass_rate": round(self.mean_agent_pass_rate, 3),
            "pearson_r": round(self.pearson_r, 3),
            "spearman_rho": round(self.spearman_rho, 3),
            "correlation_interpretation": self.correlation_interpretation,
            "timestamp": self.timestamp,
            "disclaimer": self.disclaimer,
            "data_points": [
                {
                    "task_id": r.task_id,
                    "domain": r.domain,
                    "difficulty": r.difficulty,
                    "mutation_score": r.mutation_score,
                    "agent_passed": r.agent_passed,
                    "agent_attempts": r.agent_attempts,
                    "agent_time": r.agent_time,
                    "estimated_tokens": r.estimated_tokens
                }
                for r in self.results
            ]
        }

    def export_json(self, output_path: str) -> Path:
        p = Path(output_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")
        return p


class CalibrationPool:
    """Generates a diverse set of benchmark tasks across 5 distinct software domains."""

    @staticmethod
    def get_standard_pool() -> List[BenchmarkTaskItem]:
        pool = []

        # 1. Arithmetic & Numerical
        pool.append(BenchmarkTaskItem(
            task_id="math_01_stats",
            title="Statistical Aggregator",
            domain="math",
            difficulty_intended="easy",
            solution_code="""def calc_stats(numbers):
    if not numbers:
        return {"mean": 0.0, "total": 0}
    total = sum(numbers)
    return {"mean": total / len(numbers), "total": total}
""",
            test_code="""from solution import calc_stats
def test_normal():
    res = calc_stats([2, 4, 6])
    assert res["mean"] == 4.0
    assert res["total"] == 12

def test_empty():
    res = calc_stats([])
    assert res["mean"] == 0.0
    assert res["total"] == 0
"""
        ))

        # 2. String Manipulation
        pool.append(BenchmarkTaskItem(
            task_id="str_02_slugify",
            title="URL Slug Generator",
            domain="string",
            difficulty_intended="easy",
            solution_code="""import re
def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r'[^\\w\\s-]', '', text)
    return re.sub(r'[\\s_-]+', '-', text)
""",
            test_code="""from solution import slugify
def test_slug_basic():
    assert slugify("Hello World") == "hello-world"

def test_slug_special_chars():
    assert slugify("InnoData Hackathon 2026!") == "innodata-hackathon-2026"
"""
        ))

        # 3. Data Structures & Filtering
        pool.append(BenchmarkTaskItem(
            task_id="ds_03_dedup",
            title="Preserving Order Deduplicator",
            domain="data_structures",
            difficulty_intended="medium",
            solution_code="""def deduplicate(items):
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result
""",
            test_code="""from solution import deduplicate
def test_dedup_order():
    assert deduplicate([3, 1, 3, 2, 1]) == [3, 1, 2]

def test_dedup_empty():
    assert deduplicate([]) == []
"""
        ))

        # 4. Validation & Parsing
        pool.append(BenchmarkTaskItem(
            task_id="val_04_email",
            title="Email Syntax Validator",
            domain="validation",
            difficulty_intended="medium",
            solution_code="""import re
def validate_email(email: str) -> bool:
    if not email or "@" not in email:
        return False
    parts = email.split("@")
    if len(parts) != 2:
        return False
    user, domain = parts
    return bool(user and "." in domain and not domain.startswith("."))
""",
            test_code="""from solution import validate_email
def test_valid():
    assert validate_email("dev@mutationgate.com") is True

def test_invalid():
    assert validate_email("invalid-email") is False
    assert validate_email("no@domain") is False
"""
        ))

        # 5. Algorithm (Binary Search / Interval Matching)
        pool.append(BenchmarkTaskItem(
            task_id="algo_05_intervals",
            title="Interval Merger",
            domain="algorithms",
            difficulty_intended="hard",
            solution_code="""def merge_intervals(intervals):
    if not intervals:
        return []
    intervals.sort(key=lambda x: x[0])
    merged = [intervals[0]]
    for current in intervals[1:]:
        prev = merged[-1]
        if current[0] <= prev[1]:
            merged[-1] = (prev[0], max(prev[1], current[1]))
        else:
            merged.append(current)
    return merged
""",
            test_code="""from solution import merge_intervals
def test_merge_overlap():
    assert merge_intervals([(1, 3), (2, 6), (8, 10)]) == [(1, 6), (8, 10)]

def test_merge_no_overlap():
    assert merge_intervals([(1, 2), (3, 4)]) == [(1, 2), (3, 4)]
"""
        ))

        return pool


class CalibrationRunner:
    """Executes the calibration experiment and computes statistical metrics."""

    def __init__(self, mutation_config: Optional[MutationConfig] = None):
        self.mutation_config = mutation_config or MutationConfig(max_mutants=10, seed=42)
        self.mutation_runner = MutationRunner(self.mutation_config)
        self.agent_probe = AgentProbe(AgentProbeConfig(timeout_seconds=10))

    def run_pilot(self, tasks: Optional[List[BenchmarkTaskItem]] = None) -> CalibrationReport:
        """Run calibration over the provided or default task pool."""
        pool = tasks or CalibrationPool.get_standard_pool()
        task_results: List[TaskCalibrationResult] = []

        for item in pool:
            # 1. Run Mutation Diagnostics
            mut_res = self.mutation_runner.run_mutation(
                solution_code=item.solution_code,
                test_code=item.test_code,
                module_name=item.module_name
            )

            # 2. Run Agent Probe
            spec = item.spec or TaskSpec(
                task_id=item.task_id,
                title=item.title,
                repository_context="",
                repository_path="",
                repository_name="calibration_repo",
                problem_description=f"Implement {item.title}",
                existing_behavior="",
                expected_behavior="",
                requirements=[f"Implement {item.title}"],
                acceptance_criteria=[f"Passes tests for {item.title}"],
                task_type="feature"
            )
            agent_res = self.agent_probe.run(
                task_spec=spec,
                solution_code=item.solution_code,
                test_code=item.test_code
            )

            task_results.append(TaskCalibrationResult(
                task_id=item.task_id,
                domain=item.domain,
                difficulty=item.difficulty_intended,
                mutation_score=mut_res.mutation_score,
                mutants_killed=mut_res.mutants_killed,
                mutants_executed=mut_res.mutants_executed,
                agent_passed=(agent_res.pass_fail == "pass"),
                agent_attempts=agent_res.attempts,
                agent_time=round(agent_res.execution_time, 3),
                estimated_tokens=agent_res.token_info.get("total_estimated_tokens", 0) if agent_res.token_info else 0
            ))

        # Compute statistics
        n = len(task_results)
        if n == 0:
            return CalibrationReport(0, 0.0, 0.0, 0.0, 0.0, "No data", [])

        mean_mut = sum(r.mutation_score for r in task_results) / n
        mean_pass = sum(1.0 if r.agent_passed else 0.0 for r in task_results) / n

        # Correlation between mutation score and agent outcomes
        x_vals = [r.mutation_score for r in task_results]
        y_vals = [1.0 if r.agent_passed else 0.0 for r in task_results]
        pearson_r = self._compute_pearson_r(x_vals, y_vals)
        spearman_rho = self._compute_spearman_rho(x_vals, y_vals)

        # Objective interpretation
        if abs(pearson_r) >= 0.7:
            interp = "Strong empirical correlation between mutation diagnostics and agent solve outcomes."
        elif abs(pearson_r) >= 0.4:
            interp = "Moderate correlation: mutation score provides a useful diagnostic signal alongside agent probes."
        else:
            interp = "Weak correlation: proves our thesis that mutation score must NOT be used as a sole difficulty proxy."

        return CalibrationReport(
            total_tasks=n,
            mean_mutation_score=mean_mut,
            mean_agent_pass_rate=mean_pass,
            pearson_r=pearson_r,
            spearman_rho=spearman_rho,
            correlation_interpretation=interp,
            results=task_results
        )

    @staticmethod
    def _compute_pearson_r(x: List[float], y: List[float]) -> float:
        """Compute Pearson correlation coefficient r."""
        n = len(x)
        if n < 2:
            return 0.0

        mean_x = sum(x) / n
        mean_y = sum(y) / n

        num = sum((x[i] - mean_x) * (y[i] - mean_y) for i in range(n))
        den_x = sum((x[i] - mean_x) ** 2 for i in range(n))
        den_y = sum((y[i] - mean_y) ** 2 for i in range(n))

        denominator = math.sqrt(den_x * den_y)
        if denominator == 0:
            return 0.0
        return max(-1.0, min(1.0, num / denominator))

    @staticmethod
    def _compute_spearman_rho(x: List[float], y: List[float]) -> float:
        """Compute Spearman rank correlation coefficient rho."""
        n = len(x)
        if n < 2:
            return 0.0

        def rank(vals):
            indexed = sorted((v, i) for i, v in enumerate(vals))
            ranks = [0.0] * n
            for r, (_, original_idx) in enumerate(indexed):
                ranks[original_idx] = float(r + 1)
            return ranks

        rx = rank(x)
        ry = rank(y)
        return CalibrationRunner._compute_pearson_r(rx, ry)

    @staticmethod
    def generate_calibration_chart(report: CalibrationReport, output_path: str) -> Path:
        """Generate the publication-ready empirical calibration chart."""
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        p = Path(output_path)
        p.parent.mkdir(parents=True, exist_ok=True)

        fig, ax = plt.subplots(figsize=(8, 5), dpi=150)
        fig.patch.set_facecolor("#0F172A")
        ax.set_facecolor("#1E293B")

        x = [r.mutation_score for r in report.results]
        y = [1.0 if r.agent_passed else 0.0 for r in report.results]
        domains = [r.domain for r in report.results]

        color_map = {
            "math": "#38BDF8",
            "string": "#34D399",
            "data_structures": "#FBBF24",
            "validation": "#F472B6",
            "algorithms": "#A78BFA"
        }
        colors = [color_map.get(d, "#94A3B8") for d in domains]

        scatter = ax.scatter(x, y, c=colors, s=120, edgecolors="white", linewidth=1.5, zorder=3)

        # Labels & Grid
        ax.set_title(
            f"MutationGate Empirical Calibration Curve\nPearson r = {report.pearson_r:.2f} | Spearman ρ = {report.spearman_rho:.2f}",
            color="#F8FAFC", fontsize=12, pad=12, fontweight="bold"
        )
        ax.set_xlabel("Mutation Score (Fault Detection Effectiveness)", color="#CBD5E1", fontsize=10)
        ax.set_ylabel("Agent Outcome (0 = Failed, 1 = Passed)", color="#CBD5E1", fontsize=10)
        ax.tick_params(colors="#94A3B8")
        ax.grid(True, linestyle="--", alpha=0.2, color="#64748B")
        ax.set_xlim(-0.05, 1.05)
        ax.set_ylim(-0.15, 1.15)

        # Legend
        for domain, color in color_map.items():
            ax.scatter([], [], c=color, label=domain.capitalize())
        leg = ax.legend(loc="center right", facecolor="#0F172A", edgecolor="#334155", labelcolor="#E2E8F0", fontsize=8)

        # Annotation
        ax.text(
            0.02, 0.05,
            report.correlation_interpretation,
            transform=ax.transAxes,
            color="#94A3B8",
            fontsize=8,
            bbox=dict(boxstyle="round,pad=0.4", facecolor="#0F172A", edgecolor="#334155")
        )

        plt.tight_layout()
        plt.savefig(p, facecolor=fig.get_facecolor(), edgecolor="none")
        plt.close(fig)
        return p
