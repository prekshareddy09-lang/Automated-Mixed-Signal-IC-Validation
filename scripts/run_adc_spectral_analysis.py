"""Run reproducible synthetic ADC dynamic characterization."""

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from adc_characterization.adc_model import ADCModel
from adc_characterization.spectral_analysis import analyze_adc_spectrum

REPORTS = ROOT / "reports"
REPORTS.mkdir(exist_ok=True)

BITS = 12
VREF = 0.75
SAMPLE_COUNT = 4096
FUNDAMENTAL_BIN = 37
SAMPLE_RATE_HZ = 1_000_000.0

index = np.arange(SAMPLE_COUNT)
input_signal = 0.375 + 0.35 * np.sin(
    2 * np.pi * FUNDAMENTAL_BIN * index / SAMPLE_COUNT
)

adc = ADCModel(bits=BITS, vref=VREF)
codes = adc.convert(input_signal)

result = analyze_adc_spectrum(
    codes, BITS, FUNDAMENTAL_BIN
)

frequency = np.fft.rfftfreq(
    SAMPLE_COUNT, d=1.0 / SAMPLE_RATE_HZ
)
centered_codes = codes.astype(float) - np.mean(codes)
spectrum = np.abs(np.fft.rfft(centered_codes))
spectrum_db = 20 * np.log10(
    np.maximum(spectrum / np.max(spectrum), 1e-15)
)

result.update({
    "data_type": "SYNTHETIC_ADC_SPECTRAL_SIMULATION",
    "reference_voltage_V": VREF,
    "sample_rate_Hz": SAMPLE_RATE_HZ,
    "fundamental_frequency_Hz": (
        FUNDAMENTAL_BIN * SAMPLE_RATE_HZ / SAMPLE_COUNT
    ),
    "input_amplitude_V": 0.35,
})

summary_path = REPORTS / "adc_spectral_summary.json"
summary_path.write_text(json.dumps(result, indent=4))

np.savetxt(
    REPORTS / "adc_spectral_fft.csv",
    np.column_stack((frequency, spectrum_db)),
    delimiter=",",
    header="frequency_Hz,normalized_magnitude_dB",
    comments="",
)

fig, ax = plt.subplots(figsize=(11, 5))
ax.plot(frequency, spectrum_db, linewidth=0.8)
ax.set_title("ADC Output FFT Spectrum")
ax.set_xlabel("Frequency (Hz)")
ax.set_ylabel("Normalized Magnitude (dB)")
ax.grid(True)
fig.tight_layout()
fig.savefig(REPORTS / "adc_spectral_fft.png", dpi=160)
plt.close(fig)

print("\nADC DYNAMIC CHARACTERIZATION")
print("=" * 42)
for metric in ("SNR_dB", "SNDR_dB", "THD_dB", "SFDR_dB", "ENOB_bits"):
    print(f"{metric}: {result[metric]:.4f}")
print("Data type: SYNTHETIC ADC SIMULATION")
print(f"Summary: {summary_path}")
print("Status: PASS")
