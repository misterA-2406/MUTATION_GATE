"""AST-grounded repository task synthesis for general GitHub repositories (Phase 3).

Preserves RepoTaskFactory (Click Track 1) untouched while providing a
profile-driven generator for fastapi/fastapi, pydantic/pydantic, and
experimental colinhacks/zod repositories.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

from mutationgate.adapters import get_adapter
from mutationgate.generators.repo_factory import RepoPreflightReport, RepoTaskFactory, RepoTaskPackage
from mutationgate.ingestion import RepoMetadata
from mutationgate.planner import TaskPlanItem
from mutationgate.profiles import RepoProfile, detect_repo_profile
from mutationgate.specification import TaskSpec


class RepoGroundedGenerator:
    """Generates and pre-flight-validates tasks for general GitHub repositories via LLM + AST context."""

    def __init__(self, test_timeout: int = 60):
        self.test_timeout = test_timeout

    def _synthesize_via_llm(self, plan: TaskPlanItem, repo_meta: RepoMetadata, profile: RepoProfile, api_key: str) -> Dict[str, Any]:
        base_url = os.environ.get("MUTATIONGATE_LLM_BASE_URL", "https://api.openai.com/v1/chat/completions")
        model = os.environ.get("MUTATIONGATE_LLM_MODEL", "gpt-4o-mini")
        src_path = Path(repo_meta.path) / plan.file_path
        src_excerpt = src_path.read_text(encoding="utf-8", errors="ignore")[:4000] if src_path.exists() else ""
        prompt = (
            "Generate a backward-compatible feature task as JSON with keys: "
            "title, instruction_md, git_patch, feature_test_filename, feature_test_code, "
            "regression_tests (list), changed_files (list), novel_symbols (list), requirements (list).\n"
            f"Repository: {profile.repo_id} ({profile.language})\n"
            f"Target File: {plan.file_path}\nTarget Symbol: {plan.target_symbol}\n"
            f"Existing Test Files: {json.dumps(repo_meta.test_files[:5])}\n"
            f"Source Excerpt:\n{src_excerpt}\n"
        )
        body = json.dumps({
            "model": model,
            "temperature": 0.0,
            "messages": [{"role": "user", "content": prompt}],
            "response_format": {"type": "json_object"},
        }).encode("utf-8")
        req = urllib.request.Request(
            base_url,
            data=body,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
        return json.loads(raw["choices"][0]["message"]["content"])

    def generate_task(
        self,
        plan: TaskPlanItem,
        repo_meta: RepoMetadata,
        profile: Optional[RepoProfile] = None,
        synthesized_payload: Optional[Dict[str, Any]] = None,
    ) -> RepoTaskPackage:
        """Synthesize and verify a repo-grounded task in an isolated copy using LanguageAdapter."""
        prof = profile or detect_repo_profile(Path(repo_meta.path), repo_meta.approved_repo_id)
        if not repo_meta.commit_sha or not re.fullmatch(r"[0-9a-f]{40}", repo_meta.commit_sha):
            raise ValueError(f"Repository must have a valid 40-char commit_sha (got {repo_meta.commit_sha!r}).")

        if synthesized_payload is None:
            api_key = os.environ.get("MUTATIONGATE_LLM_API_KEY") or os.environ.get("OPENAI_API_KEY")
            if not api_key:
                raise RuntimeError(
                    "General repository task synthesis requires MUTATIONGATE_LLM_API_KEY or OPENAI_API_KEY "
                    "(will not fabricate tasks offline)."
                )
            payload = self._synthesize_via_llm(plan, repo_meta, prof, api_key)
        else:
            payload = synthesized_payload

        git_patch = payload["git_patch"]
        instruction_md = payload["instruction_md"]
        feat_name = payload["feature_test_filename"]
        feat_code = payload["feature_test_code"]
        regression_tests: List[str] = list(payload.get("regression_tests") or repo_meta.test_files[:2])
        changed_files: List[str] = list(payload.get("changed_files") or [plan.file_path])
        novel_symbols: List[str] = list(payload.get("novel_symbols") or [])

        adapter = get_adapter(prof)
        repo_src = Path(repo_meta.path).resolve()
        novelty_ok, novelty_hits = RepoTaskFactory.check_upstream_novelty(repo_src, novel_symbols)
        leak_ok = RepoTaskFactory.check_instruction_leak(instruction_md, git_patch, feat_code)

        with tempfile.TemporaryDirectory(prefix="mg_gen_work_") as tmpdir:
            work_repo = Path(tmpdir) / "repo"
            shutil.copytree(
                repo_src,
                work_repo,
                ignore=shutil.ignore_patterns(".pytest_cache", "__pycache__", "*.pyc"),
            )
            patch_file = Path(tmpdir) / "fix.patch"
            patch_file.write_text(git_patch, encoding="utf-8", newline="\n")
            apply_check = subprocess.run(
                ["git", "-C", str(work_repo), "apply", "--check", str(patch_file)],
                capture_output=True, text=True, timeout=15,
            )
            patch_applies_ok = apply_check.returncode == 0

            test_rel = f"{prof.test_root}/{feat_name}" if prof.test_root != "." else feat_name
            feat_path = work_repo / test_rel
            feat_path.parent.mkdir(parents=True, exist_ok=True)
            feat_path.write_text(feat_code, encoding="utf-8", newline="\n")

            pre_feat = adapter.run_tests(work_repo, [test_rel], prof, timeout=self.test_timeout)
            untouched_feature_fails = pre_feat.status == "fail"

            pre_reg = adapter.run_tests(work_repo, regression_tests, prof, timeout=self.test_timeout) if regression_tests else None
            untouched_regression_passes = True if pre_reg is None else (pre_reg.status == "pass")

            if patch_applies_ok:
                subprocess.run(
                    ["git", "-C", str(work_repo), "apply", str(patch_file)],
                    capture_output=True, text=True, check=True, timeout=15,
                )
            post_feat = adapter.run_tests(work_repo, [test_rel], prof, timeout=self.test_timeout)
            patched_feature_passes = post_feat.status == "pass"

            post_reg = adapter.run_tests(work_repo, regression_tests, prof, timeout=self.test_timeout) if regression_tests else None
            patched_regression_passes = True if post_reg is None else (post_reg.status == "pass")

        errors: List[str] = []
        if not novelty_ok:
            errors.append(f"Novelty failed: {'; '.join(novelty_hits)}")
        if not patch_applies_ok:
            errors.append("git apply --check failed")
        if not untouched_feature_fails:
            errors.append(f"Untouched feature tests did not fail (status={pre_feat.status})")
        if not untouched_regression_passes:
            errors.append("Untouched regression tests failed")
        if not patched_feature_passes:
            errors.append(f"Patched feature tests failed (status={post_feat.status})")
        if not patched_regression_passes:
            errors.append("Patched regression tests failed")
        if not leak_ok:
            errors.append("Instruction leaked patch or test code")

        preflight = RepoPreflightReport(
            novelty_ok=novelty_ok,
            patch_applies_ok=patch_applies_ok,
            untouched_feature_fails=untouched_feature_fails,
            untouched_regression_passes=untouched_regression_passes,
            patched_feature_passes=patched_feature_passes,
            patched_regression_passes=patched_regression_passes,
            leak_check_ok=leak_ok,
            passed=len(errors) == 0,
            errors=errors,
        )

        spec = TaskSpec(
            task_id=plan.plan_id,
            title=payload.get("title", plan.behavioral_requirement),
            repository_context=f"Repo: {prof.repo_id}\nBase Commit: {repo_meta.commit_sha}",
            repository_path=repo_meta.path,
            repository_name=repo_meta.name,
            problem_description=instruction_md,
            existing_behavior="",
            expected_behavior=plan.behavioral_requirement,
            requirements=list(payload.get("requirements") or plan.acceptance_criteria),
            acceptance_criteria=plan.acceptance_criteria,
            files_likely_involved=changed_files,
            functions_likely_involved=[plan.target_symbol],
            task_type=plan.task_type,
            complexity_estimate=plan.difficulty,
        )
        pkg = RepoTaskPackage(
            task_id=plan.plan_id,
            spec=spec,
            instruction_md=instruction_md,
            git_patch=git_patch,
            feature_test_filename=feat_name,
            feature_test_code=feat_code,
            regression_tests=regression_tests,
            changed_files=changed_files,
            base_commit=repo_meta.commit_sha,
            approved_repo_id=prof.repo_id,
            preflight=preflight,
            generation_metadata={"general_mode": True, "language": prof.language},
        )
        pkg.compute_hashes()
        return pkg
