"""Test suite for B-M9: Calibration Pilot & Empirical Statistical Artifacts."""

import sys
import json
import tempfile
from pathlib import Path
import pytest

from mutationgate.calibration import (
    BenchmarkTaskItem,
    CalibrationPool,
    CalibrationRunner,
    CalibrationReport
)


def test_calibration_pool_generation():
    """Verify standard calibration pool contains multi-domain tasks."""
    pool = CalibrationPool.get_standard_pool()
    assert len(pool) >= 5
    domains = {item.domain for item in pool}
    assert "math" in domains
    assert "string" in domains
    assert "data_structures" in domains
    assert "validation" in domains
    assert "algorithms" in domains


def test_pearson_and_spearman_computation():
    """Verify statistical correlation formulas."""
    # Perfect positive correlation
    x1 = [1.0, 2.0, 3.0, 4.0, 5.0]
    y1 = [2.0, 4.0, 6.0, 8.0, 10.0]
    r1 = CalibrationRunner._compute_pearson_r(x1, y1)
    rho1 = CalibrationRunner._compute_spearman_rho(x1, y1)
    assert pytest.approx(r1, 0.01) == 1.0
    assert pytest.approx(rho1, 0.01) == 1.0

    # Constant values (denominator 0 guard)
    x_const = [1.0, 1.0, 1.0]
    y_const = [1.0, 2.0, 3.0]
    assert CalibrationRunner._compute_pearson_r(x_const, y_const) == 0.0


def test_calibration_runner_pilot():
    """Verify CalibrationRunner executes tasks and compiles statistical report."""
    runner = CalibrationRunner()
    # Run on subset of 2 tasks for speed
    pool = CalibrationPool.get_standard_pool()[:2]
    report = runner.run_pilot(tasks=pool)

    assert report.total_tasks == 2
    assert len(report.results) == 2
    assert 0.0 <= report.mean_mutation_score <= 1.0
    assert 0.0 <= report.mean_agent_pass_rate <= 1.0
    assert -1.0 <= report.pearson_r <= 1.0
    assert len(report.correlation_interpretation) > 0


def test_calibration_report_export():
    """Verify calibration evidence export to JSON."""
    runner = CalibrationRunner()
    pool = CalibrationPool.get_standard_pool()[:1]
    report = runner.run_pilot(tasks=pool)

    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tf:
        out_path = tf.name

    try:
        exported = report.export_json(out_path)
        assert exported.exists()
        data = json.loads(exported.read_text(encoding="utf-8"))
        assert "total_tasks" in data
        assert "pearson_r" in data
        assert "data_points" in data
        assert len(data["data_points"]) == 1
    finally:
        Path(out_path).unlink(missing_ok=True)


def test_calibration_chart_generation():
    """Verify empirical calibration scatter plot image generation."""
    runner = CalibrationRunner()
    pool = CalibrationPool.get_standard_pool()[:3]
    report = runner.run_pilot(tasks=pool)

    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        img_path = tf.name

    try:
        saved_path = CalibrationRunner.generate_calibration_chart(report, img_path)
        assert saved_path.exists()
        assert saved_path.stat().st_size > 500  # Valid non-empty image file
    finally:
        Path(img_path).unlink(missing_ok=True)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
