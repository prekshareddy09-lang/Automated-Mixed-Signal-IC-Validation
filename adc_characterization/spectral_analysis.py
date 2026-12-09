"""FFT-based dynamic performance analysis for ADC output codes."""

import numpy as np


def analyze_adc_spectrum(codes, bits, fundamental_bin, harmonic_count=5):
    """
    Calculate SNR, SNDR, THD, SFDR and ENOB from ADC output codes.

    Use a coherent input tone and rectangular window for best accuracy.
    Harmonic bins are excluded from SNR but included in SNDR.
    """

    if not isinstance(bits, int) or isinstance(bits, bool) or bits < 2:
        raise ValueError("bits must be an integer >= 2")

    if not isinstance(fundamental_bin, int) or isinstance(fundamental_bin, bool):
        raise ValueError("fundamental_bin must be an integer")

    if not isinstance(harmonic_count, int) or isinstance(harmonic_count, bool) or harmonic_count < 1:
        raise ValueError("harmonic_count must be a positive integer")

    samples = np.asarray(codes, dtype=float)

    if samples.ndim != 1 or len(samples) < 32:
        raise ValueError("codes must be a 1D array with at least 32 samples")

    if not np.all(np.isfinite(samples)):
        raise ValueError("codes must contain finite values")

    if np.any(samples < 0) or np.any(samples > (1 << bits) - 1):
        raise ValueError("ADC codes are outside the configured resolution")

    if fundamental_bin < 1 or fundamental_bin >= len(samples) // 2:
        raise ValueError("fundamental_bin must be between 1 and Nyquist")

    if not np.allclose(samples, np.round(samples)):
        raise ValueError("ADC codes must be integer-valued")

    samples = samples - np.mean(samples)
    spectrum = np.fft.rfft(samples)
    power = np.abs(spectrum) ** 2

    nyquist_bin = len(samples) // 2
    fundamental_power = power[fundamental_bin]

    if fundamental_power <= 0:
        raise ValueError("Fundamental signal power is zero")

    harmonic_bins = set()
    for harmonic in range(2, harmonic_count + 1):
        bin_index = (harmonic * fundamental_bin) % len(samples)
        if bin_index > nyquist_bin:
            bin_index = len(samples) - bin_index
        if bin_index != 0 and bin_index != fundamental_bin:
            harmonic_bins.add(bin_index)

    excluded = {0, fundamental_bin} | harmonic_bins
    noise_bins = [i for i in range(len(power)) if i not in excluded]
    distortion_bins = [i for i in range(len(power)) if i != 0 and i != fundamental_bin]

    noise_power = float(np.sum(power[noise_bins]))
    distortion_power = float(np.sum(power[list(harmonic_bins)])) if harmonic_bins else 0.0
    noise_distortion_power = float(np.sum(power[distortion_bins]))

    tiny = np.finfo(float).tiny

    snr_db = 10.0 * np.log10(fundamental_power / max(noise_power, tiny))
    sndr_db = 10.0 * np.log10(
        fundamental_power / max(noise_distortion_power, tiny)
    )
    thd_db = 10.0 * np.log10(
        max(distortion_power, tiny) / fundamental_power
    )

    spur_bins = [i for i in distortion_bins if i != 0]
    largest_spur = float(np.max(power[spur_bins])) if spur_bins else tiny
    sfdr_db = 10.0 * np.log10(fundamental_power / max(largest_spur, tiny))

    enob = (sndr_db - 1.76) / 6.02

    return {
        "data_type": "ADC_CODE_SPECTRAL_ANALYSIS",
        "resolution_bits": bits,
        "sample_count": len(samples),
        "fundamental_bin": fundamental_bin,
        "harmonic_count": harmonic_count,
        "SNR_dB": float(snr_db),
        "SNDR_dB": float(sndr_db),
        "THD_dB": float(thd_db),
        "SFDR_dB": float(sfdr_db),
        "ENOB_bits": float(enob),
    }
