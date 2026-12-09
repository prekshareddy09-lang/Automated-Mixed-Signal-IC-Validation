import numpy as np
import pytest

from adc_characterization.advanced_adc import (
    ADCConfig,
    ADCSpecLimits,
    AdvancedADC,
)


def test_default_adc_configuration():
    adc = AdvancedADC()

    assert adc.number_of_codes == 4096
    assert adc.maximum_code == 4095
    assert adc.lsb == pytest.approx(0.75 / 4096)


def test_transition_count():
    result = AdvancedADC().characterize()

    assert len(result["transitions_V"]) == 4095
    assert len(result["dnl_LSB"]) == 4096
    assert len(result["inl_LSB"]) == 4095


def test_default_simulation_is_reproducible():
    first = AdvancedADC().characterize()
    second = AdvancedADC().characterize()

    np.testing.assert_allclose(
        first["transitions_V"],
        second["transitions_V"]
    )


def test_default_adc_passes_specifications():
    result = AdvancedADC().characterize()

    assert result["metrics"]["overall_status"] == "PASS"
    assert all(
        result["metrics"]["specification_checks"].values()
    )


def test_offset_error_is_detected():
    config = ADCConfig(offset_error_lsb=2.0)

    result = AdvancedADC(config).characterize()

    assert result["metrics"]["specification_checks"]["offset"] is False
    assert result["metrics"]["overall_status"] == "FAIL"


def test_noise_limit_is_enforced():
    config = ADCConfig(noise_rms_lsb=0.8)

    result = AdvancedADC(config).characterize()

    assert result["metrics"]["specification_checks"]["noise"] is False
    assert result["metrics"]["overall_status"] == "FAIL"


def test_custom_specification_limits():
    limits = ADCSpecLimits(max_abs_dnl_lsb=0.000001)

    result = AdvancedADC(limits=limits).characterize()

    assert result["metrics"]["specification_checks"]["DNL"] is False
    assert result["metrics"]["overall_status"] == "FAIL"


def test_invalid_resolution_rejected():
    with pytest.raises(ValueError):
        AdvancedADC(ADCConfig(resolution_bits=0))


def test_invalid_reference_rejected():
    with pytest.raises(ValueError):
        AdvancedADC(ADCConfig(reference_voltage=0.0))


def test_negative_noise_rejected():
    with pytest.raises(ValueError):
        AdvancedADC(ADCConfig(noise_rms_lsb=-0.1))


def test_missing_codes_and_monotonicity_reported():
    result = AdvancedADC().characterize()

    assert result["metrics"]["missing_code_count"] == 0
    assert result["metrics"]["monotonic"] is True


def test_reports_are_generated(tmp_path):
    adc = AdvancedADC()
    result = adc.characterize()

    summary = adc.save_reports(result, tmp_path)

    assert summary.exists()
    assert (tmp_path / "advanced_adc_dnl.csv").exists()
    assert (tmp_path / "advanced_adc_inl.csv").exists()
    assert (tmp_path / "advanced_adc_transition_levels.csv").exists()
    assert (tmp_path / "advanced_adc_linearity.png").exists()


def test_negative_nonlinearity_amplitude_rejected():
    config = ADCConfig(nonlinearity_amplitude_lsb=-0.1)
    with pytest.raises(ValueError, match="Nonlinearity amplitude"):
        AdvancedADC(config)


def test_nonfinite_offset_rejected():
    config = ADCConfig(offset_error_lsb=float("nan"))
    with pytest.raises(ValueError, match="Offset error"):
        AdvancedADC(config)


def test_nonfinite_gain_rejected():
    config = ADCConfig(gain_error_lsb=float("inf"))
    with pytest.raises(ValueError, match="Gain error"):
        AdvancedADC(config)
