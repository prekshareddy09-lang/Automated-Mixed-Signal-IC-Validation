"""Advanced non-ideal ADC characterization using synthetic data."""

from dataclasses import asdict, dataclass
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


@dataclass(frozen=True)
class ADCConfig:
    resolution_bits: int = 12
    reference_voltage: float = 0.75
    offset_error_lsb: float = 0.20
    gain_error_lsb: float = -0.50
    nonlinearity_amplitude_lsb: float = 0.15
    noise_rms_lsb: float = 0.03
    random_seed: int = 42


@dataclass(frozen=True)
class ADCSpecLimits:
    max_abs_offset_lsb: float = 1.0
    max_abs_gain_lsb: float = 1.0
    max_abs_dnl_lsb: float = 1.0
    max_abs_inl_lsb: float = 2.0
    max_noise_rms_lsb: float = 0.5


class AdvancedADC:
    """Generate and characterize a configurable non-ideal ADC."""

    def __init__(self, config=None, limits=None):
        self.config = config or ADCConfig()
        self.limits = limits or ADCSpecLimits()

        if not 1 <= self.config.resolution_bits <= 16:
            raise ValueError("Resolution must be between 1 and 16 bits.")

        if (
            not np.isfinite(self.config.reference_voltage)
            or self.config.reference_voltage <= 0
        ):
            raise ValueError("Reference voltage must be positive and finite.")

        if self.config.noise_rms_lsb < 0:
            raise ValueError("Noise RMS cannot be negative.")

        if self.config.nonlinearity_amplitude_lsb < 0:
            raise ValueError("Nonlinearity amplitude cannot be negative.")

        if not np.isfinite(self.config.offset_error_lsb):
            raise ValueError("Offset error must be finite.")

        if not np.isfinite(self.config.gain_error_lsb):
            raise ValueError("Gain error must be finite.")

        self.number_of_codes = 1 << self.config.resolution_bits
        self.maximum_code = self.number_of_codes - 1
        self.lsb = self.config.reference_voltage / self.number_of_codes

    def generate_transition_levels(self):
        """Generate synthetic ADC code-transition voltages."""

        rng = np.random.default_rng(self.config.random_seed)

        code = np.arange(1, self.number_of_codes, dtype=float)
        normalized = code / self.number_of_codes

        ideal = code * self.lsb

        offset = self.config.offset_error_lsb * self.lsb
        gain = (
            self.config.gain_error_lsb
            * self.lsb
            * normalized
        )

        nonlinear = (
            self.config.nonlinearity_amplitude_lsb
            * self.lsb
            * np.sin(2.0 * np.pi * 3.0 * normalized)
        )

        noise = (
            rng.normal(0.0, self.config.noise_rms_lsb, len(code))
            * self.lsb
        )

        transitions = ideal + offset + gain + nonlinear + noise

        return transitions, noise

    def characterize(self):
        transitions, noise = self.generate_transition_levels()

        # Include ideal converter endpoints for code-width calculation.
        edges = np.concatenate(([0.0], transitions, [
            self.config.reference_voltage
        ]))

        code_widths = np.diff(edges)

        dnl = (code_widths / self.lsb) - 1.0

        # Endpoint-fit INL.
        endpoint_line = np.linspace(
            transitions[0],
            transitions[-1],
            len(transitions)
        )

        inl = (transitions - endpoint_line) / self.lsb

        offset_error = (
            transitions[0] - self.lsb
        ) / self.lsb

        gain_error = (
            transitions[-1]
            - self.maximum_code * self.lsb
        ) / self.lsb - offset_error

        missing_codes = np.where(code_widths <= 0.0)[0]

        monotonic = bool(np.all(np.diff(edges) > 0.0))

        noise_rms_lsb = float(np.sqrt(np.mean(
            (noise / self.lsb) ** 2
        )))

        metrics = {
            "data_type": "SYNTHETIC_NON_IDEAL_ADC_SIMULATION",
            "resolution_bits": self.config.resolution_bits,
            "reference_voltage_V": self.config.reference_voltage,
            "number_of_codes": self.number_of_codes,
            "ideal_LSB_uV": self.lsb * 1e6,
            "offset_error_LSB": float(offset_error),
            "gain_error_LSB": float(gain_error),
            "noise_rms_LSB": noise_rms_lsb,
            "noise_rms_uV": noise_rms_lsb * self.lsb * 1e6,
            "maximum_absolute_DNL_LSB": float(np.max(np.abs(dnl))),
            "minimum_DNL_LSB": float(np.min(dnl)),
            "maximum_DNL_LSB": float(np.max(dnl)),
            "maximum_absolute_INL_LSB": float(np.max(np.abs(inl))),
            "missing_code_count": int(len(missing_codes)),
            "monotonic": monotonic,
        }

        checks = {
            "offset": (
                abs(offset_error)
                <= self.limits.max_abs_offset_lsb
            ),
            "gain": (
                abs(gain_error)
                <= self.limits.max_abs_gain_lsb
            ),
            "DNL": (
                np.max(np.abs(dnl))
                <= self.limits.max_abs_dnl_lsb
            ),
            "INL": (
                np.max(np.abs(inl))
                <= self.limits.max_abs_inl_lsb
            ),
            "noise": (
                noise_rms_lsb
                <= self.limits.max_noise_rms_lsb
            ),
            "monotonicity": monotonic,
            "missing_codes": len(missing_codes) == 0,
        }

        metrics["specification_checks"] = {
            name: bool(passed) for name, passed in checks.items()
        }

        metrics["overall_status"] = (
            "PASS" if all(checks.values()) else "FAIL"
        )

        return {
            "metrics": metrics,
            "transitions_V": transitions,
            "dnl_LSB": dnl,
            "inl_LSB": inl,
            "code_widths_V": code_widths,
            "missing_codes": missing_codes,
            "noise_samples_V": noise,
        }

    def save_reports(self, result, output_dir):
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        metrics = result["metrics"]

        summary_path = output_dir / "advanced_adc_summary.json"
        summary_path.write_text(
            json.dumps({
                "configuration": asdict(self.config),
                "specification_limits": asdict(self.limits),
                "results": metrics,
            }, indent=4)
        )

        np.savetxt(
            output_dir / "advanced_adc_dnl.csv",
            np.column_stack((
                np.arange(len(result["dnl_LSB"])),
                result["dnl_LSB"]
            )),
            delimiter=",",
            header="code,DNL_LSB",
            comments="",
            fmt=["%d", "%.8f"],
        )

        np.savetxt(
            output_dir / "advanced_adc_inl.csv",
            np.column_stack((
                np.arange(1, len(result["inl_LSB"]) + 1),
                result["inl_LSB"]
            )),
            delimiter=",",
            header="transition,INL_LSB",
            comments="",
            fmt=["%d", "%.8f"],
        )

        np.savetxt(
            output_dir / "advanced_adc_transition_levels.csv",
            np.column_stack((
                np.arange(1, len(result["transitions_V"]) + 1),
                result["transitions_V"]
            )),
            delimiter=",",
            header="transition,voltage_V",
            comments="",
            fmt=["%d", "%.12g"],
        )

        fig, axes = plt.subplots(2, 1, figsize=(11, 8))

        axes[0].plot(
            result["dnl_LSB"],
            linewidth=0.7,
            label="DNL"
        )
        axes[0].axhline(0.0, linestyle="--", linewidth=0.8)
        axes[0].axhline(1.0, linestyle=":", linewidth=0.8)
        axes[0].axhline(-1.0, linestyle=":", linewidth=0.8)
        axes[0].set_title("Advanced ADC Differential Nonlinearity")
        axes[0].set_xlabel("Output code")
        axes[0].set_ylabel("DNL (LSB)")
        axes[0].grid(True)
        axes[0].legend()

        axes[1].plot(
            np.arange(1, len(result["inl_LSB"]) + 1),
            result["inl_LSB"],
            linewidth=0.7,
            label="Endpoint-fit INL"
        )
        axes[1].axhline(0.0, linestyle="--", linewidth=0.8)
        axes[1].set_title("Advanced ADC Integral Nonlinearity")
        axes[1].set_xlabel("Transition")
        axes[1].set_ylabel("INL (LSB)")
        axes[1].grid(True)
        axes[1].legend()

        fig.tight_layout()
        fig.savefig(
            output_dir / "advanced_adc_linearity.png",
            dpi=160
        )
        plt.close(fig)

        return summary_path
