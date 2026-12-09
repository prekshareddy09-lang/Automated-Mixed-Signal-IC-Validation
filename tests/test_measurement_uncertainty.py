import numpy as np
import pytest

from instrumentation.measurement_uncertainty import (
    calculate_uncertainty,
)


def test_type_a_uncertainty():
    samples = [3.298, 3.300, 3.302, 3.301]
    result = calculate_uncertainty(samples)
    expected = np.std(samples, ddof=1) / np.sqrt(len(samples))
    assert result["type_a_standard_uncertainty_V"] == pytest.approx(expected)


def test_combined_uncertainty_formula():
    result = calculate_uncertainty([3.299, 3.300, 3.301])
    expected = np.sqrt(
        result["type_a_standard_uncertainty_V"] ** 2
        + result["type_b_accuracy_uncertainty_V"] ** 2
        + result["type_b_resolution_uncertainty_V"] ** 2
    )
    assert result["combined_standard_uncertainty_V"] == pytest.approx(expected)


def test_expanded_uncertainty():
    result = calculate_uncertainty([3.299, 3.300, 3.301])
    assert result["expanded_uncertainty_V"] == pytest.approx(
        2 * result["combined_standard_uncertainty_V"]
    )


def test_invalid_samples():
    with pytest.raises(ValueError):
        calculate_uncertainty([3.3])

    with pytest.raises(ValueError):
        calculate_uncertainty([3.3, float("nan")])


def test_report_generation(tmp_path, monkeypatch):
    import instrumentation.measurement_uncertainty as module

    monkeypatch.setattr(module, "REPORTS", tmp_path)
    result = module.run_uncertainty_analysis()

    assert result["sample_count"] == 30
    assert (tmp_path / "measurement_uncertainty_samples.csv").exists()
    assert (tmp_path / "measurement_uncertainty_summary.json").exists()
    assert (tmp_path / "measurement_uncertainty.png").exists()
