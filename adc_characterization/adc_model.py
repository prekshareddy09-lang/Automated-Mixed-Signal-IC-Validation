import numpy as np


class ADCModel:
    """Unipolar ADC model with static transition characterization."""

    def __init__(self, bits=12, vref=0.75):
        if not isinstance(bits, int) or isinstance(bits, bool) or bits < 1:
            raise ValueError("bits must be a positive integer")
        if not np.isfinite(vref) or vref <= 0:
            raise ValueError("vref must be finite and positive")

        self.bits = bits
        self.vref = float(vref)
        self.num_codes = 1 << bits
        self.lsb = self.vref / self.num_codes

    def convert(self, voltage):
        voltage = np.asarray(voltage, dtype=float)

        if not np.all(np.isfinite(voltage)):
            raise ValueError("Input voltage must be finite")
        if np.any((voltage < 0) | (voltage > self.vref)):
            raise ValueError("Input voltage outside ADC range")

        codes = np.floor(voltage / self.lsb).astype(int)
        codes = np.clip(codes, 0, self.num_codes - 1)
        return int(codes) if codes.ndim == 0 else codes

    def quantize(self, voltage):
        return np.asarray(self.convert(voltage)) * self.lsb

    def quantization_rms(self):
        return self.lsb / np.sqrt(12)

    def ideal_transitions(self):
        """Ideal internal transition voltages, from code 0 to 1 onward."""
        return np.arange(1, self.num_codes) * self.lsb

    def characterize(self, transitions):
        """
        Characterize measured internal transition voltages.

        Offset: first transition error.
        Gain: endpoint span error after offset correction.
        DNL: code-width error in LSB.
        INL: endpoint-fit transition residual in LSB.
        """
        t = np.asarray(transitions, dtype=float)
        ideal = self.ideal_transitions()

        if t.shape != ideal.shape:
            raise ValueError(
                f"Expected {len(ideal)} transitions, received {t.size}"
            )
        if not np.all(np.isfinite(t)):
            raise ValueError("Transitions must be finite")
        if np.any(np.diff(t) <= 0):
            raise ValueError("ADC transitions must be strictly increasing")
        if t[0] <= 0 or t[-1] >= self.vref:
            raise ValueError("Transitions must lie inside the ADC input range")

        offset_v = t[0] - ideal[0]
        ideal_span = ideal[-1] - ideal[0]
        actual_span = t[-1] - t[0]
        gain_v = actual_span - ideal_span

        # Endpoint line through the first and last measured transitions.
        fitted = t[0] + (t[-1] - t[0]) * (
            (ideal - ideal[0]) / ideal_span
        )
        inl = (t - fitted) / self.lsb

        # Include the two range endpoints to calculate all code widths.
        boundaries = np.concatenate(([0.0], t, [self.vref]))
        widths = np.diff(boundaries)
        dnl = widths / self.lsb - 1.0

        return {
            "offset_error_v": float(offset_v),
            "offset_error_lsb": float(offset_v / self.lsb),
            "gain_error_v": float(gain_v),
            "gain_error_lsb": float(gain_v / self.lsb),
            "inl_lsb": inl,
            "dnl_lsb": dnl,
            "max_inl_lsb": float(np.max(np.abs(inl))),
            "max_dnl_lsb": float(np.max(np.abs(dnl))),
            "missing_codes": np.flatnonzero(dnl <= -1.0).tolist(),
            "monotonic": bool(np.all(dnl > -1.0)),
        }
