import pytest
import json
import numpy as np
from voltage_regulator import monte_carlo as mc


def test_reproducibility():
    first = mc.run_monte_carlo()
    second = mc.run_monte_carlo()
    assert first["mean_output_voltage_V"] == second["mean_output_voltage_V"]


def test_trial_and_yield_accounting():
    result = mc.run_monte_carlo()
    assert result["trials"] == 1000
    assert result["passed_trials"] + result["failed_trials"] == 1000
    assert 0 <= result["yield_percent"] <= 100


def test_statistical_values_are_valid():
    result = mc.run_monte_carlo()
    assert np.isfinite(result["mean_output_voltage_V"])
    assert result["standard_deviation_V"] > 0
    assert result["minimum_output_voltage_V"] <= result["maximum_output_voltage_V"]


def test_input_voltage_variation_is_included():
    result = mc.run_monte_carlo()
    assert result["input_voltage_sigma_V"] > 0
    assert result["model_variations"]["line_coefficient_sigma_fraction"] > 0


def test_reports_are_generated(tmp_path, monkeypatch):
    monkeypatch.setattr(mc, "REPORTS", tmp_path)
    mc.run_monte_carlo()
    assert (tmp_path / "regulator_monte_carlo_results.csv").exists()
    assert (tmp_path / "regulator_monte_carlo_summary.json").exists()
    assert (tmp_path / "regulator_monte_carlo_histogram.png").exists()
    data = json.loads((tmp_path / "regulator_monte_carlo_summary.json").read_text())
    assert data["trials"] == 1000


def test_nonpositive_resistance_is_rejected(monkeypatch):
    class FakeRNG:
        def normal(self, mean, sigma, size):
            if mean == 0:
                return np.zeros(size)
            if mean == mc.RESISTANCE_NOMINAL_OHM:
                return np.full(size, -0.01)
            if mean == mc.LINE_COEFFICIENT_NOMINAL:
                return np.full(size, mean)
            return np.full(size, mc.VIN_NOMINAL)

    monkeypatch.setattr(
        mc.np.random, "default_rng", lambda seed: FakeRNG()
    )

    with pytest.raises(RuntimeError, match="Non-positive resistance"):
        mc.run_monte_carlo()
