"""Triad Quality Gate for MutationGate (B-M8).

Synthesizes three orthogonal quality signals:
1. Mutation Diagnostics (test-suite fault detection efficiency & surviving mutants)
2. OracleShield Static Semantic Checks (anti-cheating, no literal leaks, no monkeypatching)
3. Agent Probe (empirical solvability & telemetry under single-agent sandbox)

A generated task is ACCEPTED only if ALL THREE signals accept.
Generates an auditable Evidence Package and exports Harbor/Terminal-Bench compatible task JSON.
"""

import ast
import hashlib
import os
import json
import re
import sys
import tempfile
import time
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum

from mutationgate.specification import TaskSpec
from mutationgate.mutation import MutationRunner, MutationConfig, MutationResult
from mutationgate.oracleshield import OracleShield, CheckResult
from mutationgate.agent_probe import AgentProbe, AgentProbeConfig, AgentProbeResult
from mutationgate.sandbox import run_sandboxed_command, scrubbed_env


class TriadGateDecision(Enum):
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    FLAGGED = "FLAGGED"


@dataclass
class PreFlightResult:
    """Result of cheap deterministic pre-flight checks run before the Triad Gate."""
    passed: bool
    fail_to_pass_ok: bool
    flakiness_ok: bool
    leak_check_ok: bool
    runs_observed: List[bool] = field(default_factory=list)
    reasons: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "passed": self.passed,
            "fail_to_pass_ok": self.fail_to_pass_ok,
            "flakiness_ok": self.flakiness_ok,
            "leak_check_ok": self.leak_check_ok,
            "runs_observed": self.runs_observed,
            "reasons": self.reasons,
        }


@dataclass
class QualityGateConfig:
    """Configuration thresholds for the Triad Quality Gate."""
    min_mutation_score: float = 0.4  # Minimum required fault detection score (0.0 - 1.0)
    flag_margin: float = 0.10  # Borderline margin above min_mutation_score that triggers FLAGGED
    allowed_oracle_statuses: List[str] = field(default_factory=lambda: ["pass", "info", "warning"])
    strict_oracle: bool = False  # If True, warnings in OracleShield cause rejection
    require_agent_pass: bool = True  # Verifies reference solution passes tests in sandbox
    flakiness_runs: int = 3  # Number of pre-flight determinism runs
    run_preflight: bool = True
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
    evaluation_version: int = 1
    parent_version: Optional[int] = None
    lifecycle_stage: str = "rejected"
    decision_branch: str = "DT_REJECTED"
    preflight_result: Optional[PreFlightResult] = None
    content_hashes: Dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize result to a clean, auditable dictionary."""
        return {
            "task_id": self.task_id,
            "decision": self.decision.value,
            "decision_branch": self.decision_branch,
            "passed": self.passed,
            "lifecycle_stage": self.lifecycle_stage,
            "evaluation_version": self.evaluation_version,
            "parent_version": self.parent_version,
            "timestamp": self.timestamp,
            "content_hashes": self.content_hashes,
            "preflight": self.preflight_result.to_dict() if self.preflight_result else None,
            "rejection_reasons": self.rejection_reasons,
            "signals": {
                "mutation_diagnostics": {
                    "mutation_score": self.mutation_result.mutation_score,
                    "adjusted_mutation_score": self.mutation_result.adjusted_mutation_score,
                    "seed": self.mutation_result.seed,
                    "operator_mix": self.mutation_result.operator_mix,
                    "mutants_generated": self.mutation_result.mutants_generated,
                    "mutants_executed": self.mutation_result.mutants_executed,
                    "mutants_killed": self.mutation_result.mutants_killed,
                    "mutants_surviving": self.mutation_result.mutants_surviving,
                    "mutants_timed_out": self.mutation_result.mutants_timed_out,
                    "mutants_deduplicated": self.mutation_result.mutants_deduplicated,
                    "equivalent_suspects": self.mutation_result.equivalent_suspects,
                    "mutants_equivalent_or_unsupported": self.mutation_result.mutants_equivalent_or_unsupported,
                    "surviving_examples": self.mutation_result.surviving_mutant_examples,
                    "mutant_records": self.mutation_result.mutant_records,
                    "errors": self.mutation_result.errors,
                    "disclaimer": self.mutation_result.disclaimer
                },
                "oracleshield_checks": [
                    {
                        "check_id": c.check_id,
                        "check_name": c.check_name,
                        "status": c.status,
                        "evidence": c.evidence,
                        "reason": c.reason,
                        "limitations": c.limitations,
                        "findings": c.findings,
                    }
                    for c in self.oracle_results
                ],
                "agent_probe": {
                    "agent_model": self.agent_result.agent_model.value,
                    "pass_fail": self.agent_result.pass_fail,
                    "execution_time": self.agent_result.execution_time,
                    "attempts": self.agent_result.attempts,
                    "test_results": self.agent_result.test_results,
                    "error_info": self.agent_result.error_info,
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

    @staticmethod
    def validate_harbor_task(harbor_doc: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Validate a Harbor task payload against harbor-task-v1 export integrity rules."""
        errors: List[str] = []
        if harbor_doc.get("schema_version") != "harbor-task-v1":
            errors.append("schema_version must be 'harbor-task-v1'")
        for req_key in ("id", "name", "instruction"):
            val = harbor_doc.get(req_key)
            if not isinstance(val, str) or not val.strip():
                errors.append(f"'{req_key}' must be a non-empty string")
        spec = harbor_doc.get("specification")
        if not isinstance(spec, dict):
            errors.append("'specification' must be an object")
        else:
            if not isinstance(spec.get("requirements"), list) or len(spec.get("requirements", [])) == 0:
                errors.append("'specification.requirements' must be a non-empty list")
            if not isinstance(spec.get("acceptance_criteria"), list) or len(spec.get("acceptance_criteria", [])) == 0:
                errors.append("'specification.acceptance_criteria' must be a non-empty list")
        env = harbor_doc.get("environment")
        if not isinstance(env, dict) or not env.get("type") or not env.get("test_command"):
            errors.append("'environment' must include 'type' and 'test_command'")
        qg = harbor_doc.get("quality_gate")
        if not isinstance(qg, dict):
            errors.append("'quality_gate' metadata must be present")
        else:
            if qg.get("decision") != "ACCEPTED":
                errors.append(f"quality_gate.decision must be ACCEPTED (got {qg.get('decision')})")
            if qg.get("oracle_status") != "pass":
                errors.append(f"quality_gate.oracle_status must be pass (got {qg.get('oracle_status')})")
        return len(errors) == 0, errors

    def export_harbor_task(
        self,
        output_path: str,
        task_spec: Optional[TaskSpec] = None,
        allow_unaccepted: bool = False
    ) -> Path:
        """Export Harbor-compatible task JSON file. Refuses rejected tasks unless allow_unaccepted=True."""
        if not allow_unaccepted and self.decision != TriadGateDecision.ACCEPTED:
            raise ValueError(
                f"Export blocked: task '{self.task_id}' has decision '{self.decision.value}'. "
                "Only ACCEPTED tasks can be exported as verified Harbor tasks."
            )
        harbor_doc = self.to_harbor_task(task_spec)
        if not allow_unaccepted:
            valid, errs = self.validate_harbor_task(harbor_doc)
            if not valid:
                raise ValueError(f"Harbor schema validation failed: {'; '.join(errs)}")
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(harbor_doc, indent=2), encoding="utf-8")
        return path


class QualityGate:
    """The Triad Quality Gate orchestrator."""

    def __init__(self, config: Optional[QualityGateConfig] = None):
        self.config = config or QualityGateConfig()
        self.mutation_runner = MutationRunner(self.config.mutation_config)
        self.oracleshield = OracleShield()
        self.agent_probe = AgentProbe(self.config.agent_probe_config)

    def _run_suite_once(self, code: str, test_code: str, module_name: str, timeout: int = 10) -> bool:
        """Execute test_code against code once in a scrubbed sandbox."""
        with tempfile.TemporaryDirectory(prefix="mg_preflight_") as tmpdir:
            tmp_path = Path(tmpdir)
            (tmp_path / f"{module_name}.py").write_text(code, encoding="utf-8")
            (tmp_path / "solution.py").write_text(code, encoding="utf-8")
            test_file = tmp_path / "test_solution.py"
            test_file.write_text(test_code, encoding="utf-8")
            res = run_sandboxed_command(
                [sys.executable, "-m", "pytest", str(test_file), "-q"],
                cwd=tmp_path,
                timeout=timeout,
                env=scrubbed_env(pythonpath=tmp_path),
                cpu_limit_s=timeout + 2,
            )
            return (not res.timed_out) and res.error is None and res.returncode == 0

    @staticmethod
    def _check_solution_leak(solution_code: str, prompt: str, starter_code: Optional[str]) -> bool:
        """Return True if no solution leakage is detected in prompt or starter code."""
        sol_norm = re.sub(r"\s+", " ", solution_code.strip())
        if len(sol_norm) < 24:
            return True
        for surface in (prompt or "", starter_code or ""):
            surf_norm = re.sub(r"\s+", " ", surface.strip())
            if not surf_norm:
                continue
            if sol_norm in surf_norm:
                return False
            try:
                sol_ast = ast.dump(ast.parse(solution_code), include_attributes=False)
                surf_ast = ast.dump(ast.parse(surface), include_attributes=False)
                if len(sol_ast) > 60 and sol_ast in surf_ast:
                    return False
            except SyntaxError:
                pass
        return True

    def _run_flakiness_check(self, code: str, test_code: str, module_name: str, n_runs: int, timeout: int = 15) -> List[bool]:
        """Run test_code n_runs times inside a single sandboxed Python process."""
        with tempfile.TemporaryDirectory(prefix="mg_flaky_") as tmpdir:
            tmp_path = Path(tmpdir)
            (tmp_path / f"{module_name}.py").write_text(code, encoding="utf-8")
            (tmp_path / "solution.py").write_text(code, encoding="utf-8")
            test_file = tmp_path / "test_solution.py"
            test_file.write_text(test_code, encoding="utf-8")
            driver = (
                "import json, pytest\n"
                f"res = [pytest.main([{repr(str(test_file))}, '-q', '-p', 'no:cacheprovider']) == 0 for _ in range({n_runs})]\n"
                "print('MG_RUNS:' + json.dumps(res))\n"
            )
            res = run_sandboxed_command(
                [sys.executable, "-c", driver],
                cwd=tmp_path,
                timeout=timeout,
                env=scrubbed_env(pythonpath=tmp_path),
                cpu_limit_s=timeout + 2,
            )
            if res.timed_out or res.error is not None:
                return [False] * n_runs
            for line in res.stdout.splitlines():
                if line.startswith("MG_RUNS:"):
                    try:
                        return list(json.loads(line[8:]))
                    except Exception:
                        pass
            return [res.returncode == 0] * n_runs

    def _run_preflight(
        self,
        task_spec: TaskSpec,
        solution_code: str,
        test_code: str,
        module_name: str,
        starter_code: Optional[str] = None,
    ) -> PreFlightResult:
        """Run FAIL->PASS, 3x flakiness, and solution-leak pre-flight checks."""
        reasons: List[str] = []
        leak_ok = self._check_solution_leak(solution_code, task_spec.problem_description, starter_code)
        if not leak_ok:
            reasons.append("Pre-flight FAILED [leak_check]: Reference solution body appears in prompt or starter code.")

        n_runs = max(1, self.config.flakiness_runs)
        runs = self._run_flakiness_check(solution_code, test_code, module_name, n_runs)

        flakiness_ok = len(set(runs)) == 1
        if not flakiness_ok:
            reasons.append(f"Pre-flight FAILED [flaky]: Test suite produced inconsistent outcomes across {n_runs} runs: {runs}.")

        ref_passes = all(runs)
        fail_to_pass_ok = ref_passes
        if not ref_passes:
            reasons.append("Pre-flight FAILED [FAIL->PASS]: Reference solution did not pass the test suite.")
        elif starter_code is not None:
            starter_passes = self._run_suite_once(starter_code, test_code, module_name)
            if starter_passes:
                fail_to_pass_ok = False
                reasons.append("Pre-flight FAILED [FAIL->PASS]: Test suite already passes on starter/unsolved code.")

        passed = leak_ok and flakiness_ok and fail_to_pass_ok
        return PreFlightResult(
            passed=passed,
            fail_to_pass_ok=fail_to_pass_ok,
            flakiness_ok=flakiness_ok,
            leak_check_ok=leak_ok,
            runs_observed=runs,
            reasons=reasons,
        )

    def evaluate(
        self,
        task_spec: TaskSpec,
        solution_code: str,
        test_code: str,
        module_name: str = "solution",
        starter_code: Optional[str] = None,
    ) -> QualityGateResult:
        """
        Evaluate a candidate task through Pre-Flight and all three Triad signals.

        Decision Table:
        - DT_PREFLIGHT_FAIL -> REJECTED
        - DT_LOW_MUTATION_SCORE -> REJECTED (mutation_score < min_mutation_score)
        - DT_ORACLE_HARD_FAIL -> REJECTED (OracleShield anti_cheat/genuine_contradiction or strict warning)
        - DT_AGENT_PROBE_FAIL -> REJECTED (require_agent_pass and agent_probe.pass_fail == 'fail')
        - DT_FLAGGED_ORACLE_WARNING -> FLAGGED (keyword_mismatch-only / warning when not strict_oracle)
        - DT_FLAGGED_AGENT_INCONCLUSIVE -> FLAGGED (agent_probe timeout/error)
        - DT_FLAGGED_BORDERLINE_MUTATION -> FLAGGED (score within flag_margin of threshold)
        - DT_ACCEPTED -> ACCEPTED
        """
        rejection_reasons: List[str] = []
        content_hashes = {
            "spec_sha256": hashlib.sha256(
                json.dumps({
                    "task_id": task_spec.task_id,
                    "title": task_spec.title,
                    "problem": task_spec.problem_description,
                    "requirements": task_spec.requirements,
                    "acceptance_criteria": task_spec.acceptance_criteria,
                }, sort_keys=True).encode("utf-8")
            ).hexdigest(),
            "solution_sha256": hashlib.sha256(solution_code.encode("utf-8")).hexdigest(),
            "test_sha256": hashlib.sha256(test_code.encode("utf-8")).hexdigest(),
        }

        preflight_res: Optional[PreFlightResult] = None
        if self.config.run_preflight:
            preflight_res = self._run_preflight(task_spec, solution_code, test_code, module_name, starter_code=starter_code)
            rejection_reasons.extend(preflight_res.reasons)

        # Signal 1: Mutation Diagnostics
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

        # Signal 2: OracleShield Static Semantic Checks
        oracle_results = self.oracleshield.run_all_checks(
            test_code=test_code,
            solution_code=solution_code,
            acceptance_criteria=task_spec.acceptance_criteria,
            requirements=task_spec.requirements,
            module_name=module_name,
        )

        allowed_statuses = set(self.config.allowed_oracle_statuses)
        if self.config.strict_oracle and "warning" in allowed_statuses:
            allowed_statuses.remove("warning")

        hard_oracle_fails: List[CheckResult] = []
        soft_oracle_warnings: List[CheckResult] = []
        for c in oracle_results:
            if c.status not in allowed_statuses:
                # Keyword-mismatch-only findings in CONTRADICTIONS are soft warnings unless strict_oracle=True
                cats = {f.get("category") for f in (c.findings or [])}
                if (not self.config.strict_oracle) and c.check_id == OracleShield.CHECK_CONTRADICTIONS and cats == {"keyword_mismatch"}:
                    soft_oracle_warnings.append(c)
                else:
                    hard_oracle_fails.append(c)
            elif c.status == "warning":
                soft_oracle_warnings.append(c)

        for check in hard_oracle_fails:
            rejection_reasons.append(f"Signal 2 (OracleShield) FAILED [{check.check_name}]: {check.evidence}")

        # Signal 3: Agent Probe
        agent_res = self.agent_probe.run(
            task_spec=task_spec,
            solution_code=solution_code,
            test_code=test_code
        )
        if self.config.require_agent_pass and agent_res.pass_fail == "fail":
            rejection_reasons.append(
                f"Signal 3 (Agent Probe) FAILED: Agent evaluation returned '{agent_res.pass_fail}'. "
                f"Reference solution did not cleanly pass the test suite in the sandbox."
            )

        # Decision Table Evaluation
        if preflight_res is not None and not preflight_res.passed:
            decision = TriadGateDecision.REJECTED
            decision_branch = "DT_PREFLIGHT_FAIL"
        elif mutation_res.mutation_score < self.config.min_mutation_score:
            decision = TriadGateDecision.REJECTED
            decision_branch = "DT_LOW_MUTATION_SCORE"
        elif hard_oracle_fails:
            decision = TriadGateDecision.REJECTED
            decision_branch = "DT_ORACLE_HARD_FAIL"
        elif self.config.require_agent_pass and agent_res.pass_fail == "fail":
            decision = TriadGateDecision.REJECTED
            decision_branch = "DT_AGENT_PROBE_FAIL"
        elif self.config.require_agent_pass and agent_res.pass_fail in ("timeout", "error"):
            decision = TriadGateDecision.FLAGGED
            decision_branch = "DT_FLAGGED_AGENT_INCONCLUSIVE"
            rejection_reasons.append(f"Signal 3 (Agent Probe) FLAGGED: inconclusive status '{agent_res.pass_fail}'.")
        elif soft_oracle_warnings:
            decision = TriadGateDecision.FLAGGED
            decision_branch = "DT_FLAGGED_ORACLE_WARNING"
            for w in soft_oracle_warnings:
                rejection_reasons.append(f"Signal 2 (OracleShield) FLAGGED [{w.check_name}]: {w.evidence}")
        elif (
            self.config.min_mutation_score > 0
            and mutation_res.mutation_score < 1.0
            and mutation_res.mutation_score < (self.config.min_mutation_score + self.config.flag_margin)
        ):
            decision = TriadGateDecision.FLAGGED
            decision_branch = "DT_FLAGGED_BORDERLINE_MUTATION"
            rejection_reasons.append(
                f"Signal 1 (Mutation) FLAGGED: score {mutation_res.mutation_score:.2f} is within "
                f"{self.config.flag_margin:.2f} of threshold {self.config.min_mutation_score:.2f}."
            )
        else:
            decision = TriadGateDecision.ACCEPTED
            decision_branch = "DT_ACCEPTED"

        passed = (decision == TriadGateDecision.ACCEPTED)

        evidence_package = {
            "triad_verdict": decision.value,
            "decision_branch": decision_branch,
            "content_hashes": content_hashes,
            "criteria_evaluated": {
                "preflight_passed": preflight_res.passed if preflight_res else True,
                "mutation_threshold_met": mutation_res.mutation_score >= self.config.min_mutation_score,
                "oracle_checks_passed": len(hard_oracle_fails) == 0,
                "agent_probe_passed": agent_res.pass_fail == "pass" if self.config.require_agent_pass else True
            },
            "diagnostics": {
                "mutation_score": mutation_res.mutation_score,
                "adjusted_mutation_score": mutation_res.adjusted_mutation_score,
                "mutants_killed": mutation_res.mutants_killed,
                "mutants_surviving": mutation_res.mutants_surviving,
                "oracle_violations_count": len(hard_oracle_fails),
                "oracle_warnings_count": len(soft_oracle_warnings),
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
            evidence_package=evidence_package,
            lifecycle_stage=decision.value.lower(),
            decision_branch=decision_branch,
            preflight_result=preflight_res,
            content_hashes=content_hashes,
        )
