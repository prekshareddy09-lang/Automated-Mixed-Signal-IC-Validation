"""Run advanced non-ideal ADC characterization."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from adc_characterization.advanced_adc import AdvancedADC


def main():
    reports = ROOT / "reports"

    adc = AdvancedADC()
    result = adc.characterize()
    summary_path = adc.save_reports(result, reports)

    metrics = result["metrics"]

    print("\nADVANCED ADC CHARACTERIZATION")
    print("=" * 48)

    for key, value in metrics.items():
        if key == "specification_checks":
            print("\nSPECIFICATION CHECKS")
            for check, status in value.items():
                print(f"{check}: {'PASS' if status else 'FAIL'}")
        else:
            print(f"{key}: {value}")

    print("\n" + "=" * 48)
    print(f"Overall status: {metrics['overall_status']}")
    print(f"Report: {summary_path}")

    if metrics["overall_status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
