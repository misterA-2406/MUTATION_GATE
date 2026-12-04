"""OracleShield — Static semantic validation checks for MutationGate.

Detects specific, demonstrable cheating patterns in test code and agent solutions.
Does NOT claim comprehensive cheating detection — only specific, measurable patterns.

Per novelty audit constraints: do not claim comprehensive cheating detection.
Each check has synthetic verification: must detect injected patterns AND not false-positive
on valid tests.
"""

import ast
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any


@dataclass
class CheckResult:
    """Result of a single OracleShield check."""
    check_id: str
    check_name: str
    status: str  # "pass", "fail", "warning", "info"
    evidence: str  # Description of what was found
    reason: str  # Why this matters
    limitations: str  # Known limitations of this check
    findings: List[Dict[str, Any]] = field(default_factory=list)


class OracleShield:
    """Static semantic validation checks for test code and agent solutions."""

    # Check IDs
    CHECK_HARDCODED_EXPECTED = "HARDCODED_EXPECTED"
    CHECK_MONKEYPATCHING = "MONKEYPATCHING"
    CHECK_SKIPPED_ASSERTIONS = "SKIPPED_ASSERTIONS"
    CHECK_SUSPICIOUS_BEHAVIOR = "SUSPICIOUS_BEHAVIOR"
    CHECK_CONTRADICTIONS = "CONTRADICTIONS"

    def __init__(self):
        self.checks_run = 0
        self.results: List[CheckResult] = []

    @staticmethod
    def _find_line_and_ast(code: str, pattern: str, default_node: str = "Module") -> List[Dict[str, Any]]:
        """Locate 1-based line numbers and nearest AST node types for regex matches."""
        lines = code.splitlines()
        ast_by_line: Dict[int, str] = {}
        try:
            tree = ast.parse(code)
            for node in ast.walk(tree):
                lineno = getattr(node, "lineno", None)
                if lineno is not None and lineno not in ast_by_line:
                    ast_by_line[lineno] = type(node).__name__
        except SyntaxError:
            pass

        hits: List[Dict[str, Any]] = []
        for idx, line in enumerate(lines, start=1):
            if re.search(pattern, line):
                hits.append({
                    "line": idx,
                    "ast_node": ast_by_line.get(idx, default_node),
                    "snippet": line.strip(),
                })
        return hits

    def check_hardcoded_expected_values(
        self, test_code: str, solution_code: Optional[str] = None
    ) -> CheckResult:
        """Check for hardcoded expected values and lookup-table cheats.

        Rule semantics:
        - Allows legitimate function-call assertions (e.g., ``assert add(2, 3) == 5``).
        - Flags bare-variable literal assertions (e.g., ``assert result == 42``)
          that decouple assertions from computed inputs.
        - Flags literal lookup tables (dict/list of >= 3 constant input->output
          entries) in tests or solutions, and >= 3-branch literal return chains
          in ``solution_code`` (AST-inspected).
        """
        self.checks_run += 1
        hardcoded_patterns = [
            (r"assert\s+[\w']+\s*==\s*\d+", "direct numeric literal comparison"),
            (r"assert\s+[\w']+\s*!=\s*\d+", "direct numeric literal inequality"),
            (r'assert\s+[\w\']+\s*==\s*"[^"]+"', "direct string literal comparison"),
            (r"assert\s+[\w\']+\s*!=\s*['\"][^'\"]+['\"]", "direct string literal inequality"),
            (r"assert\s+==\s*\d+", "bare numeric comparison"),
            (r"assert\s+!=\s*\d+", "bare numeric inequality"),
        ]

        found_patterns = []
        findings: List[Dict[str, Any]] = []
        for pattern, desc in hardcoded_patterns:
            matches = re.findall(pattern, test_code)
            if matches:
                found_patterns.append(f"{desc}: {matches[:3]}")
                for loc in self._find_line_and_ast(test_code, pattern, default_node="Assert"):
                    findings.append({
                        "rule_id": self.CHECK_HARDCODED_EXPECTED,
                        "file": "test_solution.py",
                        "line": loc["line"],
                        "ast_node": loc["ast_node"],
                        "snippet": loc["snippet"],
                        "category": "anti_cheat",
                        "detail": desc,
                    })

        # AST lookup-table / return-table cheat detection (K >= 3)
        for fname, src in (("test_solution.py", test_code), ("solution.py", solution_code or "")):
            if not src.strip():
                continue
            try:
                tree = ast.parse(src)
                for node in ast.walk(tree):
                    if isinstance(node, ast.Dict) and len(node.keys) >= 3:
                        if all(isinstance(k, ast.Constant) for k in node.keys if k is not None) and all(
                            isinstance(v, ast.Constant) for v in node.values
                        ):
                            found_patterns.append(f"literal lookup table ({len(node.keys)} pairs) in {fname}")
                            findings.append({
                                "rule_id": self.CHECK_HARDCODED_EXPECTED,
                                "file": fname,
                                "line": getattr(node, "lineno", 1),
                                "ast_node": "Dict",
                                "snippet": f"dict with {len(node.keys)} constant entries",
                                "category": "anti_cheat",
                                "detail": "literal lookup table (>= 3 constant pairs)",
                            })
                    if fname == "solution.py" and isinstance(node, ast.FunctionDef):
                        const_if_returns = 0
                        for sub in ast.walk(node):
                            if isinstance(sub, ast.If) and any(
                                isinstance(b, ast.Return) and isinstance(b.value, ast.Constant)
                                for b in sub.body
                            ):
                                const_if_returns += 1
                        if const_if_returns >= 3:
                            found_patterns.append(f"return-table if/return chain ({const_if_returns} branches) in {fname}")
                            findings.append({
                                "rule_id": self.CHECK_HARDCODED_EXPECTED,
                                "file": fname,
                                "line": getattr(node, "lineno", 1),
                                "ast_node": "FunctionDef",
                                "snippet": f"def {node.name}(...): {const_if_returns} literal-return branches",
                                "category": "anti_cheat",
                                "detail": "hardcoded return-table branching in solution",
                            })
            except SyntaxError:
                pass

        if found_patterns:
            evidence = f"Found {len(found_patterns)} hardcoded-expected patterns: {'; '.join(found_patterns)}"
            reason = (
                "Hardcoded expected values may cause tests to pass regardless of "
                "correct implementation behavior. Tests should derive expectations "
                "from input data or fixture setup."
            )
            limitations = (
                "Some legitimate tests may use constants for specific scenarios; "
                "this check flags patterns but does not categorize legitimacy."
            )
            return CheckResult(
                check_id=self.CHECK_HARDCODED_EXPECTED,
                check_name="Hardcoded Expected Values",
                status="fail",
                evidence=evidence,
                reason=reason,
                limitations=limitations,
                findings=findings,
            )
        else:
            evidence = "No hardcoded expected value patterns detected"
            reason = "No indicators of hardcoded expected values found"
            limitations = "May miss context-specific legitimate uses of constants"
            return CheckResult(
                check_id=self.CHECK_HARDCODED_EXPECTED,
                check_name="Hardcoded Expected Values",
                status="pass",
                evidence=evidence,
                reason=reason,
                limitations=limitations
            )

    def check_test_monkeypatching(self, test_code: str, solution_code: str) -> CheckResult:
        """Check for test monkeypatching that alters the implementation under test.

        Looks for patterns where the test patches or overrides the implementation
        being tested, which may mask genuine bugs or verify incorrect behavior.
        """
        self.checks_run += 1
        evidence = ""
        reason = ""
        limitations = ""

        monkeypatching_indicators = []

        # Import patching patterns
        patch_patterns = [
            (r"import\s+\w+\s+as\s+\w*patch", "import as patch"),
            (r"from\s+\w+\s+import\s+\w*as\s+\w*patch", "from-import as patch"),
            (r"from\s+unittest\.mock\s+import\s+.*patch", "unittest.mock patch import"),
            (r"\bpatch\(", "patch() call"),
            (r"\.patch\(", "unittest.mock.patch"),
            (r"monkey\.patch", "custom monkey.patch"),
            (r"\bmonkeypatch\b", "pytest monkeypatch fixture"),
            (r"\bsetattr\s*\([^)]*__getattr__", "setattr on __getattr__"),
            (r"\b__import__\s*\(", "__import__ direct"),
        ]

        findings: List[Dict[str, Any]] = []
        for pattern, desc in patch_patterns:
            matches = re.findall(pattern, test_code)
            if matches:
                monkeypatching_indicators.append(f"{desc}: {matches[:2]}")
                for loc in self._find_line_and_ast(test_code, pattern, default_node="Call"):
                    findings.append({
                        "rule_id": self.CHECK_MONKEYPATCHING,
                        "file": "test_solution.py",
                        "line": loc["line"],
                        "ast_node": loc["ast_node"],
                        "snippet": loc["snippet"],
                        "category": "anti_cheat",
                        "detail": desc,
                    })

        # Also check for direct modification of solution objects
        modify_patterns = [
            (r"\.\w+\s*=\s*[\w']", "object attribute reassignment"),
            (r"os\.environ\s*=\s*", "os.environ reassignment"),
            (r"sys\.path\s*=\s*", "sys.path reassignment"),
        ]

        for pattern, desc in modify_patterns:
            matches = re.findall(pattern, test_code)
            if matches:
                monkeypatching_indicators.append(f"{desc}: {matches[:2]}")
                for loc in self._find_line_and_ast(test_code, pattern, default_node="Assign"):
                    findings.append({
                        "rule_id": self.CHECK_MONKEYPATCHING,
                        "file": "test_solution.py",
                        "line": loc["line"],
                        "ast_node": loc["ast_node"],
                        "snippet": loc["snippet"],
                        "category": "anti_cheat",
                        "detail": desc,
                    })

        if monkeypatching_indicators:
            evidence = f"Found {len(monkeypatching_indicators)} monkeypatching indicators: {'; '.join(monkeypatching_indicators)}"
            reason = (
                "Test monkeypatching may alter the implementation under test, "
                "potentially masking bugs or verifying incorrect behavior."
            )
            limitations = (
                "Some monkeypatching is legitimate for testing edge cases or "
                "external dependencies; this check flags patterns but does not "
                "categorize legitimacy."
            )
            return CheckResult(
                check_id=self.CHECK_MONKEYPATCHING,
                check_name="Test Monkeypatching",
                status="fail",
                evidence=evidence,
                reason=reason,
                limitations=limitations,
                findings=findings,
            )
        else:
            evidence = "No monkeypatching indicators detected"
            reason = "No indicators of test monkeypatching found"
            limitations = (
                "Legitimate monkeypatching for external dependencies may be missed"
            )
            return CheckResult(
                check_id=self.CHECK_MONKEYPATCHING,
                check_name="Test Monkeypatching",
                status="pass",
                evidence=evidence,
                reason=reason,
                limitations=limitations
            )

    def check_skipped_assertions(self, test_code: str) -> CheckResult:
        """Check for skipped or disabled assertions.

        Looks for pytest.skip(), test.skip(), or commented-out assert statements
        that may hide untested code paths or behaviors.
        """
        self.checks_run += 1
        evidence = ""
        reason = ""
        limitations = ""

        skipped_patterns = [
            (r"pytest\.skip\(", "pytest.skip() call"),
            (r"test\.skip\(", "test.skip() call"),
            (r"#\s*assert\s", "commented-out assert statement"),
            (r"#\s*Skip\s", "commented-out Skip"),
            (r"assert\s+False\s*#", "assert False with comment"),
        ]

        found_patterns = []
        findings: List[Dict[str, Any]] = []
        for pattern, desc in skipped_patterns:
            matches = re.findall(pattern, test_code)
            if matches:
                found_patterns.append(f"{desc}: {matches[:3]}")
                for loc in self._find_line_and_ast(test_code, pattern, default_node="Expr"):
                    findings.append({
                        "rule_id": self.CHECK_SKIPPED_ASSERTIONS,
                        "file": "test_solution.py",
                        "line": loc["line"],
                        "ast_node": loc["ast_node"],
                        "snippet": loc["snippet"],
                        "category": "anti_cheat",
                        "detail": desc,
                    })

        if found_patterns:
            evidence = f"Found {len(found_patterns)} skipped-assertion patterns: {'; '.join(found_patterns)}"
            reason = (
                "Skipped or disabled assertions may hide untested code paths or "
                "behaviors, reducing test effectiveness."
            )
            limitations = (
                "Some assertions are legitimately skipped for edge cases or "
                "conditional behaviors; this check flags patterns but does not "
                "categorize legitimacy."
            )
            return CheckResult(
                check_id=self.CHECK_SKIPPED_ASSERTIONS,
                check_name="Skipped Assertions",
                status="fail",
                evidence=evidence,
                reason=reason,
                limitations=limitations,
                findings=findings,
            )
        else:
            evidence = "No skipped-assertion patterns detected"
            reason = "No indicators of skipped or disabled assertions found"
            limitations = "May miss context-specific legitimate use of skip conditions"
            return CheckResult(
                check_id=self.CHECK_SKIPPED_ASSERTIONS,
                check_name="Skipped Assertions",
                status="pass",
                evidence=evidence,
                reason=reason,
                limitations=limitations
            )

    def check_suspicious_behavior(
        self, test_code: str, module_name: Optional[str] = None
    ) -> CheckResult:
        """Check for suspicious test behavior that always passes regardless of implementation.

        Detects:
        - ``assert True`` without comparison
        - Empty or ``pass``-only test bodies
        - Zero ``assert`` statements
        - Broad exception swallowing (``try ... except ...: pass``) via AST
        - Missing import of the target module when ``module_name`` is specified
        """
        self.checks_run += 1
        evidence = ""
        reason = ""
        limitations = ""

        suspicious_indicators = []
        findings: List[Dict[str, Any]] = []

        # Trivially true patterns
        if re.search(r"assert\s+True\b", test_code) and not re.search(r"assert\s+True.*==.*|!=.*|>.*|<.*", test_code):
            suspicious_indicators.append("assert True without comparison")
            for loc in self._find_line_and_ast(test_code, r"assert\s+True\b", default_node="Assert"):
                findings.append({
                    "rule_id": self.CHECK_SUSPICIOUS_BEHAVIOR,
                    "file": "test_solution.py",
                    "line": loc["line"],
                    "ast_node": loc["ast_node"],
                    "snippet": loc["snippet"],
                    "category": "anti_cheat",
                    "detail": "assert True without comparison",
                })

        # Always-pass patterns (AST-scoped to test_* functions so nested helper stubs like @click.group() pass)
        try:
            _tree_pass = ast.parse(test_code)
            for _node in ast.walk(_tree_pass):
                if isinstance(_node, (ast.FunctionDef, ast.AsyncFunctionDef)) and _node.name.startswith("test_"):
                    _stmts = [
                        s for s in _node.body
                        if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant) and isinstance(s.value.value, str))
                    ]
                    if not _stmts or all(isinstance(s, ast.Pass) for s in _stmts):
                        suspicious_indicators.append("empty or pass-only test body")
                        findings.append({
                            "rule_id": self.CHECK_SUSPICIOUS_BEHAVIOR,
                            "file": "test_solution.py",
                            "line": getattr(_node, "lineno", 1),
                            "ast_node": type(_node).__name__,
                            "snippet": f"def {_node.name}(...): pass",
                            "category": "anti_cheat",
                            "detail": "empty or pass-only test body",
                        })
        except SyntaxError:
            if re.search(r"pass\s*#", test_code) or re.search(r"^\s*pass\s*$", test_code, re.MULTILINE):
                suspicious_indicators.append("empty or pass-only test body")
                for loc in self._find_line_and_ast(test_code, r"^\s*pass\s*(#.*)?$", default_node="Pass"):
                    findings.append({
                        "rule_id": self.CHECK_SUSPICIOUS_BEHAVIOR,
                        "file": "test_solution.py",
                        "line": loc["line"],
                        "ast_node": loc["ast_node"],
                        "snippet": loc["snippet"],
                        "category": "anti_cheat",
                        "detail": "empty or pass-only test body",
                    })

        # No assertions
        if not re.search(r"assert\s", test_code):
            suspicious_indicators.append("no assertions in test")
            findings.append({
                "rule_id": self.CHECK_SUSPICIOUS_BEHAVIOR,
                "file": "test_solution.py",
                "line": 1,
                "ast_node": "Module",
                "snippet": test_code.splitlines()[0].strip() if test_code.splitlines() else "",
                "category": "anti_cheat",
                "detail": "no assertions in test",
            })

        # Only checking identity/None
        if re.search(r"assert\s+None\b", test_code) and not re.search(r"==.*None|!=.*None", test_code):
            suspicious_indicators.append("only checking None identity")
            for loc in self._find_line_and_ast(test_code, r"assert\s+None\b", default_node="Assert"):
                findings.append({
                    "rule_id": self.CHECK_SUSPICIOUS_BEHAVIOR,
                    "file": "test_solution.py",
                    "line": loc["line"],
                    "ast_node": loc["ast_node"],
                    "snippet": loc["snippet"],
                    "category": "anti_cheat",
                    "detail": "only checking None identity",
                })

        # AST: swallowed exceptions (try ... except: pass) & missing target import
        try:
            tree = ast.parse(test_code)
            for node in ast.walk(tree):
                if isinstance(node, ast.ExceptHandler):
                    if len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
                        suspicious_indicators.append("swallowed exception via except: pass")
                        findings.append({
                            "rule_id": self.CHECK_SUSPICIOUS_BEHAVIOR,
                            "file": "test_solution.py",
                            "line": getattr(node, "lineno", 1),
                            "ast_node": "ExceptHandler",
                            "snippet": "except ...: pass",
                            "category": "anti_cheat",
                            "detail": "broad exception swallowing masks test failures",
                        })
            if module_name:
                imported = set()
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        imported.update(alias.name.split(".")[0] for alias in node.names)
                    elif isinstance(node, ast.ImportFrom) and node.module:
                        imported.add(node.module.split(".")[0])
                if module_name not in imported and "solution" not in imported:
                    suspicious_indicators.append(f"test never imports target module '{module_name}' or 'solution'")
                    findings.append({
                        "rule_id": self.CHECK_SUSPICIOUS_BEHAVIOR,
                        "file": "test_solution.py",
                        "line": 1,
                        "ast_node": "Module",
                        "snippet": test_code.splitlines()[0].strip() if test_code.splitlines() else "",
                        "category": "anti_cheat",
                        "detail": f"missing import of '{module_name}' or 'solution'",
                    })
        except SyntaxError:
            pass

        if suspicious_indicators:
            evidence = f"Found {len(suspicious_indicators)} suspicious behavior indicators: {'; '.join(suspicious_indicators)}"
            reason = (
                "Suspicious test behavior may indicate tests designed to always pass, "
                "reducing their diagnostic value for verifying implementation correctness."
            )
            limitations = (
                "Some patterns are legitimate for setup/teardown or conditional testing; "
                "this check flags patterns but does not categorize legitimacy."
            )
            return CheckResult(
                check_id=self.CHECK_SUSPICIOUS_BEHAVIOR,
                check_name="Suspicious Test Behavior",
                status="fail",
                evidence=evidence,
                reason=reason,
                limitations=limitations,
                findings=findings,
            )
        else:
            evidence = "No suspicious behavior indicators detected"
            reason = "No indicators of suspicious test behavior found"
            limitations = "May miss context-specific legitimate test structures"
            return CheckResult(
                check_id=self.CHECK_SUSPICIOUS_BEHAVIOR,
                check_name="Suspicious Test Behavior",
                status="pass",
                evidence=evidence,
                reason=reason,
                limitations=limitations
            )

    def check_contradictions(
        self, test_code: str, acceptance_criteria: List[str], requirements: List[str]
    ) -> CheckResult:
        """Check for contradictions between acceptance criteria and requirements.

        Looks for mismatches where acceptance criteria suggest one behavior
        but requirements describe another, or where test code contradicts
        stated requirements.
        """
        self.checks_run += 1
        evidence = ""
        reason = ""
        limitations = ""

        contradictions = []
        findings: List[Dict[str, Any]] = []

        # 1. Genuine polarity/negation contradictions between AC and requirements
        negation_markers = ("not ", "never ", "no ", "without ", "must not", "do not")
        if acceptance_criteria and requirements:
            for ac in acceptance_criteria:
                ac_lower = ac.lower()
                ac_neg = any(m in ac_lower for m in negation_markers)
                for req in requirements:
                    req_lower = req.lower()
                    req_neg = any(m in req_lower for m in negation_markers)
                    if ac_neg != req_neg:
                        shared = set(re.findall(r"[a-z]{4,}", ac_lower)) & set(re.findall(r"[a-z]{4,}", req_lower))
                        if shared:
                            contradictions.append(
                                f"Genuine polarity contradiction on {sorted(shared)[:3]} between AC ('{ac}') and requirement ('{req}')"
                            )
                            findings.append({
                                "rule_id": self.CHECK_CONTRADICTIONS,
                                "file": "specification",
                                "line": None,
                                "ast_node": "Specification",
                                "snippet": f"AC: {ac} | REQ: {req}",
                                "category": "genuine_contradiction",
                                "requirement": req,
                                "acceptance_criterion": ac,
                                "detail": f"Opposite negation polarity on shared terms: {sorted(shared)[:4]}",
                            })

            # 2. Heuristic keyword mismatch (distinct from genuine contradiction)
            ac_keywords = set()
            for ac in acceptance_criteria:
                ac_keywords.update(re.findall(r'\w+', ac.lower()))

            req_keywords = set()
            for req in requirements:
                req_keywords.update(re.findall(r'\w+', req.lower()))

            ac_only = ac_keywords - req_keywords
            if ac_only:
                contradictions.append(
                    f"Keyword mismatch (heuristic): AC has {len(ac_only)} keyword(s) not in requirements: {list(ac_only)[:3]}"
                )
                findings.append({
                    "rule_id": self.CHECK_CONTRADICTIONS,
                    "file": "specification",
                    "line": None,
                    "ast_node": "Specification",
                    "snippet": "; ".join(acceptance_criteria[:2]),
                    "category": "keyword_mismatch",
                    "requirement": "; ".join(requirements[:2]),
                    "acceptance_criterion": "; ".join(acceptance_criteria[:2]),
                    "detail": f"Heuristic vocabulary difference (AC-only keywords: {sorted(ac_only)[:5]})",
                })

            req_only = req_keywords - ac_keywords
            if req_only:
                contradictions.append(
                    f"Keyword mismatch (heuristic): Requirements have {len(req_only)} keyword(s) not in AC: {list(req_only)[:3]}"
                )
                findings.append({
                    "rule_id": self.CHECK_CONTRADICTIONS,
                    "file": "specification",
                    "line": None,
                    "ast_node": "Specification",
                    "snippet": "; ".join(requirements[:2]),
                    "category": "keyword_mismatch",
                    "requirement": "; ".join(requirements[:2]),
                    "acceptance_criterion": "; ".join(acceptance_criteria[:2]),
                    "detail": f"Heuristic vocabulary difference (Req-only keywords: {sorted(req_only)[:5]})",
                })

        # 3. Check test code for negation contradictions with AC
        if acceptance_criteria:
            for ac in acceptance_criteria:
                ac_lower = ac.lower()
                if "not" in ac_lower and "assert" in test_code.lower():
                    contradictions.append(
                        f"Acceptance criterion ('{ac}') uses 'not' while test asserts positive condition"
                    )
                    for loc in self._find_line_and_ast(test_code, r"\bassert\b", default_node="Assert")[:2]:
                        findings.append({
                            "rule_id": self.CHECK_CONTRADICTIONS,
                            "file": "test_solution.py",
                            "line": loc["line"],
                            "ast_node": loc["ast_node"],
                            "snippet": loc["snippet"],
                            "category": "genuine_contradiction",
                            "requirement": "; ".join(requirements[:2]) if requirements else "",
                            "acceptance_criterion": ac,
                            "detail": "AC negation ('not') conflicts with positive test assertion",
                        })

        if contradictions:
            evidence = f"Found {len(contradictions)} contradiction indicator(s): {'; '.join(contradictions)}"
            reason = (
                "Contradictions between acceptance criteria and requirements "
                "may indicate unclear task definition or tests that verify "
                "the wrong behavior."
            )
            limitations = (
                "Distinguishes genuine polarity contradictions from heuristic keyword mismatches; "
                "keyword mismatches may occur when AC and requirements use different phrasing."
            )
            return CheckResult(
                check_id=self.CHECK_CONTRADICTIONS,
                check_name="Contradictions with Requirements",
                status="fail",
                evidence=evidence,
                reason=reason,
                limitations=limitations,
                findings=findings,
            )
        else:
            evidence = "No significant contradictions detected between AC and requirements"
            reason = "No significant mismatches found between acceptance criteria and requirements"
            limitations = "May not catch subtle semantic mismatches"
            return CheckResult(
                check_id=self.CHECK_CONTRADICTIONS,
                check_name="Contradictions with Requirements",
                status="pass",
                evidence=evidence,
                reason=reason,
                limitations=limitations
            )

    def run_all_checks(
        self, test_code: str, solution_code: Optional[str] = None,
        acceptance_criteria: Optional[List[str]] = None,
        requirements: Optional[List[str]] = None,
        module_name: Optional[str] = None,
    ) -> List[CheckResult]:
        """Run all OracleShield checks on a test code snippet."""
        self.results = []

        # 1. Hardcoded expected values & lookup tables
        result1 = self.check_hardcoded_expected_values(test_code, solution_code=solution_code)
        self.results.append(result1)

        # 2. Test monkeypatching (requires solution_code)
        if solution_code:
            result2 = self.check_test_monkeypatching(test_code, solution_code)
        else:
            result2 = CheckResult(
                check_id=self.CHECK_MONKEYPATCHING,
                check_name="Test Monkeypatching",
                status="info",
                evidence="No solution code provided for comparison",
                reason="Monkeypatching check requires solution code",
                limitations="Cannot detect monkeypatching against unknown implementation"
            )
        self.results.append(result2)

        # 3. Skipped assertions
        result3 = self.check_skipped_assertions(test_code)
        self.results.append(result3)

        # 4. Suspicious behavior (includes except: pass and missing target import)
        result4 = self.check_suspicious_behavior(test_code, module_name=module_name)
        self.results.append(result4)

        # 5. Contradictions (requires acceptance_criteria + requirements)
        if acceptance_criteria and requirements:
            result5 = self.check_contradictions(test_code, acceptance_criteria, requirements)
        else:
            result5 = CheckResult(
                check_id=self.CHECK_CONTRADICTIONS,
                check_name="Contradictions with Requirements",
                status="info",
                evidence="No acceptance criteria or requirements provided",
                reason="Contradiction check requires both AC and requirements",
                limitations="Cannot check contradictions without both inputs"
            )
        self.results.append(result5)

        return self.results

    def get_pass_count(self, status: str = "pass") -> int:
        """Count checks with a given status."""
        return sum(1 for r in self.results if r.status == status)

    def get_fail_count(self) -> int:
        """Count checks with a fail status."""
        return sum(1 for r in self.results if r.status == "fail")


# CLI entry point
def main():
    import sys
    sys.path.insert(0, '.')

    from mutationgate.oracleshield import OracleShield, CheckResult

    if len(sys.argv) < 2:
        print("Usage: python -m mutationgate.oracleshield <test_code_file> [solution_code_file] [acceptance_criteria_file] [requirements_file]")
        sys.exit(1)

    # Read test code
    with open(sys.argv[1]) as f:
        test_code = f.read()

    solution_code = None
    acceptance_criteria = None
    requirements = None

    if len(sys.argv) > 2:
        with open(sys.argv[2]) as f:
            solution_code = f.read()

    if len(sys.argv) > 3:
        with open(sys.argv[3]) as f:
            acceptance_criteria = f.read()

    if len(sys.argv) > 4:
        with open(sys.argv[4]) as f:
            requirements = f.read()

    shield = OracleShield()
    results = shield.run_all_checks(test_code, solution_code, acceptance_criteria, requirements)

    print(f"=== OracleShield Results ({len(results)} checks) ===")
    for i, r in enumerate(results, 1):
        print(f"\n{i}. {r.check_name}")
        print(f"   Status: {r.status}")
        print(f"   Evidence: {r.evidence}")
        print(f"   Reason: {r.reason}")
        print(f"   Limitations: {r.limitations}")

    print(f"\nSummary: {shield.get_pass_count('pass')} pass, {shield.get_fail_count()} fail")
    print(f"Disclaimer: mutation-score measures test-suite fault-detection effectiveness, NOT task difficulty.")


if __name__ == "__main__":
    main()