"""Run the complete mixed-signal validation regression."""

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
LOGS = REPORTS / "regression_logs"
LOGS.mkdir(parents=True, exist_ok=True)

STAGES = [
    ("ADC characterization", [
        sys.executable, "scripts/run_adc_characterization.py"
    ]),
    ("Regulator characterization", [
        sys.executable, "voltage_regulator/regulator_characterization.py"
    ]),
    ("Instrument automation", [
        sys.executable, "instrumentation/run_instrument_automation.py"
    ]),
    ("Embedded C ADC driver", [
        "bash", "embedded_c/run_tests.sh"
    ]),
    ("Advanced ADC characterization", [
        sys.executable, "scripts/run_advanced_adc_characterization.py"
    ]),
    ("ADC spectral characterization", [
        sys.executable, "scripts/run_adc_spectral_analysis.py"
    ]),
    ("Regulator PVT corner analysis", [
        sys.executable, "-m", "voltage_regulator.pvt_analysis"
    ]),
    ("Regulator Monte Carlo analysis", [
        sys.executable, "-m", "voltage_regulator.monte_carlo"
    ]),
    ("Measurement uncertainty analysis", [
        sys.executable, "-m", "instrumentation.measurement_uncertainty"
    ]),
    ("Python automated test suite", [
        sys.executable, "-m", "pytest", "-v"
    ]),
]


def main():
    results = []

    print("\nMIXED-SIGNAL IC VALIDATION REGRESSION")
    print("=" * 55)

    for index, (stage, command) in enumerate(STAGES, start=1):
        print(f"\n[{index}/{len(STAGES)}] Running: {stage}")

        try:
            process = subprocess.run(
                command,
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=180,
                check=False,
            )

            return_code = process.returncode
            stdout = process.stdout
            stderr = process.stderr

        except subprocess.TimeoutExpired as error:
            return_code = 124
            stdout = error.stdout or ""
            stderr = (error.stderr or "") + "\nStage timed out."

        log_text = (
            f"COMMAND: {' '.join(command)}\n"
            f"RETURN CODE: {return_code}\n\n"
            f"STDOUT:\n{stdout}\n"
            f"STDERR:\n{stderr}\n"
        )

        log_path = LOGS / f"stage_{index}.log"
        log_path.write_text(log_text)

        passed = return_code == 0

        results.append({
            "stage": stage,
            "status": "PASS" if passed else "FAIL",
            "return_code": return_code,
            "log_file": str(log_path.relative_to(ROOT)),
        })

        print(f"Status: {'PASS' if passed else 'FAIL'}")

        if not passed:
            print(stdout[-3000:])
            print(stderr[-3000:])
            break

    passed_count = sum(
        item["status"] == "PASS" for item in results
    )

    summary = {
        "project": (
            "Automated Mixed-Signal IC Characterization "
            "and Silicon Validation Framework"
        ),
        "execution_type": "SIMULATION_AND_SOFTWARE_REGRESSION",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "total_stages": len(STAGES),
        "completed_stages": len(results),
        "passed_stages": passed_count,
        "failed_stages": len(results) - passed_count,
        "overall_status": (
            "PASS" if passed_count == len(STAGES) else "FAIL"
        ),
        "stages": results,
    }

    summary_path = REPORTS / "regression_summary.json"
    summary_path.write_text(json.dumps(summary, indent=4))

    print("\n" + "=" * 55)
    print("REGRESSION SUMMARY")
    print("=" * 55)

    for item in results:
        print(f'{item["stage"]}: {item["status"]}')

    print(f'\nOverall status: {summary["overall_status"]}')
    print(f"Summary: {summary_path}")

    if summary["overall_status"] != "PASS":
        sys.exit(1)


if __name__ == "__main__":
    main()
