"""Agent Probe for MutationGate — one-agent-only evaluation of generated tasks.

Per the quota/scope protection policy: ONE primary agent only.
No parallel agents, no agent swarms, no background agents.

Measures: pass@1, retry count, token usage (approx), wall-clock time.
Integrates with Quality Gate (B-M8) as one of three signals.
"""

import hashlib
import os
import sys
import tempfile
import time
import json
import re
import urllib.request
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
from enum import Enum

from mutationgate.sandbox import run_sandboxed_command, scrubbed_env


class AgentModel(Enum):
    CLAUDE_SONNET = "claude-sonnet-4-5"
    CLAUDE_HAIKU = "claude-haiku-3-5"
    GPT_4O_MINI = "gpt-4o-mini"
    GPT_4O = "gpt-4o"


@dataclass
class AgentProbeResult:
    """Result of an agent probe run."""
    task_id: str
    agent_model: AgentModel
    pass_fail: str  # "pass", "fail", "error", "timeout"
    execution_time: float  # seconds
    attempts: int  # number of times the agent tried
    test_results: str  # raw test output
    error_info: str  # error traceback if any
    token_info: Optional[Dict[str, Any]] = field(default=None)
    # Approximate token counts (if API not available, mark as estimated)
    token_info_estimated: bool = True
    reproducibility_metadata: Dict[str, Any] = field(default_factory=dict)
    runner_name: str = "template-only"


@dataclass
class AgentProbeConfig:
    """Configuration for agent probe."""
    agent_model: AgentModel = AgentModel.CLAUDE_SONNET
    timeout_seconds: int = 120  # fail fast
    max_retries: int = 1  # one attempt per the single-agent policy
    sandbox_dir: Optional[str] = None  # temp dir for execution
    capture_output: bool = True
    runner_name: str = "template-only"  # "template-only", "naive_baseline", "llm"


class AgentProbe:
    """Probes one coding agent against a generated task.

    Per policy: ONE agent only. No parallelization, no swarms.
    """

    def __init__(self, config: AgentProbeConfig = None):
        self.config = config or AgentProbeConfig()
        self.run_count = 0  # simple in-memory quota guard

    def run(self, task_spec, solution_code: str, test_code: str) -> AgentProbeResult:
        """Run the agent probe on a task.

        Args:
            task_spec: The TaskSpec for this task
            solution_code: The reference solution code
            test_code: The generated test suite code

        Returns:
            AgentProbeResult with all metrics
        """
        self.run_count += 1
        start_time = time.time()

        result = self._execute_agent_probe(task_spec, solution_code, test_code)

        execution_time = time.time() - start_time
        result.execution_time = execution_time

        return result

    @staticmethod
    def _strip_code_fences(text: str) -> str:
        text = text.strip()
        m = re.search(r"```(?:python)?\s*\n(.*?)```", text, flags=re.DOTALL)
        return m.group(1).strip() if m else text

    def _invoke_llm_solution(self, task_spec: Any, api_key: str) -> Tuple[Optional[str], Dict[str, Any], Optional[str]]:
        """Call an OpenAI-compatible HTTP endpoint to synthesize solution.py from task_spec only."""
        base_url = os.environ.get("MUTATIONGATE_LLM_BASE_URL", "https://api.openai.com/v1/chat/completions")
        model = os.environ.get("MUTATIONGATE_LLM_MODEL", self.config.agent_model.value)
        prompt = (
            "Write a self-contained Python module `solution.py` that satisfies the specification below.\n"
            "Return ONLY valid Python code, with no explanations.\n\n"
            f"Title: {getattr(task_spec, 'title', '')}\n"
            f"Problem:\n{getattr(task_spec, 'problem_description', '')}\n"
            f"Requirements: {json.dumps(getattr(task_spec, 'requirements', []))}\n"
            f"Acceptance Criteria: {json.dumps(getattr(task_spec, 'acceptance_criteria', []))}\n"
        )
        body = json.dumps({
            "model": model,
            "temperature": 0.0,
            "messages": [{"role": "user", "content": prompt}],
        }).encode("utf-8")
        req = urllib.request.Request(
            base_url,
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=min(self.config.timeout_seconds, 60)) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
            content = raw["choices"][0]["message"]["content"]
            code = self._strip_code_fences(content)
            usage = raw.get("usage") or {}
            meta = {
                "model_identity": raw.get("model", model),
                "usage": usage,
                "base_url": base_url,
            }
            return code, meta, None
        except Exception as exc:
            return None, {"model_identity": model, "base_url": base_url}, str(exc)

    def _execute_agent_probe(self, task_spec, solution_code, test_code) -> AgentProbeResult:
        """Execute the agent probe logic."""
        start_time = time.time()

        agent_model = self.config.agent_model
        task_id = task_spec.task_id
        runner_name = self.config.runner_name
        candidate_solution = solution_code
        llm_meta: Dict[str, Any] = {}

        if runner_name == "naive_baseline":
            # Naive baseline deliberately emits a minimal stub that should fail real tests
            candidate_solution = (
                "def __getattr__(name):\n"
                "    return lambda *args, **kwargs: None\n"
            )
        elif runner_name == "llm":
            api_key = os.environ.get("MUTATIONGATE_LLM_API_KEY") or os.environ.get("OPENAI_API_KEY")
            if not api_key:
                return AgentProbeResult(
                    task_id=task_spec.task_id,
                    agent_model=agent_model,
                    pass_fail="error",
                    execution_time=round(time.time() - start_time, 3),
                    attempts=0,
                    test_results="",
                    error_info="Live LLM agent probe unavailable: no API key configured.",
                    token_info={"token_source": "unavailable_no_api_key"},
                    token_info_estimated=False,
                    reproducibility_metadata={"runner_name": "llm", "live_llm": False},
                    runner_name="llm",
                )
            generated_code, llm_meta, llm_err = self._invoke_llm_solution(task_spec, api_key)
            if llm_err or not generated_code:
                return AgentProbeResult(
                    task_id=task_spec.task_id,
                    agent_model=agent_model,
                    pass_fail="error",
                    execution_time=round(time.time() - start_time, 3),
                    attempts=1,
                    test_results="",
                    error_info=f"Live LLM generation failed: {llm_err or 'empty response'}",
                    token_info={"token_source": "llm_error"},
                    token_info_estimated=False,
                    reproducibility_metadata={
                        "runner_name": "llm",
                        "live_llm": True,
                        "model_identity": llm_meta.get("model_identity"),
                    },
                    runner_name="llm",
                )
            candidate_solution = generated_code

        with tempfile.TemporaryDirectory(prefix="mutationgate_agent_") as tmpdir:
            tmp = Path(tmpdir)

            # Write the solution code
            solution_path = tmp / "solution.py"
            solution_path.write_text(candidate_solution, encoding="utf-8")

            # Write the test code
            test_path = tmp / "test_solution.py"
            test_path.write_text(test_code, encoding="utf-8")

            # Write the task spec for reference
            spec_path = tmp / "task_spec.json"
            spec_path.write_text(json.dumps({
                "task_id": task_spec.task_id,
                "title": task_spec.title,
                "problem_description": task_spec.problem_description,
                "expected_behavior": task_spec.expected_behavior,
                "requirements": task_spec.requirements,
                "acceptance_criteria": task_spec.acceptance_criteria,
                "files_likely_involved": task_spec.files_likely_involved,
                "task_type": task_spec.task_type,
                "complexity_estimate": task_spec.complexity_estimate
            }, indent=2), encoding="utf-8")

            attempts = 1
            res = run_sandboxed_command(
                [sys.executable, "-m", "pytest", "test_solution.py", "-v"],
                cwd=tmp,
                timeout=self.config.timeout_seconds,
                env=scrubbed_env(pythonpath=tmp),
                cpu_limit_s=self.config.timeout_seconds + 2,
            )
            test_output = res.stdout
            error_output = res.stderr
            if res.timed_out:
                pass_fail = "timeout"
                test_output = f"Execution timed out after {self.config.timeout_seconds}s"
            elif res.error is not None:
                pass_fail = "error"
            elif res.returncode == 0:
                pass_fail = "pass"
            else:
                pass_fail = "fail"

        usage = llm_meta.get("usage") or {}
        if runner_name == "llm" and usage:
            token_info_estimated = False
            prompt_tok = int(usage.get("prompt_tokens", 0))
            comp_tok = int(usage.get("completion_tokens", 0))
            total_tok = int(usage.get("total_tokens", prompt_tok + comp_tok))
            token_info = {
                "prompt_tokens": prompt_tok,
                "completion_tokens": comp_tok,
                "total_tokens": total_tok,
                "token_source": "llm_provider_usage",
                "telemetry_mode": "live_llm_agent_evaluation",
            }
        else:
            token_info_estimated = True
            code_size = len(candidate_solution) + len(test_code)
            estimated_input_tokens = max(1, code_size // 4)
            estimated_output_tokens = max(1, len(test_output) // 2)
            token_info = {
                "estimated_input_tokens": estimated_input_tokens,
                "estimated_output_tokens": estimated_output_tokens,
                "total_estimated_tokens": estimated_input_tokens + estimated_output_tokens,
                "token_source": "code_size_based_estimation",
                "telemetry_mode": (
                    "live_llm_agent_evaluation"
                    if runner_name == "llm"
                    else (
                        "naive_baseline_stub"
                        if runner_name == "naive_baseline"
                        else "reference_solution_sanity_check_not_live_llm"
                    )
                ),
            }

        reproducibility_metadata = {
            "run_id": f"agent_{self.run_count}_{int(start_time)}",
            "sandbox_dir": tmpdir,
            "agent_model": llm_meta.get("model_identity", agent_model.value),
            "timeout_seconds": self.config.timeout_seconds,
            "attempts": attempts,
            "runner_name": runner_name,
            "live_llm": runner_name == "llm",
            "candidate_solution_sha256": hashlib.sha256(candidate_solution.encode("utf-8")).hexdigest(),
        }

        execution_time = round(time.time() - start_time, 3)

        return AgentProbeResult(
            task_id=task_id,
            agent_model=agent_model,
            pass_fail=pass_fail,
            execution_time=execution_time,
            attempts=attempts,
            test_results=test_output,
            error_info=error_output,
            token_info=token_info,
            token_info_estimated=token_info_estimated,
            reproducibility_metadata=reproducibility_metadata,
            runner_name=runner_name,
        )


# CLI entry point
def main():
    import sys
    sys.path.insert(0, '.')

    from mutationgate.agent_probe import AgentProbe, AgentProbeConfig, AgentProbeResult

    if len(sys.argv) < 4:
        print("Usage: python -m mutationgate.agent_probe <solution_file> <test_file> <task_spec_json> [config]")
        sys.exit(1)

    solution_file = sys.argv[1]
    test_file = sys.argv[2]
    spec_file = sys.argv[3]

    # Load code
    with open(solution_file) as f:
        solution_code = f.read()
    with open(test_file) as f:
        test_code = f.read()
    with open(spec_file) as f:
        spec_data = json.load(f)

    # Build a minimal task spec
    from mutationgate.specification import TaskSpec
    # We'll use a simplified approach - create a task spec from the data
    from mutationgate.ingestion import RepositoryIngestor
    # Just create a basic spec

    config_dict = {}
    if len(sys.argv) > 4:
        config_dict = json.loads(sys.argv[4])

    config = AgentProbeConfig(
        agent_model=AgentModel(config_dict.get("agent_model", "claude-sonnet-4-5")),
        timeout_seconds=config_dict.get("timeout_seconds", 120),
        max_retries=config_dict.get("max_retries", 1)
    )

    probe = AgentProbe(config)

    # Create a minimal task spec object
    class MinimalSpec:
        def __init__(self, data):
            self.task_id = data.get("task_id", "unknown")
            self.title = data.get("title", "unnamed")
            self.problem_description = data.get("problem_description", "")
            self.expected_behavior = data.get("expected_behavior", "")
            self.requirements = data.get("requirements", [])
            self.acceptance_criteria = data.get("acceptance_criteria", [])
            self.files_likely_involved = data.get("files_likely_involved", [])
            self.task_type = data.get("task_type", "feature")
            self.complexity_estimate = data.get("complexity_estimate", "medium")

    spec = MinimalSpec(spec_data)

    # Run the probe
    result = probe.run(spec, solution_code, test_code)

    print(f"=== Agent Probe Result ===")
    print(f"Task ID: {result.task_id}")
    print(f"Agent model: {result.agent_model.value}")
    print(f"Pass/Fail: {result.pass_fail}")
    print(f"Execution time: {result.execution_time:.3f}s")
    print(f"Attempts: {result.attempts}")
    print(f"Test results: {result.test_results[:200] if result.test_results else 'None'}...")
    print(f"Error info: {result.error_info[:200] if result.error_info else 'None'}...")
    if result.token_info:
        print(f"Token info: {result.token_info}")
    print(f"Reproducibility metadata: {repr(result.reproducibility_metadata)}")


if __name__ == "__main__":
    main()