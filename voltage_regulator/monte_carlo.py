"""Illustrative behavioral regulator Monte Carlo analysis."""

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

TRIALS = 1000
RANDOM_SEED = 42
VREG_NOMINAL = 3.3
VIN_NOMINAL = 5.0
LOAD_CURRENT_A = 0.10
TEMPERATURE_C = 27.0

OFFSET_SIGMA_V = 0.005
RESISTANCE_NOMINAL_OHM = 0.10
RESISTANCE_SIGMA_FRACTION = 0.05
LINE_COEFFICIENT_NOMINAL = 0.02
LINE_SIGMA_FRACTION = 0.05
INPUT_VOLTAGE_SIGMA_V = 0.05

OUTPUT_MIN_V = 3.20
OUTPUT_MAX_V = 3.40


def run_monte_carlo():
    rng = np.random.default_rng(RANDOM_SEED)

    offset = rng.normal(0, OFFSET_SIGMA_V, TRIALS)
    resistance = rng.normal(
        RESISTANCE_NOMINAL_OHM,
        RESISTANCE_NOMINAL_OHM * RESISTANCE_SIGMA_FRACTION,
        TRIALS,
    )
    line_coefficient = rng.normal(
        LINE_COEFFICIENT_NOMINAL,
        LINE_COEFFICIENT_NOMINAL * LINE_SIGMA_FRACTION,
        TRIALS,
    )
    input_voltage = rng.normal(
        VIN_NOMINAL, INPUT_VOLTAGE_SIGMA_V, TRIALS
    )

    if np.any(resistance <= 0):
        raise RuntimeError("Non-positive resistance generated")

    output_voltage = (
        VREG_NOMINAL
        + offset
        + line_coefficient * (input_voltage - VIN_NOMINAL)
        - LOAD_CURRENT_A * resistance
    )

    status = np.where(
        (output_voltage >= OUTPUT_MIN_V)
        & (output_voltage <= OUTPUT_MAX_V),
        "PASS",
        "FAIL",
    )

    df = pd.DataFrame({
        "trial": np.arange(1, TRIALS + 1),
        "input_voltage_V": input_voltage,
        "reference_offset_V": offset,
        "output_resistance_ohm": resistance,
        "line_coefficient_V_per_V": line_coefficient,
        "output_voltage_V": output_voltage,
        "status": status,
        "data_type": "SYNTHETIC_BEHAVIORAL_MONTE_CARLO",
    })
    df.to_csv(REPORTS / "regulator_monte_carlo_results.csv", index=False)

    passed = int(np.sum(status == "PASS"))
    summary = {
        "data_type": "SYNTHETIC_BEHAVIORAL_MONTE_CARLO",
        "trials": TRIALS,
        "random_seed": RANDOM_SEED,
        "nominal_input_voltage_V": VIN_NOMINAL,
        "input_voltage_sigma_V": INPUT_VOLTAGE_SIGMA_V,
        "nominal_load_current_A": LOAD_CURRENT_A,
        "temperature_C": TEMPERATURE_C,
        "mean_output_voltage_V": float(np.mean(output_voltage)),
        "standard_deviation_V": float(np.std(output_voltage, ddof=1)),
        "minimum_output_voltage_V": float(np.min(output_voltage)),
        "maximum_output_voltage_V": float(np.max(output_voltage)),
        "percentile_1_V": float(np.percentile(output_voltage, 1)),
        "percentile_50_V": float(np.percentile(output_voltage, 50)),
        "percentile_99_V": float(np.percentile(output_voltage, 99)),
        "acceptance_window_V": [OUTPUT_MIN_V, OUTPUT_MAX_V],
        "passed_trials": passed,
        "failed_trials": TRIALS - passed,
        "yield_percent": passed / TRIALS * 100,
        "model_variations": {
            "reference_offset_sigma_V": OFFSET_SIGMA_V,
            "resistance_sigma_fraction": RESISTANCE_SIGMA_FRACTION,
            "line_coefficient_sigma_fraction": LINE_SIGMA_FRACTION,
            "input_voltage_sigma_V": INPUT_VOLTAGE_SIGMA_V,
        },
        "model_limitation": (
            "Illustrative synthetic distributions; not measured process "
            "statistics, foundry Monte Carlo, or silicon characterization."
        ),
    }

    (REPORTS / "regulator_monte_carlo_summary.json").write_text(
        json.dumps(summary, indent=4)
    )

    plt.figure(figsize=(9, 5))
    plt.hist(output_voltage, bins=35, edgecolor="black")
    plt.axvline(OUTPUT_MIN_V, linestyle="--", label="Minimum limit")
    plt.axvline(OUTPUT_MAX_V, linestyle="--", label="Maximum limit")
    plt.axvline(VREG_NOMINAL, linestyle=":", label="Nominal target")
    plt.xlabel("Output voltage (V)")
    plt.ylabel("Number of trials")
    plt.title("Regulator Monte Carlo Output Distribution")
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(REPORTS / "regulator_monte_carlo_histogram.png", dpi=160)
    plt.close()

    print(json.dumps(summary, indent=4))
    print("Generated Monte Carlo reports:")
    print("reports/regulator_monte_carlo_results.csv")
    print("reports/regulator_monte_carlo_summary.json")
    print("reports/regulator_monte_carlo_histogram.png")
    return summary


if __name__ == "__main__":
    run_monte_carlo()
