import numpy as np
import pytest

from adc_characterization.adc_model import ADCModel


@pytest.fixture
def adc():
    return ADCModel(bits=12, vref=0.75)


def test_resolution(adc):
    assert adc.num_codes == 4096


def test_lsb(adc):
    assert np.isclose(adc.lsb, 0.75 / 4096)


def test_zero_input(adc):
    assert adc.convert(0.0) == 0


def test_midscale(adc):
    assert adc.convert(0.375) == 2048


def test_full_scale(adc):
    assert adc.convert(0.75) == 4095


def test_array_conversion(adc):
    assert np.array_equal(
        adc.convert(np.array([0.0, 0.375, 0.75])),
        [0, 2048, 4095]
    )


def test_quantization_rms(adc):
    assert np.isclose(adc.quantization_rms(), adc.lsb / np.sqrt(12))


@pytest.mark.parametrize("voltage", [-0.01, 0.76, np.nan, np.inf])
def test_invalid_input(adc, voltage):
    with pytest.raises(ValueError):
        adc.convert(voltage)


def test_invalid_configuration():
    with pytest.raises(ValueError):
        ADCModel(bits=0)
    with pytest.raises(ValueError):
        ADCModel(vref=0)


def test_ideal_characterization(adc):
    result = adc.characterize(adc.ideal_transitions())
    assert abs(result["offset_error_v"]) < 1e-12
    assert abs(result["gain_error_v"]) < 1e-12
    assert result["max_inl_lsb"] < 1e-9
    assert result["max_dnl_lsb"] < 1e-9
    assert result["monotonic"]


def test_offset_detection(adc):
    transitions = adc.ideal_transitions() + 0.5 * adc.lsb
    result = adc.characterize(transitions)
    assert np.isclose(result["offset_error_lsb"], 0.5)
    assert np.isclose(result["gain_error_lsb"], 0.0)


def test_gain_detection(adc):
    ideal = adc.ideal_transitions()

    # Compress the transition span uniformly by 2 LSB.
    span = ideal[-1] - ideal[0]
    scale = (span - 2.0 * adc.lsb) / span
    transitions = ideal[0] + (ideal - ideal[0]) * scale

    result = adc.characterize(transitions)

    assert np.isclose(result["gain_error_lsb"], -2.0)
    assert result["monotonic"]

def test_dnl_inl_detection(adc):
    transitions = adc.ideal_transitions().copy()
    transitions[99] += 0.25 * adc.lsb
    result = adc.characterize(transitions)
    assert result["max_dnl_lsb"] > 0
    assert result["max_inl_lsb"] > 0


def test_reject_non_monotonic_transitions(adc):
    transitions = adc.ideal_transitions()
    transitions[10] = transitions[9]
    with pytest.raises(ValueError):
        adc.characterize(transitions)


def test_reject_wrong_transition_count(adc):
    with pytest.raises(ValueError):
        adc.characterize([0.1, 0.2])


def test_reject_out_of_range_transitions(adc):
    transitions = adc.ideal_transitions()
    transitions[0] = 0.0
    with pytest.raises(ValueError):
        adc.characterize(transitions)


def test_quantize_returns_quantized_voltage():
    adc = ADCModel(bits=4, vref=1.0)
    result = adc.quantize(0.3)
    assert float(result) == pytest.approx(0.25)


def test_characterize_rejects_nonfinite_transitions():
    adc = ADCModel(bits=4, vref=1.0)
    transitions = adc.ideal_transitions()
    transitions[3] = float("nan")

    with pytest.raises(ValueError, match="finite"):
        adc.characterize(transitions)
