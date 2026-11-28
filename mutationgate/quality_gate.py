"""Triad Quality Gate for MutationGate (B-M8).

Synthesizes three orthogonal quality signals:
1. Mutation Diagnostics (test-suite fault detection efficiency & surviving mutants)
2. OracleShield Static Semantic Checks (anti-cheating, no literal leaks, no monkeypatching)
3. Agent Probe (empirical solvability & telemetry under single-agent sandbox)

A generated task is ACCEPTED only if ALL THREE signals accept.
Generates an auditable Evidence Package and exports Harbor/Terminal-Bench compatible task JSON.
"""

import os
import json
import time
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum

from mutationgate.specification import TaskSpec
from mutationgate.mutation import MutationRunner, MutationConfig, MutationResult
from mutationgate.oracleshield import OracleShield, CheckResult
from mutationgate.agent_probe import AgentProbe, AgentProbeConfig, AgentProbeResult


class TriadGateDecision(Enum):
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"


@dataclass
class QualityGateConfig:
    """Configuration thresholds for the Triad Quality Gate."""
    min_mutation_score: float = 0.4  # Minimum required fault detection score (0.0 - 1.0)
    allowed_oracle_statuses: List[str] = field(default_factory=lambda: ["pass", "info", "warning"])
    strict_oracle: bool = False  # If True, warnings in OracleShield cause rejection
    require_agent_pass: bool = True  # Verifies reference solution passes tests in sandbox
    mutation_config: Optional[MutationConfig] = None
    agent_probe_config: Optional[AgentProbeConfig] = None


@dataclass
class QualityGateResult:
    """Comprehensive result of Triad Quality Gate evaluation."""
    task_id: str
    decision: TriadGateDecision
    passed: bool
    mutation_result: MutationResult
    oracle_results: List[CheckResult]
    agent_result: AgentProbeResult
    rejection_reasons: List[str] = field(default_factory=list)
    evidence_package: Dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize result to a clean, auditable dictionary."""
        return {
            "task_id": self.task_id,
            "decision": self.decision.value,
            "passed": self.passed,
            "timestamp": self.timestamp,
            "rejection_reasons": self.rejection_reasons,
            "signals": {
                "mutation_diagnostics": {
                    "mutation_score": self.mutation_result.mutation_score,
                    "mutants_generated": self.mutation_result.mutants_generated,
                    "mutants_executed": self.mutation_result.mutants_executed,
                    "mutants_killed": self.mutation_result.mutants_killed,
                    "mutants_surviving": self.mutation_result.mutants_surviving,
                    "surviving_examples": self.mutation_result.surviving_mutant_examples,
                    "disclaimer": self.mutation_result.disclaimer
                },
                "oracleshield_checks": [
                    {
                        "check_id": c.check_id,
                        "check_name": c.check_name,
                        "status": c.status,
                        "evidence": c.evidence,
                        "reason": c.reason
                    }
                    for c in self.oracle_results
                ],
                "agent_probe": {
                    "agent_model": self.agent_result.agent_model.value,
                    "pass_fail": self.agent_result.pass_fail,
                    "execution_time": self.agent_result.execution_time,
                    "attempts": self.agent_result.attempts,
                    "token_info": self.agent_result.token_info,
                    "reproducibility": self.agent_result.reproducibility_metadata
                }
            },
            "evidence_package": self.evidence_package
        }

    def export_evidence(self, output_path: str) -> Path:
        """Export the full evidence package to a JSON file."""
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")
        return path

    def to_harbor_task(self, task_spec: Optional[TaskSpec] = None) -> Dict[str, Any]:
        """Format task into Harbor / Terminal-Bench compatible task JSON specification."""
        title = task_spec.title if task_spec else self.task_id
        problem = task_spec.problem_description if task_spec else ""
        reqs = task_spec.requirements if task_spec else []
        ac = task_spec.acceptance_criteria if task_spec else []
        files = task_spec.files_likely_involved if task_spec else []

        return {
            "id": self.task_id,
            "schema_version": "harbor-task-v1",
            "name": title,
            "instruction": problem,
            "specification": {
                "requirements": reqs,
                "acceptance_criteria": ac,
                "target_files": files
            },
            "environment": {
                "type": "python",
                "test_command": "pytest test_solution.py"
            },
            "quality_gate": {
                "decision": self.decision.value,
                "mutation_score": self.mutation_result.mutation_score,
                "agent_pass_rate": 1.0 if self.agent_result.pass_fail == "pass" else 0.0,
                "oracle_status": "pass" if all(c.status in ["pass", "info"] for c in self.oracle_results) else "fail",
                "verified_at": self.timestamp
            }
        }

    def export_harbor_task(self, output_path: str, task_spec: Optional[TaskSpec] = None) -> Path:
        """Export Harbor-compatible task JSON file."""
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_harbor_task(task_spec), indent=2), encoding="utf-8")
        return path


class QualityGate:
    """The Triad Quality Gate orchestrator."""

    def __init__(self, config: Optional[QualityGateConfig] = None):
        self.config = config or QualityGateConfig()
        self.mutation_runner = MutationRunner(self.config.mutation_config)
        self.oracleshield = OracleShield()
        self.agent_probe = AgentProbe(self.config.agent_probe_config)

    def evaluate(
        self,
        task_spec: TaskSpec,
        solution_code: str,
        test_code: str,
        module_name: str = "solution"
    ) -> QualityGateResult:
        """
        Evaluate a candidate task through all three orthogonal quality signals.

        Args:
            task_spec: Task specification
            solution_code: Reference solution source code
            test_code: Synthesized test suite source code
            module_name: Module name for the sandbox imports

        Returns:
            QualityGateResult containing the ACCEPTED/REJECTED decision and evidence.
        """
        rejection_reasons: List[str] = []

        # ----------------------------------------------------
        # Signal 1: Mutation Diagnostics
        # ----------------------------------------------------
        mutation_res = self.mutation_runner.run_mutation(
            solution_code=solution_code,
            test_code=test_code,
            module_name=module_name
        )

        if mutation_res.mutation_score < self.config.min_mutation_score:
            rejection_reasons.append(
                f"Signal 1 (Mutation Diagnostics) FAILED: Mutation score {mutation_res.mutation_score:.2f} "
                f"is below required threshold of {self.config.min_mutation_score:.2f}. "
                f"Test suite failed to detect sufficient synthetic faults ({mutation_res.mutants_surviving} survived)."
            )

        # ----------------------------------------------------
        # Signal 2: OracleShield Static Semantic Checks
        # ----------------------------------------------------
        oracle_results = self.oracleshield.run_all_checks(
            test_code=test_code,
            solution_code=solution_code,
            acceptance_criteria=task_spec.acceptance_criteria,
            requirements=task_spec.requirements
        )

        allowed_statuses = set(self.config.allowed_oracle_statuses)
        if self.config.strict_oracle and "warning" in allowed_statuses:
            allowed_statuses.remove("warning")

        failing_checks = [c for c in oracle_results if c.status not in allowed_statuses]
        if failing_checks:
            for check in failing_checks:
                rejection_reasons.append(
                    f"Signal 2 (OracleShield) FAILED [{check.check_name}]: {check.evidence}"
                )

        # ----------------------------------------------------
        # Signal 3: Agent Probe (Solvability & Telemetry)
        # ----------------------------------------------------
        agent_res = self.agent_probe.run(
            task_spec=task_spec,
            solution_code=solution_code,
            test_code=test_code
        )

        if self.config.require_agent_pass and agent_res.pass_fail != "pass":
            rejection_reasons.append(
                f"Signal 3 (Agent Probe) FAILED: Agent evaluation returned '{agent_res.pass_fail}'. "
                f"Reference solution did not cleanly pass the test suite in the sandbox."
            )

        # ----------------------------------------------------
        # Triad Gate Decision
        # ----------------------------------------------------
        passed = (len(rejection_reasons) == 0)
        decision = TriadGateDecision.ACCEPTED if passed else TriadGateDecision.REJECTED

        # Construct comprehensive evidence package
        evidence_package = {
            "triad_verdict": decision.value,
            "criteria_evaluated": {
                "mutation_threshold_met": mutation_res.mutation_score >= self.config.min_mutation_score,
                "oracle_checks_passed": len(failing_checks) == 0,
                "agent_probe_passed": agent_res.pass_fail == "pass" if self.config.require_agent_pass else True
            },
            "diagnostics": {
                "mutation_score": mutation_res.mutation_score,
                "mutants_killed": mutation_res.mutants_killed,
                "mutants_surviving": mutation_res.mutants_surviving,
                "oracle_violations_count": len(failing_checks),
                "agent_execution_time": agent_res.execution_time,
                "estimated_tokens": agent_res.token_info.get("total_estimated_tokens", 0) if agent_res.token_info else 0
            }
        }

        return QualityGateResult(
            task_id=task_spec.task_id,
            decision=decision,
            passed=passed,
            mutation_result=mutation_res,
            oracle_results=oracle_results,
            agent_result=agent_res,
            rejection_reasons=rejection_reasons,
            evidence_package=evidence_package
        )
