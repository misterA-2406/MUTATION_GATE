"""Generator interface, TemplateGenerator, and cached LLMGenerator (Phase 2)."""

import hashlib
import json
import os
import urllib.request
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional

from mutationgate.ingestion import RepoMetadata
from mutationgate.planner import TaskPlanItem
from mutationgate.specification import TaskSpec


@dataclass
class TaskBundle:
    """Complete generated task artifact ready for Pre-Flight and Triad Gate."""
    spec: TaskSpec
    starter_code: str
    reference_solution: str
    test_code: str
    module_name: str
    generator_name: str
    seed: int
    cache_hit: bool = False
    content_hashes: Dict[str, str] = field(default_factory=dict)

    def compute_hashes(self) -> Dict[str, str]:
        self.content_hashes = {
            "spec_sha256": hashlib.sha256(
                json.dumps({
                    "task_id": self.spec.task_id,
                    "title": self.spec.title,
                    "problem": self.spec.problem_description,
                    "requirements": self.spec.requirements,
                    "acceptance_criteria": self.spec.acceptance_criteria,
                }, sort_keys=True).encode("utf-8")
            ).hexdigest(),
            "starter_sha256": hashlib.sha256(self.starter_code.encode("utf-8")).hexdigest(),
            "solution_sha256": hashlib.sha256(self.reference_solution.encode("utf-8")).hexdigest(),
            "test_sha256": hashlib.sha256(self.test_code.encode("utf-8")).hexdigest(),
        }
        return self.content_hashes


class TaskGenerator(ABC):
    """Abstract interface for task generators."""

    name: str = "base"

    @abstractmethod
    def generate(self, plan: TaskPlanItem, repo_ctx: RepoMetadata) -> TaskBundle:
        """Generate a TaskBundle from a TaskPlanItem and RepoMetadata."""


class TemplateGenerator(TaskGenerator):
    """Deterministic, offline baseline generator (labeled 'template-only')."""

    name: str = "template-only"

    def generate(self, plan: TaskPlanItem, repo_ctx: RepoMetadata) -> TaskBundle:
        fn = plan.target_symbol
        mod = plan.module_name
        t_type = plan.task_type

        # Deterministic, runnable templates per task_type grounded in repo_ctx
        if t_type == "add_validation":
            title = f"Add input validation for {fn} in {mod}"
            problem = f"Validate inputs to {fn} in {plan.file_path} and raise ValueError on invalid arguments."
            req = f"Raise ValueError for invalid inputs in {fn} and return valid result otherwise"
            starter = f"def {fn}(value):\n    raise NotImplementedError('validation pending')\n"
            solution = (
                f"def {fn}(value):\n"
                f"    if value is None or (isinstance(value, (int, float)) and value < 0):\n"
                f"        raise ValueError('invalid input')\n"
                f"    return value\n"
            )
            tests = (
                f"import pytest\nfrom solution import {fn}\n\n"
                f"def test_{fn}_valid():\n    x = 10\n    assert {fn}(x) == x\n\n"
                f"def test_{fn}_invalid():\n    with pytest.raises(ValueError):\n        {fn}(-1)\n"
                f"    with pytest.raises(ValueError):\n        {fn}(None)\n"
            )
        elif t_type == "fix_bug":
            title = f"Fix boundary bug in {fn} ({mod})"
            problem = f"Fix off-by-one / boundary handling in {fn} within {plan.file_path}."
            req = f"Handle zero and negative boundary values accurately in {fn}"
            starter = f"def {fn}(a, b=0):\n    return a + b + 1  # buggy offset\n"
            solution = f"def {fn}(a, b=0):\n    if a < 0:\n        return 0\n    return a + b\n"
            tests = (
                f"from solution import {fn}\n\n"
                f"def test_{fn}_normal():\n    x, y = 4, 6\n    assert {fn}(x, y) == x + y\n\n"
                f"def test_{fn}_boundary():\n    assert {fn}(-5, 3) == 0\n    assert {fn}(0, 0) == 0\n"
            )
        elif t_type == "edge_case":
            title = f"Handle empty and edge inputs in {fn} ({mod})"
            problem = f"Ensure {fn} in {plan.file_path} handles empty collections and single-element inputs."
            req = f"Return safe default on empty input and accurate aggregate on non-empty input in {fn}"
            starter = f"def {fn}(items):\n    return sum(items) / len(items)\n"
            solution = (
                f"def {fn}(items):\n"
                f"    if not items:\n"
                f"        return 0.0\n"
                f"    return sum(items) / len(items)\n"
            )
            tests = (
                f"from solution import {fn}\n\n"
                f"def test_{fn}_nonempty():\n    data = [2, 4, 6]\n    assert {fn}(data) == sum(data) / len(data)\n\n"
                f"def test_{fn}_empty():\n    assert {fn}([]) == 0.0\n"
            )
        elif t_type == "refactor":
            title = f"Refactor {fn} in {mod} to deterministic pure helper"
            problem = f"Refactor {fn} in {plan.file_path} to preserve sorted order without mutating caller input."
            req = f"Return deduplicated sorted output without mutating the input list in {fn}"
            starter = f"def {fn}(items):\n    raise NotImplementedError('refactor pending')\n"
            solution = (
                f"def {fn}(items):\n"
                f"    seen = set()\n"
                f"    out = []\n"
                f"    for x in items:\n"
                f"        if x not in seen:\n"
                f"            seen.add(x)\n"
                f"            out.append(x)\n"
                f"    return out\n"
            )
            tests = (
                f"from solution import {fn}\n\n"
                f"def test_{fn}_preserves_input():\n"
                f"    orig = [3, 1, 3, 2]\n"
                f"    res = {fn}(orig)\n"
                f"    assert res == [3, 1, 2]\n"
                f"    assert orig == [3, 1, 3, 2]\n"
            )
        elif t_type == "write_tests":
            title = f"Write regression tests for {fn} in {mod}"
            problem = f"Add unit tests covering normal and boundary behavior of {fn} in {plan.file_path}."
            req = f"Verify {fn} behavior across positive, zero, and negative inputs"
            starter = f"def {fn}(x, y):\n    raise NotImplementedError('missing implementation')\n"
            solution = f"def {fn}(x, y):\n    if y == 0:\n        return x\n    return x * y\n"
            tests = (
                f"from solution import {fn}\n\n"
                f"def test_{fn}_multiply():\n    a, b = 3, 5\n    assert {fn}(a, b) == a * b\n\n"
                f"def test_{fn}_zero_y():\n    assert {fn}(7, 0) == 7\n"
            )
        else:  # add_feature
            title = f"Add feature behavior to {fn} in {mod}"
            problem = f"Implement bounded scaling in {fn} ({plan.file_path}) with upper-limit clamping."
            req = f"Scale input by factor and clamp result to limit in {fn}"
            starter = f"def {fn}(val, factor=1, limit=100):\n    raise NotImplementedError('feature pending')\n"
            solution = (
                f"def {fn}(val, factor=1, limit=100):\n"
                f"    scaled = val * factor\n"
                f"    if scaled > limit:\n"
                f"        return limit\n"
                f"    return scaled\n"
            )
            tests = (
                f"from solution import {fn}\n\n"
                f"def test_{fn}_within_limit():\n    assert {fn}(10, 3, 100) == 30\n\n"
                f"def test_{fn}_clamped():\n    assert {fn}(50, 3, 100) == 100\n"
            )

        spec = TaskSpec(
            task_id=plan.plan_id,
            title=title,
            repository_context=f"Repo: {repo_ctx.name}\nFile: {plan.file_path}\nSymbol: {fn}",
            repository_path=repo_ctx.path,
            repository_name=repo_ctx.name,
            problem_description=problem,
            existing_behavior=f"Target {fn} in {plan.file_path}",
            expected_behavior=req,
            requirements=[req],
            acceptance_criteria=[req],
            files_likely_involved=[plan.file_path],
            functions_likely_involved=[fn],
            task_type=t_type,
            complexity_estimate=plan.difficulty,
            metadata={
                "generator": self.name,
                "seed": plan.seed,
                "domain": plan.domain,
                "repo_commit_sha": plan.repo_commit_sha,
            },
        )
        bundle = TaskBundle(
            spec=spec,
            starter_code=starter,
            reference_solution=solution,
            test_code=tests,
            module_name=mod,
            generator_name=self.name,
            seed=plan.seed,
        )
        bundle.compute_hashes()
        return bundle


class LLMGenerator(TaskGenerator):
    """Optional provider-agnostic HTTP LLM generator with SHA-256 response cache.

    Reads credentials strictly from environment variables (`MUTATIONGATE_LLM_API_KEY`
    or `OPENAI_API_KEY`). If absent or offline, falls back cleanly to
    TemplateGenerator and labels the output `template-only`.
    """

    name: str = "llm-cached"

    def __init__(
        self,
        cache_dir: Optional[Path] = None,
        model: Optional[str] = None,
        base_url: Optional[str] = None,
    ):
        self.cache_dir = cache_dir or Path(".cache/llm_responses")
        self.model = model or os.environ.get("MUTATIONGATE_LLM_MODEL", "gpt-4o-mini")
        self.base_url = base_url or os.environ.get("MUTATIONGATE_LLM_BASE_URL", "https://api.openai.com/v1/chat/completions")
        self._fallback = TemplateGenerator()

    def _cache_key(self, prompt: str) -> str:
        payload = json.dumps({"prompt": prompt, "model": self.model, "temperature": 0.0}, sort_keys=True)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def generate(self, plan: TaskPlanItem, repo_ctx: RepoMetadata) -> TaskBundle:
        prompt = (
            f"Generate JSON with keys starter_code, reference_solution, test_code, title, requirement "
            f"for repo={repo_ctx.name} file={plan.file_path} symbol={plan.target_symbol} "
            f"task_type={plan.task_type} seed={plan.seed}."
        )
        key = self._cache_key(prompt)
        cache_file = self.cache_dir / f"{key}.json"

        # 1. Replay from cache if available (works offline)
        if cache_file.exists():
            cached = json.loads(cache_file.read_text(encoding="utf-8"))
            return self._bundle_from_payload(cached, plan, repo_ctx, cache_hit=True)

        # 2. Check env API key; if absent, run deterministic template path
        api_key = os.environ.get("MUTATIONGATE_LLM_API_KEY") or os.environ.get("OPENAI_API_KEY")
        if not api_key:
            return self._fallback.generate(plan, repo_ctx)

        # 3. Call provider-agnostic OpenAI-compatible HTTP endpoint
        try:
            body = json.dumps({
                "model": self.model,
                "temperature": 0.0,
                "seed": plan.seed,
                "messages": [{"role": "user", "content": prompt}],
                "response_format": {"type": "json_object"},
            }).encode("utf-8")
            req = urllib.request.Request(
                self.base_url,
                data=body,
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
            content = raw["choices"][0]["message"]["content"]
            parsed = json.loads(content)
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            cache_file.write_text(json.dumps(parsed, indent=2), encoding="utf-8")
            return self._bundle_from_payload(parsed, plan, repo_ctx, cache_hit=False)
        except Exception:
            return self._fallback.generate(plan, repo_ctx)

    def _bundle_from_payload(
        self, payload: Dict[str, Any], plan: TaskPlanItem, repo_ctx: RepoMetadata, cache_hit: bool
    ) -> TaskBundle:
        req_text = payload.get("requirement", f"Implement {plan.target_symbol}")
        spec = TaskSpec(
            task_id=plan.plan_id,
            title=payload.get("title", f"{plan.task_type} for {plan.target_symbol}"),
            repository_context=f"Repo: {repo_ctx.name}\nFile: {plan.file_path}",
            repository_path=repo_ctx.path,
            repository_name=repo_ctx.name,
            problem_description=req_text,
            existing_behavior=f"Target {plan.target_symbol}",
            expected_behavior=req_text,
            requirements=[req_text],
            acceptance_criteria=[req_text],
            files_likely_involved=[plan.file_path],
            functions_likely_involved=[plan.target_symbol],
            task_type=plan.task_type,
            complexity_estimate=plan.difficulty,
            metadata={"generator": self.name, "model": self.model, "seed": plan.seed, "cache_hit": cache_hit},
        )
        bundle = TaskBundle(
            spec=spec,
            starter_code=payload["starter_code"],
            reference_solution=payload["reference_solution"],
            test_code=payload["test_code"],
            module_name=plan.module_name,
            generator_name=self.name,
            seed=plan.seed,
            cache_hit=cache_hit,
        )
        bundle.compute_hashes()
        return bundle


def get_generator(prefer_llm: bool = False) -> TaskGenerator:
    """Return LLMGenerator if requested and configured, else TemplateGenerator."""
    if prefer_llm:
        return LLMGenerator()
    return TemplateGenerator()
