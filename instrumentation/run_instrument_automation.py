"""Automated instrument measurement and report generation."""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from instrumentation.scpi_instruments import create_instrument

REPORTS = ROOT / "reports"
REPORTS.mkdir(exist_ok=True)


def read_measurement(instrument, command):
    value = float(instrument.query(command))

    if not pd.notna(value):
        raise ValueError(f"Invalid measurement for {command}")

    return value


def run_automation(dmm, scope):
    results = []

    instruments = [
        ("DMM", dmm, [
            ("Voltage", "MEAS:VOLT?", "V"),
            ("Current", "MEAS:CURR?", "A"),
        ]),
        ("SCOPE", scope, [
            ("Frequency", "MEAS:FREQ?", "Hz"),
            ("Peak-to-peak voltage", "MEAS:VPP?", "V"),
        ]),
    ]

    for name, instrument, measurements in instruments:
        identity = instrument.query("*IDN?")

        for measurement, command, unit in measurements:
            value = read_measurement(instrument, command)

            results.append({
                "timestamp_utc": datetime.now(
                    timezone.utc
                ).isoformat(),
                "instrument": name,
                "instrument_id": identity,
                "measurement": measurement,
                "scpi_command": command,
                "value": value,
                "unit": unit,
            })

    return results


def main():
    parser = argparse.ArgumentParser(
        description="Automated SCPI instrument characterization"
    )
    parser.add_argument(
        "--dmm-resource",
        help="PyVISA resource, e.g. USB0::...::INSTR",
    )
    parser.add_argument(
        "--scope-resource",
        help="PyVISA resource, e.g. TCPIP0::...::INSTR",
    )
    args = parser.parse_args()

    dmm = create_instrument("DMM", args.dmm_resource)
    scope = create_instrument("SCOPE", args.scope_resource)

    try:
        results = run_automation(dmm, scope)
    finally:
        dmm.close()
        scope.close()

    df = pd.DataFrame(results)
    df.to_csv(REPORTS / "instrument_measurements.csv", index=False)

    summary = {
        "data_type": (
            "REAL_INSTRUMENT_MEASUREMENTS"
            if args.dmm_resource or args.scope_resource
            else "SIMULATED_INSTRUMENT_MEASUREMENTS"
        ),
        "measurement_count": len(results),
        "instruments": sorted(df["instrument"].unique().tolist()),
        "measurements": results,
    }

    with open(REPORTS / "instrument_summary.json", "w") as file:
        json.dump(summary, file, indent=4)

    print("\nINSTRUMENT AUTOMATION COMPLETED")
    print("=" * 45)
    print(df[["instrument", "measurement", "value", "unit"]].to_string(
        index=False
    ))
    print("\nGenerated reports:")
    print("reports/instrument_measurements.csv")
    print("reports/instrument_summary.json")


if __name__ == "__main__":
    main()
