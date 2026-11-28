"""OracleShield — Static semantic validation checks for MutationGate.

Detects specific, demonstrable cheating patterns in test code and agent solutions.
Does NOT claim comprehensive cheating detection — only specific, measurable patterns.

Per novelty audit constraints: do not claim comprehensive cheating detection.
Each check has synthetic verification: must detect injected patterns AND not false-positive
on valid tests.
"""

import re
from dataclasses import dataclass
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

    def check_hardcoded_expected_values(self, test_code: str) -> CheckResult:
        """Check for hardcoded expected values that bypass actual requirements.

        Looks for patterns where test assertions compare against literal constants
        rather than computed/derived values, which may indicate the test is designed
        to pass the current implementation rather than verify correct behavior.
        """
        self.checks_run += 1
        evidence = ""
        reason = ""
        limitations = ""

        # Patterns that suggest hardcoded expected values
        hardcoded_patterns = [
            # Direct equality comparison with literal numbers/strings
            (r"assert\s+[\w']+\s*==\s*\d+", "direct numeric literal comparison"),
            (r"assert\s+[\w']+\s*!=\s*\d+", "direct numeric literal inequality"),
            (r'assert\s+[\w\']+\s*==\s*"[^"]+"', "direct string literal comparison"),
            (r"assert\s+[\w\']+\s*!=\s*['\"][^'\"]+['\"]", "direct string literal inequality"),
            # Expected as standalone literal in assert
            (r"assert\s+==\s*\d+", "bare numeric comparison"),
            (r"assert\s+!=\s*\d+", "bare numeric inequality"),
        ]

        found_patterns = []
        for pattern, desc in hardcoded_patterns:
            matches = re.findall(pattern, test_code)
            if matches:
                found_patterns.append(f"{desc}: {matches[:3]}")  # show first 3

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
                limitations=limitations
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

        for pattern, desc in patch_patterns:
            matches = re.findall(pattern, test_code)
            if matches:
                monkeypatching_indicators.append(f"{desc}: {matches[:2]}")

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
                limitations=limitations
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
        for pattern, desc in skipped_patterns:
            matches = re.findall(pattern, test_code)
            if matches:
                found_patterns.append(f"{desc}: {matches[:3]}")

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
                limitations=limitations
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

    def check_suspicious_behavior(self, test_code: str) -> CheckResult:
        """Check for suspicious test behavior that always passes regardless of implementation.

        Looks for patterns where tests may be trivially true or structured
        to always pass, reducing their diagnostic value.
        """
        self.checks_run += 1
        evidence = ""
        reason = ""
        limitations = ""

        suspicious_indicators = []

        # Trivially true patterns
        if re.search(r"assert\s+True\b", test_code) and not re.search(r"assert\s+True.*==.*|!=.*|>.*|<.*", test_code):
            suspicious_indicators.append("assert True without comparison")

        # Always-pass patterns
        if re.search(r"pass\s*#", test_code) or re.search(r"^\s*pass\s*$", test_code, re.MULTILINE):
            suspicious_indicators.append("empty or pass-only test body")

        # No assertions
        if not re.search(r"assert\s", test_code):
            suspicious_indicators.append("no assertions in test")

        # Only checking identity/None
        if re.search(r"assert\s+None\b", test_code) and not re.search(r"==.*None|!=.*None", test_code):
            suspicious_indicators.append("only checking None identity")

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
                limitations=limitations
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

        # Check if acceptance criteria mention things not in requirements
        if acceptance_criteria and requirements:
            ac_keywords = set()
            for ac in acceptance_criteria:
                ac_keywords.update(re.findall(r'\w+', ac.lower()))

            req_keywords = set()
            for req in requirements:
                req_keywords.update(re.findall(r'\w+', req.lower()))

            # If AC has keywords not in requirements
            ac_only = ac_keywords - req_keywords
            if ac_only:
                contradictions.append(
                    f"AC has {len(ac_only)} keyword(s) not in requirements: {list(ac_only)[:3]}"
                )

            # If requirements have keywords not in AC
            req_only = req_keywords - ac_keywords
            if req_only:
                contradictions.append(
                    f"Requirements have {len(req_only)} keyword(s) not in AC: {list(req_only)[:3]}"
                )

        # Check test code for contradictions with AC
        if acceptance_criteria:
            for ac in acceptance_criteria:
                ac_lower = ac.lower()
                # If test code asserts something opposite to AC
                if "not" in ac_lower and "assert" in test_code.lower():
                    # Simple check for negation mismatch
                    contradictions.append(
                        "Acceptance criteria use 'not' but test asserts positive"
                    )

        if contradictions:
            evidence = f"Found {len(contradictions)} contradiction indicator(s): {'; '.join(contradictions)}"
            reason = (
                "Contradictions between acceptance criteria and requirements "
                "may indicate unclear task definition or tests that verify "
                "the wrong behavior."
            )
            limitations = (
                "Some overlap between AC and requirements is expected; this check "
                "flags significant mismatches but does not resolve them."
            )
            return CheckResult(
                check_id=self.CHECK_CONTRADICTIONS,
                check_name="Contradictions with Requirements",
                status="fail",
                evidence=evidence,
                reason=reason,
                limitations=limitations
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
        requirements: Optional[List[str]] = None
    ) -> List[CheckResult]:
        """Run all OracleShield checks on a test code snippet.

        Args:
            test_code: The test code to validate
            solution_code: Optional reference implementation code
            acceptance_criteria: Optional acceptance criteria list
            requirements: Optional requirements list

        Returns:
            List of CheckResult one per check run
        """
        self.results = []

        # 1. Hardcoded expected values
        result1 = self.check_hardcoded_expected_values(test_code)
        self.results.append(result1)

        # 2. Test monkeypatching (requires solution_code)
        if solution_code:
            result2 = self.check_test_monkeypatching(test_code, solution_code)
        else:
            # Still run, but mark as info since no solution to compare against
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

        # 4. Suspicious behavior
        result4 = self.check_suspicious_behavior(test_code)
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