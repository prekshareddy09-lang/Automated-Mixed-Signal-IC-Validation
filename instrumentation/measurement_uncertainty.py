import json
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
REPORTS.mkdir(exist_ok=True)

def calculate_uncertainty(samples):
    samples = np.asarray(samples, dtype=float)

    if samples.ndim != 1 or len(samples) < 2:
        raise ValueError("At least two samples required")

    if not np.all(np.isfinite(samples)):
        raise ValueError("Samples must be finite")

    count = len(samples)
    mean = float(np.mean(samples))
    std = float(np.std(samples, ddof=1))

    type_a = std / np.sqrt(count)
    accuracy_limit = 0.001 * abs(mean) + 0.002
    type_b_accuracy = accuracy_limit / np.sqrt(3)
    type_b_resolution = 0.001 / np.sqrt(12)

    combined = np.sqrt(
        type_a**2 + type_b_accuracy**2 + type_b_resolution**2
    )
    expanded = 2.0 * combined

    return {
        "sample_count": count,
        "mean_voltage_V": mean,
        "sample_standard_deviation_V": std,
        "type_a_standard_uncertainty_V": float(type_a),
        "type_b_accuracy_uncertainty_V": float(type_b_accuracy),
        "type_b_resolution_uncertainty_V": float(type_b_resolution),
        "combined_standard_uncertainty_V": float(combined),
        "coverage_factor": 2.0,
        "expanded_uncertainty_V": float(expanded),
        "lower_expanded_limit_V": mean - expanded,
        "upper_expanded_limit_V": mean + expanded,
        "data_type": "SYNTHETIC_MEASUREMENT_UNCERTAINTY_ANALYSIS",
        "model_limitation": "Simulated readings and illustrative instrument assumptions; not physical measurements."
    }

def run_uncertainty_analysis():
    rng = np.random.default_rng(42)
    samples = rng.normal(3.3, 0.002, 30)
    result = calculate_uncertainty(samples)

    pd.DataFrame({
        "sample_number": np.arange(1, 31),
        "measured_voltage_V": samples,
        "data_type": "SYNTHETIC"
    }).to_csv(REPORTS / "measurement_uncertainty_samples.csv", index=False)

    (REPORTS / "measurement_uncertainty_summary.json").write_text(
        json.dumps(result, indent=4)
    )

    plt.figure(figsize=(9, 5))
    plt.hist(samples, bins=10, edgecolor="black")
    plt.axvline(result["mean_voltage_V"], label="Mean")
    plt.axvline(result["lower_expanded_limit_V"], linestyle="--")
    plt.axvline(result["upper_expanded_limit_V"], linestyle="--")
    plt.xlabel("Voltage (V)")
    plt.ylabel("Frequency")
    plt.title("Measurement Uncertainty Analysis")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(REPORTS / "measurement_uncertainty.png", dpi=160)
    plt.close()

    print(json.dumps(result, indent=4))
    return result

if __name__ == "__main__":
    run_uncertainty_analysis()
