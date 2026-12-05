"""Experimental TypeScript LanguageAdapter for colinhacks/zod compatibility."""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from mutationgate.adapters.base import LanguageAdapter, SymbolIndex, TestRunResult
from mutationgate.mutation import MutationConfig, MutationResult
from mutationgate.profiles import RepoProfile
from mutationgate.sandbox import run_sandboxed_command, scrubbed_env


_TS_EXPORT_FN_RE = re.compile(r"^\s*export\s+(?:async\s+)?function\s+([A-Za-z_]\w*)\s*\(([^)]*)\)", re.MULTILINE)
_TS_EXPORT_CLASS_RE = re.compile(r"^\s*export\s+(?:abstract\s+)?class\s+([A-Za-z_]\w*)", re.MULTILINE)
_TS_EXPORT_CONST_RE = re.compile(r"^\s*export\s+const\s+([A-Za-z_]\w*)\s*=", re.MULTILINE)


class TypeScriptAdapter(LanguageAdapter):
    """Experimental TypeScript adapter (symbol indexing, vitest execution, bounded TS mutation)."""

    language = "typescript"

    @staticmethod
    def _is_ts_test(rel_path: str) -> bool:
        low = rel_path.lower()
        return low.endswith(".test.ts") or low.endswith(".spec.ts") or "/__tests__/" in low or low.startswith("tests/")

    def index_symbols(self, repo_path: Path, profile: RepoProfile) -> SymbolIndex:
        ts_files = [
            p for p in repo_path.rglob("*.ts")
            if ".git" not in p.parts and "node_modules" not in p.parts and not p.name.endswith(".d.ts")
        ]
        modules: List[str] = []
        test_files: List[str] = []
        functions: List[Dict[str, Any]] = []
        classes: List[Dict[str, Any]] = []

        for f in sorted(ts_files):
            rel = f.relative_to(repo_path).as_posix()
            is_test = self._is_ts_test(rel)
            if is_test:
                test_files.append(rel)
            else:
                modules.append(rel)
            src = f.read_text(encoding="utf-8", errors="ignore")
            for m in _TS_EXPORT_FN_RE.finditer(src):
                functions.append({
                    "name": m.group(1),
                    "file": rel,
                    "is_test": is_test,
                    "is_method": False,
                    "class_name": None,
                    "signature": f"function {m.group(1)}({m.group(2).strip()})",
                    "lineno": src[:m.start()].count("\n") + 1,
                })
            for m in _TS_EXPORT_CONST_RE.finditer(src):
                functions.append({
                    "name": m.group(1),
                    "file": rel,
                    "is_test": is_test,
                    "is_method": False,
                    "class_name": None,
                    "signature": f"export const {m.group(1)}",
                    "lineno": src[:m.start()].count("\n") + 1,
                })
            for m in _TS_EXPORT_CLASS_RE.finditer(src):
                classes.append({
                    "name": m.group(1),
                    "file": rel,
                    "lineno": src[:m.start()].count("\n") + 1,
                    "bases": [],
                    "methods": [],
                })

        return SymbolIndex(
            language="typescript",
            modules=modules,
            test_files=test_files,
            functions=functions,
            classes=classes,
        )

    def run_tests(
        self,
        work_repo: Path,
        test_targets: List[str],
        profile: RepoProfile,
        timeout: int = 60,
    ) -> TestRunResult:
        npx = shutil.which("npx")
        if not npx:
            return TestRunResult(
                status="unavailable",
                returncode=None,
                stdout="",
                stderr="Node.js / npx is not installed; TypeScript test execution unavailable.",
                execution_time=0.0,
            )
        if not (work_repo / "node_modules").exists():
            return TestRunResult(
                status="unavailable",
                returncode=None,
                stdout="",
                stderr="node_modules missing in TypeScript workspace; run offline-safe dependency setup or Harbor Docker.",
                execution_time=0.0,
            )
        env = scrubbed_env(extra_env={"CI": "true"})
        res = run_sandboxed_command(
            [npx, "vitest", "run", *test_targets],
            cwd=work_repo,
            timeout=timeout,
            env=env,
            cpu_limit_s=timeout + 5,
        )
        if res.timed_out:
            status = "timeout"
        elif res.error is not None:
            status = "error"
        elif res.returncode == 0:
            status = "pass"
        else:
            status = "fail"
        return TestRunResult(
            status=status,
            returncode=res.returncode,
            stdout=res.stdout,
            stderr=res.stderr,
            execution_time=res.execution_time,
        )

    @staticmethod
    def _mutate_ts_line(line: str) -> Optional[str]:
        for pat, rep in (
            (r"===", "!=="),
            (r"!==", "==="),
            (r"&&", "||"),
            (r"\|\|", "&&"),
            (r"\breturn\s+true\b", "return false"),
            (r"\breturn\s+false\b", "return true"),
            (r"\s+\+\s+", " - "),
            (r"\s+-\s+", " + "),
        ):
            if re.search(pat, line):
                mutated = re.sub(pat, rep, line, count=1)
                if mutated != line:
                    return mutated
        return None

    def mutate_patch(
        self,
        work_repo: Path,
        git_patch: str,
        feature_test_paths: List[str],
        profile: RepoProfile,
        config: Optional[MutationConfig] = None,
    ) -> MutationResult:
        cfg = config or MutationConfig(max_mutants=12, timeout_per_mutant=15, seed=42)
        t0 = time.time()
        added_by_file: Dict[str, Set[str]] = {}
        cur_file: Optional[str] = None
        for ln in git_patch.splitlines():
            if ln.startswith("+++ b/"):
                cur_file = ln[6:].strip()
                added_by_file.setdefault(cur_file, set())
            elif ln.startswith("+") and not ln.startswith("+++") and cur_file:
                s = ln[1:].strip()
                if s and not s.startswith("//"):
                    added_by_file[cur_file].add(s)

        generated = executed = killed = surviving = 0
        records: List[Dict[str, Any]] = []
        errors: List[str] = []

        for rel, added in added_by_file.items():
            if not rel.endswith(".ts"):
                continue
            target = work_repo / rel
            if not target.exists():
                continue
            orig = target.read_text(encoding="utf-8")
            lines = orig.split("\n")
            for idx, line in enumerate(lines):
                if executed >= cfg.max_mutants:
                    break
                if line.strip() not in added:
                    continue
                new_line = self._mutate_ts_line(line)
                if not new_line:
                    continue
                mut_lines = lines.copy()
                mut_lines[idx] = new_line
                generated += 1
                executed += 1
                target.write_text("\n".join(mut_lines), encoding="utf-8")
                tr = self.run_tests(work_repo, feature_test_paths, profile, timeout=cfg.timeout_per_mutant)
                target.write_text(orig, encoding="utf-8")
                if tr.status == "unavailable":
                    errors.append(tr.stderr)
                    break
                if tr.status in ("fail", "timeout"):
                    killed += 1
                    st = "killed" if tr.status == "fail" else "timed_out"
                else:
                    surviving += 1
                    st = "survived"
                records.append({"mutant_id": generated, "file": rel, "line": idx + 1, "status": st})

        score = round(killed / executed, 3) if executed > 0 else 0.0
        return MutationResult(
            mutants_generated=generated,
            mutants_executed=executed,
            mutants_killed=killed,
            mutants_surviving=surviving,
            mutation_score=score,
            execution_time=round(time.time() - t0, 3),
            errors=errors,
            mutant_records=records,
        )
