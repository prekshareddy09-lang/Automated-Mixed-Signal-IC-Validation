"""Enhanced automated SCPI instrument measurement and report generation."""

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
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                "instrument": name,
                "instrument_id": identity,
                "connection_status": "CONNECTED",
                "measurement": measurement,
                "scpi_command": command,
                "value": value,
                "unit": unit,
            })

        try:
            error_status = instrument.check_error()
        except Exception as exc:
            error_status = f"ERROR_QUERY_UNAVAILABLE: {exc}"

        for item in results:
            if item["instrument"] == name:
                item["instrument_error_status"] = error_status

    return results


def main():
    parser = argparse.ArgumentParser(
        description="Enhanced automated SCPI instrument characterization"
    )
    parser.add_argument(
        "--dmm-resource",
        help="PyVISA resource, e.g. USB0::...::INSTR",
    )
    parser.add_argument(
        "--scope-resource",
        help="PyVISA resource, e.g. TCPIP0::...::INSTR",
    )
    parser.add_argument(
        "--timeout-ms",
        type=int,
        default=5000,
        help="Instrument communication timeout in milliseconds",
    )
    args = parser.parse_args()

    if args.timeout_ms <= 0:
        parser.error("--timeout-ms must be a positive integer")

    dmm = None
    scope = None

    try:
        dmm = create_instrument(
            "DMM", args.dmm_resource, args.timeout_ms
        )
        scope = create_instrument(
            "SCOPE", args.scope_resource, args.timeout_ms
        )

        results = run_automation(dmm, scope)

    finally:
        if scope is not None:
            scope.close()
        if dmm is not None:
            dmm.close()

    df = pd.DataFrame(results)
    df.to_csv(REPORTS / "instrument_measurements.csv", index=False)

    if args.dmm_resource and args.scope_resource:
        data_type = "REAL_INSTRUMENT_MEASUREMENTS"
    elif args.dmm_resource or args.scope_resource:
        data_type = "MIXED_SIMULATED_AND_REAL_INSTRUMENT_MEASUREMENTS"
    else:
        data_type = "SIMULATED_INSTRUMENT_MEASUREMENTS"

    summary = {
        "data_type": data_type,
        "measurement_count": len(results),
        "timeout_ms": args.timeout_ms,
        "instruments": sorted(df["instrument"].unique().tolist()),
        "connection_status": "COMPLETED",
        "measurements": results,
        "model_limitation": (
            "Default readings are simulated. Real instrument operation "
            "requires compatible SCPI hardware, PyVISA resources, and "
            "instrument-specific command support."
        ),
    }

    with open(REPORTS / "instrument_summary.json", "w") as file:
        json.dump(summary, file, indent=4)

    print("\nENHANCED INSTRUMENT AUTOMATION COMPLETED")
    print("=" * 50)
    print(f"Data mode: {data_type}")
    print(f"Timeout: {args.timeout_ms} ms")
    print(df[[
        "instrument", "instrument_id", "measurement",
        "value", "unit", "connection_status"
    ]].to_string(index=False))

    print("\nGenerated reports:")
    print("reports/instrument_measurements.csv")
    print("reports/instrument_summary.json")


if __name__ == "__main__":
    main()
