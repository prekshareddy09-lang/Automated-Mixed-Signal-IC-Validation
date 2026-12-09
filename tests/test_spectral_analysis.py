import numpy as np
import pytest

from adc_characterization.adc_model import ADCModel
from adc_characterization.spectral_analysis import analyze_adc_spectrum


def make_adc_tone(bits=12, samples=4096, fundamental_bin=37):
    adc = ADCModel(bits=bits, vref=0.75)
    index = np.arange(samples)
    amplitude = 0.35
    signal = 0.375 + amplitude * np.sin(
        2 * np.pi * fundamental_bin * index / samples
    )
    return adc.convert(signal)


def test_spectral_metrics_are_returned():
    result = analyze_adc_spectrum(make_adc_tone(), 12, 37)

    for metric in ("SNR_dB", "SNDR_dB", "THD_dB", "SFDR_dB", "ENOB_bits"):
        assert np.isfinite(result[metric])


def test_ideal_adc_enob_is_reasonable():
    result = analyze_adc_spectrum(make_adc_tone(), 12, 37)
    assert 10.0 < result["ENOB_bits"] <= 12.2


def test_snr_not_less_than_sndr():
    result = analyze_adc_spectrum(make_adc_tone(), 12, 37)
    assert result["SNR_dB"] >= result["SNDR_dB"] - 1e-9


def test_distortion_reduces_sndr():
    codes = make_adc_tone().astype(float)
    index = np.arange(len(codes))
    codes += 30 * np.sin(2 * np.pi * 74 * index / len(codes))
    codes = np.clip(np.round(codes), 0, 4095)

    clean = analyze_adc_spectrum(make_adc_tone(), 12, 37)
    distorted = analyze_adc_spectrum(codes, 12, 37)

    assert distorted["SNDR_dB"] < clean["SNDR_dB"]


@pytest.mark.parametrize("codes,bits,fundamental", [
    (np.zeros(16), 12, 1),
    (np.array([0, 1, 2]), 12, 1),
    (np.ones(64) * np.nan, 12, 3),
    (np.ones(64) * 5000, 12, 3),
    (np.ones(64) * 100, 12, 0),
])
def test_invalid_inputs_rejected(codes, bits, fundamental):
    with pytest.raises(ValueError):
        analyze_adc_spectrum(codes, bits, fundamental)
