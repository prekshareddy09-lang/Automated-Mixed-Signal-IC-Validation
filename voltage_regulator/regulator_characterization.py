import json
import re
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
REPORTS.mkdir(exist_ok=True)

NGSPICE = "ngspice"
VREG_NOMINAL = 3.3
ROUT = 0.10
COUT = 100e-6


def build_netlist(vin, load_current, output_file=None, transient=False):
    """Build a behavioral regulator simulation netlist."""
    rload = VREG_NOMINAL / load_current

    circuit = f"""
* Behavioral 3.3 V regulator characterization
VINPUT in 0 DC {vin}
BREG reg 0 V = {{3.3 + 0.02*(V(in)-5.0)}}
RREG reg out {ROUT}
COUT out 0 {COUT}
RLOAD out 0 {rload}
"""

    if transient:
        circuit += """
ILOAD out 0 PULSE(0 0.20 1m 1u 1u 2m 10m)
"""

    circuit += """
.control
set noaskquit
"""

    if transient:
        circuit += f"""
tran 1u 6m
set wr_singlescale
wrdata {output_file} v(out)
"""
    else:
        circuit += """
op
print v(out)
"""

    circuit += """
quit
.endc
.end
"""
    return circuit


def run_ngspice(netlist, filename):
    """Run ngspice and return its combined output."""
    netlist_path = REPORTS / filename
    netlist_path.write_text(netlist)

    process = subprocess.run(
        [NGSPICE, "-b", str(netlist_path)],
        capture_output=True,
        text=True,
        timeout=30,
    )

    output = process.stdout + "\n" + process.stderr

    if process.returncode != 0:
        raise RuntimeError(
            f"ngspice failed for {filename}:\n{output}"
        )

    if "Error" in output or "Error" in process.stderr:
        raise RuntimeError(
            f"ngspice reported an error for {filename}:\n{output}"
        )

    return output


def extract_operating_voltage(output):
    """Extract v(out) from ngspice operating-point output."""
    match = re.search(
        r"v\(out\)\s*=\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)",
        output,
        re.IGNORECASE,
    )

    if not match:
        raise ValueError(
            "Could not find v(out) in ngspice output:\n" + output
        )

    return float(match.group(1))


def simulate_operating_point(vin, load_current, filename):
    netlist = build_netlist(vin, load_current)
    output = run_ngspice(netlist, filename)
    return extract_operating_voltage(output)


def calculate_line_regulation(vout_low, vout_high, vin_low, vin_high):
    return (vout_high - vout_low) / (vin_high - vin_low)


def calculate_load_regulation(vout_light, vout_heavy,
                              current_light, current_heavy):
    return (vout_heavy - vout_light) / (
        current_heavy - current_light
    )


def main():
    print("\nVOLTAGE REGULATOR CHARACTERIZATION")
    print("=" * 45)

    # 1. Line regulation at constant 100 mA load.
    vin_values = [4.5, 5.0, 5.5]
    line_rows = []

    for vin in vin_values:
        vout = simulate_operating_point(
            vin, 0.10, f"line_{vin:.1f}V.cir"
        )
        line_rows.append({
            "input_voltage_V": vin,
            "output_voltage_V": vout,
            "load_current_A": 0.10,
        })

    line_df = pd.DataFrame(line_rows)
    line_df.to_csv(REPORTS / "regulator_line_regulation.csv",
                   index=False)

    line_reg = calculate_line_regulation(
        line_rows[0]["output_voltage_V"],
        line_rows[-1]["output_voltage_V"],
        vin_values[0],
        vin_values[-1],
    )

    # 2. Load regulation at 5 V input.
    load_values = [0.05, 0.10, 0.15, 0.20, 0.25]
    load_rows = []

    for current in load_values:
        vout = simulate_operating_point(
            5.0, current, f"load_{int(current*1000)}mA.cir"
        )
        load_rows.append({
            "input_voltage_V": 5.0,
            "load_current_A": current,
            "output_voltage_V": vout,
        })

    load_df = pd.DataFrame(load_rows)
    load_df.to_csv(REPORTS / "regulator_load_regulation.csv",
                   index=False)

    load_reg = calculate_load_regulation(
        load_rows[0]["output_voltage_V"],
        load_rows[-1]["output_voltage_V"],
        load_values[0],
        load_values[-1],
    )

    # 3. Load transient: 50 mA baseline plus 200 mA load step.
    transient_file = REPORTS / "regulator_transient.dat"
    transient_netlist = build_netlist(
        5.0, 0.05, transient_file, transient=True
    )

    run_ngspice(transient_netlist, "regulator_transient.cir")

    if not transient_file.exists():
        raise RuntimeError("ngspice did not generate transient data")

    data = np.loadtxt(transient_file)

    if data.ndim != 2 or data.shape[1] < 2:
        raise RuntimeError(
            "Unexpected transient data format: "
            f"{data.shape}"
        )

    time_s = data[:, 0]
    voltage_v = data[:, 1]

    if not np.all(np.isfinite(data)):
        raise RuntimeError("Transient data contains invalid values")

    # Analyze baseline, loaded interval, and recovery separately.
    baseline_mask = time_s < 0.9e-3
    loaded_mask = (time_s >= 1e-3) & (time_s < 3e-3)
    recovery_mask = time_s >= 3e-3
    final_mask = time_s >= 5.5e-3

    if not all(np.any(mask) for mask in
               [baseline_mask, loaded_mask, recovery_mask, final_mask]):
        raise RuntimeError("Transient simulation does not cover all analysis windows")

    baseline_voltage = float(np.mean(voltage_v[baseline_mask]))
    final_voltage = float(np.mean(voltage_v[final_mask]))

    loaded_voltage = voltage_v[loaded_mask]
    loaded_time = time_s[loaded_mask]
    minimum_voltage = float(np.min(loaded_voltage))
    maximum_voltage = float(np.max(loaded_voltage))

    droop_v = max(0.0, baseline_voltage - minimum_voltage)

    # Recovery is the first post-load sample within 1% of
    # the measured droop from the pre-step baseline.
    recovery_time_s = None
    recovery_indices = np.flatnonzero(recovery_mask)
    tolerance = max(droop_v * 0.01, 1e-6)

    for index in recovery_indices:
        if abs(voltage_v[index] - baseline_voltage) <= tolerance:
            recovery_time_s = float(time_s[index] - 3e-3)
            break

    transient_peak_to_peak_v = (
        max(baseline_voltage, maximum_voltage)
        - min(baseline_voltage, minimum_voltage)
    )

    transient_df = pd.DataFrame({
        "time_s": time_s,
        "output_voltage_V": voltage_v,
    })
    transient_df.to_csv(
        REPORTS / "regulator_transient.csv", index=False
    )

    # Summary
    summary = {
        "data_type": "BEHAVIORAL_NGSPICE_SIMULATION",
        "nominal_output_voltage_V": VREG_NOMINAL,
        "input_voltage_range_V": [4.5, 5.5],
        "load_current_range_A": [0.05, 0.25],
        "output_resistance_ohm": ROUT,
        "output_capacitance_F": COUT,
        "line_regulation_V_per_V": line_reg,
        "line_regulation_mV_per_V": line_reg * 1000,
        "load_regulation_V_per_A": load_reg,
        "load_regulation_mV_per_A": load_reg * 1000,
        "transient_final_voltage_V": final_voltage,
        "transient_baseline_voltage_V": baseline_voltage,
        "transient_minimum_voltage_V": minimum_voltage,
        "transient_maximum_voltage_V": maximum_voltage,
        "transient_peak_to_peak_V": transient_peak_to_peak_v,
        "transient_droop_mV": droop_v * 1000,
        "recovery_time_s": recovery_time_s,
    }

    with open(REPORTS / "regulator_summary.json", "w") as file:
        json.dump(summary, file, indent=4)

    pd.DataFrame([summary]).to_csv(
        REPORTS / "regulator_summary.csv", index=False
    )

    # Line regulation plot
    plt.figure(figsize=(8, 4))
    plt.plot(line_df["input_voltage_V"],
             line_df["output_voltage_V"], marker="o")
    plt.xlabel("Input voltage (V)")
    plt.ylabel("Output voltage (V)")
    plt.title("Regulator Line Regulation")
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(REPORTS / "regulator_line_regulation.png", dpi=160)
    plt.close()

    # Load regulation plot
    plt.figure(figsize=(8, 4))
    plt.plot(load_df["load_current_A"] * 1000,
             load_df["output_voltage_V"], marker="o")
    plt.xlabel("Load current (mA)")
    plt.ylabel("Output voltage (V)")
    plt.title("Regulator Load Regulation")
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(REPORTS / "regulator_load_regulation.png", dpi=160)
    plt.close()

    # Transient plot
    plt.figure(figsize=(9, 4))
    plt.plot(time_s * 1000, voltage_v)
    plt.xlabel("Time (ms)")
    plt.ylabel("Output voltage (V)")
    plt.title("Regulator Load Transient Response")
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(REPORTS / "regulator_transient.png", dpi=160)
    plt.close()

    print("\nCHARACTERIZATION RESULTS")
    print("-" * 45)
    for key, value in summary.items():
        print(f"{key}: {value}")

    print("\nGenerated regulator reports:")
    for path in sorted(REPORTS.glob("regulator_*")):
        if path.is_file():
            print(f"{path.name} ({path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
