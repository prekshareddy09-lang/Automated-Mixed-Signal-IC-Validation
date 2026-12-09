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


def test_spectral_analysis_rejects_invalid_bits():
    with pytest.raises(ValueError, match="bits"):
        analyze_adc_spectrum(np.arange(64), 1, 5)


def test_spectral_analysis_rejects_boolean_fundamental_bin():
    with pytest.raises(ValueError, match="fundamental_bin"):
        analyze_adc_spectrum(np.arange(64), 12, True)


def test_spectral_analysis_rejects_invalid_harmonic_count():
    with pytest.raises(ValueError, match="harmonic_count"):
        analyze_adc_spectrum(np.arange(64), 12, 5, 0)


def test_spectral_analysis_rejects_fractional_codes():
    codes = np.arange(64, dtype=float)
    codes[10] += 0.25

    with pytest.raises(ValueError, match="integer-valued"):
        analyze_adc_spectrum(codes, 12, 5)


def test_spectral_analysis_rejects_zero_fundamental_power():
    codes = np.full(64, 100.0)

    with pytest.raises(ValueError, match="Fundamental signal power"):
        analyze_adc_spectrum(codes, 12, 5)


def test_spectral_analysis_folds_harmonics_above_nyquist():
    sample_count = 64
    index = np.arange(sample_count)
    codes = np.round(
        2048 + 1000 * np.sin(2 * np.pi * 5 * index / sample_count)
    )

    result = analyze_adc_spectrum(
        codes, bits=12, fundamental_bin=5, harmonic_count=7
    )

    assert result["sample_count"] == sample_count
    assert result["harmonic_count"] == 7
