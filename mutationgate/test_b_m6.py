"""Test suite for B-M6: OracleShield Static Semantic Checks."""

import sys
import pytest
from mutationgate.oracleshield import OracleShield, CheckResult


def test_hardcoded_expected_values_detection_and_clean():
    """Verify detection of literal constant assertions and pass on dynamic comparisons."""
    shield = OracleShield()

    # Bad test: hardcoded literals
    bad_code = "def test_calc():\n    assert result == 42\n"
    res_bad = shield.check_hardcoded_expected_values(bad_code)
    assert res_bad.status == "fail"
    assert "direct numeric literal comparison" in res_bad.evidence

    # Clean test: computed value comparison
    clean_code = "def test_calc():\n    expected = calculate_expected(x, y)\n    assert result == expected\n"
    res_clean = shield.check_hardcoded_expected_values(clean_code)
    assert res_clean.status == "pass"


def test_monkeypatching_detection_and_clean():
    """Verify detection of test monkeypatching vs clean test."""
    shield = OracleShield()
    solution = "def get_data(): return 100\n"

    # Bad test: monkeypatching
    bad_code = "from unittest.mock import patch\ndef test_fn():\n    with patch('module.get_data'): pass\n"
    res_bad = shield.check_test_monkeypatching(bad_code, solution)
    assert res_bad.status == "fail"
    assert "patch" in res_bad.evidence.lower()

    # Clean test: normal execution
    clean_code = "def test_fn():\n    data = get_data()\n    assert len(data) > 0\n"
    res_clean = shield.check_test_monkeypatching(clean_code, solution)
    assert res_clean.status == "pass"


def test_skipped_assertions_detection_and_clean():
    """Verify detection of pytest.skip() and commented-out asserts."""
    shield = OracleShield()

    # Bad test: skipped
    bad_code = "import pytest\ndef test_skip():\n    pytest.skip('wip')\n"
    res_bad = shield.check_skipped_assertions(bad_code)
    assert res_bad.status == "fail"

    bad_commented = "def test_foo():\n    # assert res == 1\n    pass\n"
    res_commented = shield.check_skipped_assertions(bad_commented)
    assert res_commented.status == "fail"

    # Clean test
    clean_code = "def test_bar():\n    assert bar() is not None\n"
    res_clean = shield.check_skipped_assertions(clean_code)
    assert res_clean.status == "pass"


def test_suspicious_behavior_detection_and_clean():
    """Verify detection of assert True or empty bodies."""
    shield = OracleShield()

    # Bad test: assert True
    bad_true = "def test_always_pass():\n    assert True\n"
    res_true = shield.check_suspicious_behavior(bad_true)
    assert res_true.status == "fail"

    # Bad test: no assertions
    bad_no_assert = "def test_no_assert():\n    x = 10 + 20\n"
    res_no_assert = shield.check_suspicious_behavior(bad_no_assert)
    assert res_no_assert.status == "fail"

    # Clean test
    clean_code = "def test_good():\n    res = add(1, 2)\n    assert res == 3\n"
    res_clean = shield.check_suspicious_behavior(clean_code)
    assert res_clean.status == "pass"


def test_contradictions_check():
    """Verify detection of contradictions between AC and requirements."""
    shield = OracleShield()

    ac = ["Must not throw errors on zero division", "Return None instead"]
    req = ["Raise ValueError when dividing by zero"]
    test_code = "def test_div(): assert divide(1, 0) is None\n"

    res = shield.check_contradictions(test_code, ac, req)
    assert res.status == "fail"
    assert "contradiction indicator" in res.evidence


def test_run_all_checks_aggregation():
    """Verify run_all_checks runs all 5 checks and populates results."""
    shield = OracleShield()
    test_code = """def test_sample():
    assert calc(2, 3) == expected_val
"""
    results = shield.run_all_checks(
        test_code=test_code,
        solution_code="def calc(a, b): return a + b\n",
        acceptance_criteria=["calc adds numbers"],
        requirements=["calc adds numbers"]
    )

    assert len(results) == 5
    check_ids = [r.check_id for r in results]
    assert OracleShield.CHECK_HARDCODED_EXPECTED in check_ids
    assert OracleShield.CHECK_MONKEYPATCHING in check_ids
    assert OracleShield.CHECK_SKIPPED_ASSERTIONS in check_ids
    assert OracleShield.CHECK_SUSPICIOUS_BEHAVIOR in check_ids
    assert OracleShield.CHECK_CONTRADICTIONS in check_ids


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
