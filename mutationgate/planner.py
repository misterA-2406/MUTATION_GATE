"""Deterministic Task Planner for MutationGate (Phase 2).

Selects (target_symbol, task_type, seed) tuples from an ingested RepoMetadata,
ranked by test gap and complexity, with a diversity constraint (no duplicate
target_symbol + task_type).
"""

import random
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from mutationgate.ingestion import RepoMetadata


TASK_TYPES: Tuple[str, ...] = (
    "add_feature",
    "fix_bug",
    "add_validation",
    "edge_case",
    "refactor",
    "write_tests",
)

TRACK1_FEATURE_TYPES: Tuple[str, ...] = (
    "new_param_type",
    "cli_option_rule",
    "context_lifecycle",
    "help_introspection",
    "group_hook",
)

PROHIBITED_TRACK1_TYPES: Set[str] = {"fix_bug", "write_tests"}


@dataclass
class TaskPlanItem:
    """A single planned task unit produced by TaskPlanner."""
    plan_id: str
    target_symbol: str
    file_path: str
    module_name: str
    task_type: str
    seed: int
    domain: str
    difficulty: str
    has_test_gap: bool
    priority_score: float
    repo_name: str
    repo_path: str
    repo_commit_sha: Optional[str] = None
    subsystem: str = ""
    public_interface: str = ""
    behavioral_requirement: str = ""
    user_problem: str = ""
    acceptance_criteria: List[str] = field(default_factory=list)
    test_strategy: str = ""
    differentiation_reason: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


class TaskPlanner:
    """Deterministic, diversity-aware planner over ingested repository symbols."""

    def __init__(self, seed: int = 42):
        self.seed = seed

    def plan(
        self,
        repo_meta: RepoMetadata,
        max_tasks: int = 10,
        allowed_types: Optional[List[str]] = None,
        track1_mode: bool = False,
    ) -> List[TaskPlanItem]:
        """Plan up to max_tasks diverse (target_symbol, task_type, seed) items.

        When track1_mode=True, bug-fix and standalone test-writing types are
        excluded and only feature-development / behaviour-change tasks are emitted.
        """
        if track1_mode:
            return self.plan_track1_features(repo_meta, max_tasks=max_tasks)

        rng = random.Random(self.seed)
        types = tuple(t for t in (allowed_types or TASK_TYPES) if t in TASK_TYPES) or TASK_TYPES

        tested_stems: Set[str] = set()
        for tf in repo_meta.test_files:
            stem = Path(tf).stem
            if stem.startswith("test_"):
                tested_stems.add(stem[5:])
            elif stem.endswith("_test"):
                tested_stems.add(stem[:-5])

        # Gather non-test functions as candidate targets
        candidates = [f for f in repo_meta.functions if not f.get("is_test")]
        if not candidates:
            # Fallback to module-level targets if no public functions found
            candidates = [
                {"name": Path(m).stem, "file": m, "is_test": False, "is_method": False}
                for m in repo_meta.modules
            ]

        scored: List[Tuple[float, Dict[str, Any], bool]] = []
        for fn in candidates:
            file_rel = fn["file"]
            stem = Path(file_rel).stem
            has_gap = stem not in tested_stems
            score = (2.0 if has_gap else 0.5) + (0.3 if not fn.get("is_method") else 0.1)
            scored.append((score, fn, has_gap))

        # Sort deterministically by (-score, file, name) then apply seeded jitter for tie-breaking
        scored.sort(key=lambda x: (-x[0], x[1]["file"], x[1]["name"]))

        plans: List[TaskPlanItem] = []
        seen_pairs: Set[Tuple[str, str]] = set()
        type_offset = rng.randrange(len(types))

        idx = 0
        # Round-robin across targets and task_types to maximize diversity
        while len(plans) < max_tasks and idx < max_tasks * 4 and scored:
            score, fn, has_gap = scored[idx % len(scored)]
            t_type = types[(idx + type_offset) % len(types)]
            pair = (f"{fn['file']}::{fn['name']}", t_type)
            idx += 1
            if pair in seen_pairs:
                continue
            seen_pairs.add(pair)

            task_seed = self.seed + len(plans) * 101
            stem = Path(fn["file"]).stem
            diff = "easy" if t_type in ("write_tests", "add_validation") else ("medium" if t_type in ("edge_case", "fix_bug") else "hard")
            plans.append(
                TaskPlanItem(
                    plan_id=f"plan_{stem}_{fn['name']}_{t_type}_{task_seed}",
                    target_symbol=fn["name"],
                    file_path=fn["file"],
                    module_name=stem,
                    task_type=t_type,
                    seed=task_seed,
                    domain=self._infer_domain(stem, fn["name"]),
                    difficulty=diff,
                    has_test_gap=has_gap,
                    priority_score=round(score, 3),
                    repo_name=repo_meta.name,
                    repo_path=repo_meta.path,
                    repo_commit_sha=getattr(repo_meta, "commit_sha", None),
                )
            )

        return plans

    def plan_general_features(
        self,
        repo_meta: RepoMetadata,
        max_tasks: int = 5,
    ) -> List[TaskPlanItem]:
        """Plan AST-grounded feature/validation tasks for general GitHub repositories without Click blueprints."""
        non_test_funcs = [f for f in repo_meta.functions if not f.get("is_test")]
        if not non_test_funcs:
            raise ValueError("Cannot plan general tasks: no non-test public functions/symbols indexed.")

        tested_stems: Set[str] = set()
        for tf in repo_meta.test_files:
            stem = Path(tf).stem
            if stem.startswith("test_"):
                tested_stems.add(stem[5:])
            elif stem.endswith("_test") or stem.endswith(".test") or stem.endswith(".spec"):
                tested_stems.add(re.sub(r"(_test|\.test|\.spec)$", "", stem))

        # Prefer symbols in modules that have existing regression tests
        ranked = sorted(
            non_test_funcs,
            key=lambda fn: (
                0 if Path(fn["file"]).stem in tested_stems else 1,
                fn["file"],
                fn["name"],
            ),
        )

        plans: List[TaskPlanItem] = []
        seen_files: Set[str] = set()
        feature_kinds = ("add_feature", "add_validation", "edge_case")
        for idx, fn in enumerate(ranked):
            if len(plans) >= max_tasks:
                break
            if fn["file"] in seen_files and len(ranked) > max_tasks:
                continue
            seen_files.add(fn["file"])
            stem = Path(fn["file"]).stem
            t_type = feature_kinds[idx % len(feature_kinds)]
            task_seed = self.seed + idx * 101
            has_reg = stem in tested_stems
            plans.append(
                TaskPlanItem(
                    plan_id=f"gen_{repo_meta.name}_{stem}_{fn['name']}_{task_seed}",
                    target_symbol=fn["name"],
                    file_path=fn["file"],
                    module_name=stem,
                    task_type=t_type,
                    seed=task_seed,
                    domain=self._infer_domain(stem, fn["name"]),
                    difficulty="medium",
                    has_test_gap=not has_reg,
                    priority_score=1.0 if has_reg else 0.6,
                    repo_name=repo_meta.name,
                    repo_path=repo_meta.path,
                    repo_commit_sha=getattr(repo_meta, "commit_sha", None),
                    subsystem=stem,
                    public_interface=f"{stem}.{fn['name']}",
                    behavioral_requirement=f"Extend {fn['name']} in {fn['file']} with a backward-compatible {t_type} capability.",
                    user_problem=f"Users of {repo_meta.name} need enhanced {t_type} behavior on {fn['name']}.",
                    acceptance_criteria=[
                        f"Add {t_type} behavior to {fn['name']} in {fn['file']}",
                        "Preserve all existing regression tests",
                    ],
                    test_strategy=f"Run new feature tests and existing {repo_meta.language} regression suite.",
                    differentiation_reason=f"Targets distinct module {fn['file']} and symbol {fn['name']}.",
                    metadata={"general_mode": True, "language": repo_meta.language},
                )
            )
        return plans

    @staticmethod
    def _token_jaccard(a: str, b: str) -> float:
        ta = set(re.findall(r"[a-z0-9_]+", a.lower()))
        tb = set(re.findall(r"[a-z0-9_]+", b.lower()))
        if not ta or not tb:
            return 0.0
        return len(ta & tb) / len(ta | tb)

    def plan_track1_features(
        self,
        repo_meta: RepoMetadata,
        max_tasks: int = 5,
    ) -> List[TaskPlanItem]:
        """Plan distinct Track 1 feature-development tasks grounded in AST-indexed modules.

        Excludes bug-fix tasks and rejects reworded or duplicate-subsystem plans.
        """
        non_test_funcs = [f for f in repo_meta.functions if not f.get("is_test")]
        if not non_test_funcs:
            raise ValueError("Cannot plan Track 1 feature tasks: no non-test functions/methods indexed.")

        # Curated behavioural blueprints mapped to AST-verified subsystems when present
        blueprints: List[Dict[str, Any]] = [
            {
                "task_type": "new_param_type",
                "preferred_file_hint": "types.py",
                "preferred_symbol": "ParamType",
                "subsystem": "parameter_type_system",
                "public_interface": "click.ByteSize / ByteSizeParamType",
                "behavioral_requirement": "Parse human-readable byte-size strings (SI KB/MB/GB and IEC KiB/MiB/GiB) into integer byte counts and raise BadParameter on invalid or negative values.",
                "user_problem": "CLI authors lack a built-in ParamType for human-readable memory/storage size flags.",
                "acceptance_criteria": [
                    "Convert valid SI and IEC unit strings (case-insensitive) to exact int bytes",
                    "Pass through non-negative int values unchanged and reject bool/negative/invalid units via self.fail()",
                    "Expose ByteSize in click.__init__ and set ParamType.name = 'bytesize'",
                ],
                "test_strategy": "Test ParamType.convert() directly and via @click.option(..., type=click.ByteSize()) with CliRunner.",
                "differentiation_reason": "Extends the ParamType conversion and type-system subsystem (types.py) with new unit-parsing semantics.",
                "difficulty": "medium",
            },
            {
                "task_type": "cli_option_rule",
                "preferred_file_hint": "core.py",
                "preferred_symbol": "Option",
                "subsystem": "argument_parsing_validation",
                "public_interface": "click.Option(conflicts_with=...)",
                "behavioral_requirement": "Support mutually exclusive option declarations on Option via conflicts_with and raise UsageError when two conflicting non-default options are supplied together.",
                "user_problem": "Developers must manually check incompatible flags inside command bodies.",
                "acceptance_criteria": [
                    "Allow one option in a conflict pair while leaving defaults non-conflicting",
                    "Raise UsageError naming both conflicting options when both are explicitly provided",
                ],
                "test_strategy": "Invoke CliRunner with single, paired, and default-only option combinations.",
                "differentiation_reason": "Modifies cross-option parse-time validation rules in core.py (distinct from type conversion).",
                "difficulty": "medium",
            },
            {
                "task_type": "group_hook",
                "preferred_file_hint": "core.py",
                "preferred_symbol": "Group",
                "subsystem": "command_dispatch_lifecycle",
                "public_interface": "Group.pre_invoke()",
                "behavioral_requirement": "Add a @group.pre_invoke() decorator hook executed before subcommand invocation with (ctx, cmd_name, params), aborting subcommand execution if it raises Abort or ClickException.",
                "user_problem": "Group.result_callback runs only after execution; pre-execution policy/audit hooks are missing.",
                "acceptance_criteria": [
                    "Run pre_invoke hook before subcommand callback and before result_callback",
                    "Aborting inside pre_invoke prevents subcommand side effects",
                ],
                "test_strategy": "Test nested Group + subcommand execution order and abort propagation via CliRunner.",
                "differentiation_reason": "Extends Group dispatch lifecycle in core.py before subcommand execution.",
                "difficulty": "medium",
            },
            {
                "task_type": "help_introspection",
                "preferred_file_hint": "decorators.py",
                "preferred_symbol": "help_option",
                "subsystem": "cli_help_serialization",
                "public_interface": "click.help_json_option",
                "behavioral_requirement": "Provide a built-in help_json_option decorator outputting structured JSON command/option metadata from ctx.to_info_dict() without executing the command callback.",
                "user_problem": "Automation and AI tools cannot reliably parse human-formatted terminal --help text.",
                "acceptance_criteria": [
                    "Emit valid JSON containing command name, params, and subcommands with exit code 0",
                    "Do not invoke the command callback when JSON help is requested",
                ],
                "test_strategy": "Invoke CliRunner with JSON help trigger, parse stdout with json.loads(), and verify callback non-execution.",
                "differentiation_reason": "Extends CLI formatting/introspection output rather than parsing, types, or dispatch hooks.",
                "difficulty": "medium",
            },
            {
                "task_type": "context_lifecycle",
                "preferred_file_hint": "core.py",
                "preferred_symbol": "Context",
                "subsystem": "context_configuration_precedence",
                "public_interface": "Context(default_map_file=...)",
                "behavioral_requirement": "Load structured JSON/TOML configuration files into Context.default_map while preserving CLI > envvar > config > default precedence.",
                "user_problem": "Users must manually load and merge nested config files into default_map before invoking Click.",
                "acceptance_criteria": [
                    "Populate nested subcommand defaults from a JSON/TOML config file",
                    "Preserve CLI and environment variable precedence over config file defaults",
                ],
                "test_strategy": "Use CliRunner.isolated_filesystem() with config files, envvars, and CLI overrides.",
                "differentiation_reason": "Modifies Context initialization and default-resolution precedence.",
                "difficulty": "hard",
            },
        ]

        plans: List[TaskPlanItem] = []
        seen_subsystems: Set[str] = set()
        seen_interfaces: Set[str] = set()
        prior_reqs: List[str] = []

        for idx, bp in enumerate(blueprints):
            if len(plans) >= max_tasks:
                break
            if bp["task_type"] in PROHIBITED_TRACK1_TYPES:
                continue
            if bp["subsystem"] in seen_subsystems or bp["public_interface"] in seen_interfaces:
                continue
            if any(self._token_jaccard(bp["behavioral_requirement"], r) > 0.65 for r in prior_reqs):
                continue

            # Ground target file and symbol in actual AST-indexed repo metadata
            matched_file = next(
                (m for m in repo_meta.modules if m.replace("\\", "/").endswith(bp["preferred_file_hint"])),
                repo_meta.modules[0] if repo_meta.modules else bp["preferred_file_hint"],
            )
            matched_cls = next(
                (c["name"] for c in repo_meta.classes if c["file"] == matched_file and c["name"] == bp["preferred_symbol"]),
                None,
            )
            matched_fn = next(
                (f["name"] for f in non_test_funcs if f["file"] == matched_file),
                bp["preferred_symbol"],
            )
            target_sym = matched_cls or matched_fn
            stem = Path(matched_file).stem
            task_seed = self.seed + idx * 101

            seen_subsystems.add(bp["subsystem"])
            seen_interfaces.add(bp["public_interface"])
            prior_reqs.append(bp["behavioral_requirement"])

            plans.append(
                TaskPlanItem(
                    plan_id=f"track1_{stem}_{bp['task_type']}_{task_seed}",
                    target_symbol=target_sym,
                    file_path=matched_file,
                    module_name=stem,
                    task_type=bp["task_type"],
                    seed=task_seed,
                    domain=self._infer_domain(stem, target_sym),
                    difficulty=bp["difficulty"],
                    has_test_gap=False,
                    priority_score=round(3.0 - idx * 0.1, 3),
                    repo_name=repo_meta.name,
                    repo_path=repo_meta.path,
                    repo_commit_sha=getattr(repo_meta, "commit_sha", None),
                    subsystem=bp["subsystem"],
                    public_interface=bp["public_interface"],
                    behavioral_requirement=bp["behavioral_requirement"],
                    user_problem=bp["user_problem"],
                    acceptance_criteria=bp["acceptance_criteria"],
                    test_strategy=bp["test_strategy"],
                    differentiation_reason=bp["differentiation_reason"],
                    metadata={"track1_mode": True, "prohibited_types_excluded": sorted(PROHIBITED_TRACK1_TYPES)},
                )
            )

        return plans

    def plan_general_features(
        self,
        repo_meta: RepoMetadata,
        max_tasks: int = 5,
    ) -> List[TaskPlanItem]:
        """Plan AST-grounded feature/validation tasks for general GitHub repositories without Click blueprints."""
        non_test_funcs = [f for f in repo_meta.functions if not f.get("is_test")]
        if not non_test_funcs:
            raise ValueError("Cannot plan general tasks: no non-test public functions/symbols indexed.")

        tested_stems: Set[str] = set()
        for tf in repo_meta.test_files:
            stem = Path(tf).stem
            if stem.startswith("test_"):
                tested_stems.add(stem[5:])
            elif stem.endswith("_test") or stem.endswith(".test") or stem.endswith(".spec"):
                tested_stems.add(re.sub(r"(_test|\.test|\.spec)$", "", stem))

        # Prefer symbols in modules that have existing regression tests
        ranked = sorted(
            non_test_funcs,
            key=lambda fn: (
                0 if Path(fn["file"]).stem in tested_stems else 1,
                fn["file"],
                fn["name"],
            ),
        )

        plans: List[TaskPlanItem] = []
        seen_files: Set[str] = set()
        feature_kinds = ("add_feature", "add_validation", "edge_case")
        for idx, fn in enumerate(ranked):
            if len(plans) >= max_tasks:
                break
            if fn["file"] in seen_files and len(ranked) > max_tasks:
                continue
            seen_files.add(fn["file"])
            stem = Path(fn["file"]).stem
            t_type = feature_kinds[idx % len(feature_kinds)]
            task_seed = self.seed + idx * 101
            has_reg = stem in tested_stems
            plans.append(
                TaskPlanItem(
                    plan_id=f"gen_{repo_meta.name}_{stem}_{fn['name']}_{task_seed}",
                    target_symbol=fn["name"],
                    file_path=fn["file"],
                    module_name=stem,
                    task_type=t_type,
                    seed=task_seed,
                    domain=self._infer_domain(stem, fn["name"]),
                    difficulty="medium",
                    has_test_gap=not has_reg,
                    priority_score=1.0 if has_reg else 0.6,
                    repo_name=repo_meta.name,
                    repo_path=repo_meta.path,
                    repo_commit_sha=getattr(repo_meta, "commit_sha", None),
                    subsystem=stem,
                    public_interface=f"{stem}.{fn['name']}",
                    behavioral_requirement=f"Extend {fn['name']} in {fn['file']} with a backward-compatible {t_type} capability.",
                    user_problem=f"Users of {repo_meta.name} need enhanced {t_type} behavior on {fn['name']}.",
                    acceptance_criteria=[
                        f"Add {t_type} behavior to {fn['name']} in {fn['file']}",
                        "Preserve all existing regression tests",
                    ],
                    test_strategy=f"Run new feature tests and existing {repo_meta.language} regression suite.",
                    differentiation_reason=f"Targets distinct module {fn['file']} and symbol {fn['name']}.",
                    metadata={"general_mode": True, "language": repo_meta.language},
                )
            )
        return plans

    @staticmethod
    def _infer_domain(module_stem: str, symbol: str) -> str:
        text = f"{module_stem} {symbol}".lower()
        if any(k in text for k in ("calc", "math", "add", "sub", "mul", "div", "stat", "mean")):
            return "math"
        if any(k in text for k in ("str", "text", "slug", "fmt", "format", "parse")):
            return "string"
        if any(k in text for k in ("valid", "check", "email", "port", "auth")):
            return "validation"
        if any(k in text for k in ("list", "dict", "dedup", "merge", "tree", "cache")):
            return "data_structures"
        return "algorithms"
