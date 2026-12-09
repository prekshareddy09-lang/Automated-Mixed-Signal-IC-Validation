import sys
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from adc_characterization.adc_model import ADCModel

REPORTS = ROOT / "reports"
REPORTS.mkdir(exist_ok=True)

# ADC configuration
adc = ADCModel(bits=12, vref=0.75)
ideal = adc.ideal_transitions()
x = np.linspace(0.0, 1.0, len(ideal))

# Generate deterministic synthetic non-ideal ADC transitions.
offset_lsb = 0.20
gain_error_lsb = -0.50
span = ideal[-1] - ideal[0]
scale = (span + gain_error_lsb * adc.lsb) / span
distortion_lsb = 0.10 * np.sin(2 * np.pi * x)

measured = (
    ideal[0]
    + offset_lsb * adc.lsb
    + (ideal - ideal[0]) * scale
    + distortion_lsb * adc.lsb
)

# Characterize ADC
result = adc.characterize(measured)

summary = {
    "data_type": "SYNTHETIC_SIMULATION",
    "resolution_bits": adc.bits,
    "reference_voltage_V": adc.vref,
    "number_of_codes": adc.num_codes,
    "ideal_LSB_uV": adc.lsb * 1e6,
    "quantization_RMS_uV": adc.quantization_rms() * 1e6,
    "offset_error_V": result["offset_error_v"],
    "offset_error_LSB": result["offset_error_lsb"],
    "gain_error_V": result["gain_error_v"],
    "gain_error_LSB": result["gain_error_lsb"],
    "maximum_absolute_INL_LSB": result["max_inl_lsb"],
    "maximum_absolute_DNL_LSB": result["max_dnl_lsb"],
    "monotonic": result["monotonic"],
    "missing_code_count": len(result["missing_codes"]),
}

# Summary reports
pd.DataFrame([summary]).to_csv(
    REPORTS / "adc_summary.csv", index=False
)

with open(REPORTS / "adc_summary.json", "w") as f:
    json.dump(summary, f, indent=4)

# Transition-level INL report
pd.DataFrame({
    "transition_index": np.arange(1, adc.num_codes),
    "ideal_transition_V": ideal,
    "measured_transition_V": measured,
    "INL_LSB": result["inl_lsb"],
}).to_csv(REPORTS / "adc_inl_data.csv", index=False)

# Code-level DNL report
pd.DataFrame({
    "code": np.arange(adc.num_codes),
    "DNL_LSB": result["dnl_lsb"],
}).to_csv(REPORTS / "adc_dnl_data.csv", index=False)

# Transfer characteristic plot
plt.figure(figsize=(10, 5))
plt.plot(ideal * 1e3, np.arange(1, adc.num_codes),
         label="Ideal")
plt.plot(measured * 1e3, np.arange(1, adc.num_codes),
         label="Synthetic non-ideal")
plt.xlabel("Input voltage (mV)")
plt.ylabel("ADC transition code")
plt.title("12-bit ADC Transfer Characteristic")
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.savefig(REPORTS / "adc_transfer_characteristic.png", dpi=160)
plt.close()

# INL plot
plt.figure(figsize=(10, 4))
plt.plot(np.arange(1, adc.num_codes), result["inl_lsb"])
plt.axhline(0, linewidth=0.8)
plt.xlabel("Transition index")
plt.ylabel("INL (LSB)")
plt.title("ADC Integral Non-Linearity")
plt.grid(True)
plt.tight_layout()
plt.savefig(REPORTS / "adc_inl.png", dpi=160)
plt.close()

# DNL plot
plt.figure(figsize=(10, 4))
plt.plot(np.arange(adc.num_codes), result["dnl_lsb"])
plt.axhline(0, linewidth=0.8)
plt.axhline(-1, linestyle="--", linewidth=0.8)
plt.xlabel("ADC code")
plt.ylabel("DNL (LSB)")
plt.title("ADC Differential Non-Linearity")
plt.grid(True)
plt.tight_layout()
plt.savefig(REPORTS / "adc_dnl.png", dpi=160)
plt.close()

print("\nADC CHARACTERIZATION COMPLETED")
print("=" * 40)

for key, value in summary.items():
    print(f"{key}: {value}")

print("\nGenerated report files:")
for path in sorted(REPORTS.iterdir()):
    if path.is_file() and path.name.startswith("adc_"):
        print(f"  {path.name} ({path.stat().st_size} bytes)")
