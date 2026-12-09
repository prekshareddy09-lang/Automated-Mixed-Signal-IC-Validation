"""Behavioral PVT corner analysis for the voltage regulator."""

import itertools
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
REPORTS.mkdir(exist_ok=True)

VREG_NOMINAL = 3.3
LOAD_CURRENT_A = 0.10

PROCESS_CORNERS = {
    "FAST": {"offset_V": 0.015, "resistance_factor": 0.90,
             "line_factor": 0.90},
    "TYPICAL": {"offset_V": 0.0, "resistance_factor": 1.0,
                "line_factor": 1.0},
    "SLOW": {"offset_V": -0.015, "resistance_factor": 1.10,
             "line_factor": 1.10},
}

VOLTAGE_CORNERS = {
    "LOW": 4.5,
    "NOMINAL": 5.0,
    "HIGH": 5.5,
}

TEMPERATURE_CORNERS = {
    "COLD": -40.0,
    "ROOM": 27.0,
    "HOT": 125.0,
}

BASE_OUTPUT_RESISTANCE_OHM = 0.10
BASE_LINE_COEFFICIENT_V_PER_V = 0.02
TEMPERATURE_COEFFICIENT_V_PER_C = -0.0002
RESISTANCE_TEMP_FACTOR_PER_C = 0.0005

# Illustrative behavioral-model acceptance window.
OUTPUT_MIN_V = 3.20
OUTPUT_MAX_V = 3.40


def simulate_corner(process, voltage_name, temperature_name):
    """Calculate one behavioral PVT operating point."""
    process_data = PROCESS_CORNERS[process]
    vin = VOLTAGE_CORNERS[voltage_name]
    temperature = TEMPERATURE_CORNERS[temperature_name]

    resistance = (
        BASE_OUTPUT_RESISTANCE_OHM
        * process_data["resistance_factor"]
        * (1 + RESISTANCE_TEMP_FACTOR_PER_C * (temperature - 27.0))
    )

    line_coefficient = (
        BASE_LINE_COEFFICIENT_V_PER_V
        * process_data["line_factor"]
    )

    internal_voltage = (
        VREG_NOMINAL
        + process_data["offset_V"]
        + line_coefficient * (vin - 5.0)
        + TEMPERATURE_COEFFICIENT_V_PER_C * (temperature - 27.0)
    )

    output_voltage = internal_voltage - LOAD_CURRENT_A * resistance

    return {
        "process": process,
        "voltage_corner": voltage_name,
        "input_voltage_V": vin,
        "temperature_corner": temperature_name,
        "temperature_C": temperature,
        "load_current_A": LOAD_CURRENT_A,
        "output_resistance_ohm": resistance,
        "output_voltage_V": output_voltage,
        "deviation_from_3v3_mV": (output_voltage - VREG_NOMINAL) * 1000,
        "status": (
            "PASS" if OUTPUT_MIN_V <= output_voltage <= OUTPUT_MAX_V
            else "FAIL"
        ),
        "data_type": "BEHAVIORAL_MODELED_PVT_SCENARIO",
    }


def run_pvt_analysis():
    rows = []

    for process, voltage, temperature in itertools.product(
        PROCESS_CORNERS,
        VOLTAGE_CORNERS,
        TEMPERATURE_CORNERS,
    ):
        rows.append(simulate_corner(process, voltage, temperature))

    dataframe = pd.DataFrame(rows)
    dataframe.to_csv(REPORTS / "regulator_pvt_results.csv", index=False)

    summary = {
        "data_type": "BEHAVIORAL_MODELED_PVT_ANALYSIS",
        "total_conditions": len(rows),
        "passed_conditions": int((dataframe["status"] == "PASS").sum()),
        "failed_conditions": int((dataframe["status"] == "FAIL").sum()),
        "minimum_output_voltage_V": float(
            dataframe["output_voltage_V"].min()
        ),
        "maximum_output_voltage_V": float(
            dataframe["output_voltage_V"].max()
        ),
        "output_acceptance_window_V": [OUTPUT_MIN_V, OUTPUT_MAX_V],
        "load_current_A": LOAD_CURRENT_A,
        "process_corners": list(PROCESS_CORNERS),
        "input_voltage_corners_V": list(VOLTAGE_CORNERS.values()),
        "temperature_corners_C": list(TEMPERATURE_CORNERS.values()),
        "overall_status": (
            "PASS" if (dataframe["status"] == "PASS").all() else "FAIL"
        ),
        "model_limitation": (
            "Illustrative behavioral model; not foundry PDK, "
            "transistor-level, or measured silicon characterization."
        ),
    }

    (REPORTS / "regulator_pvt_summary.json").write_text(
        json.dumps(summary, indent=4)
    )

    plt.figure(figsize=(10, 5))

    for process in PROCESS_CORNERS:
        subset = dataframe[dataframe["process"] == process]
        plt.scatter(
            subset["temperature_C"],
            subset["output_voltage_V"],
            label=process,
        )

    plt.axhline(OUTPUT_MIN_V, linestyle="--", label="Minimum limit")
    plt.axhline(OUTPUT_MAX_V, linestyle="--", label="Maximum limit")
    plt.xlabel("Temperature (°C)")
    plt.ylabel("Output voltage (V)")
    plt.title("Behavioral Regulator PVT Corner Analysis")
    plt.grid(True)
    plt.legend()
    plt.tight_layout()
    plt.savefig(REPORTS / "regulator_pvt_analysis.png", dpi=160)
    plt.close()

    print(json.dumps(summary, indent=4))
    print("\nPVT results: reports/regulator_pvt_results.csv")
    print("PVT plot: reports/regulator_pvt_analysis.png")

    return summary


if __name__ == "__main__":
    run_pvt_analysis()
