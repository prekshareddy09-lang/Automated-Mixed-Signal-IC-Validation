"""Enhanced SCPI instrument abstraction with simulation and PyVISA backends."""

import pyvisa


class InstrumentError(RuntimeError):
    """Raised when instrument communication or operation fails."""


class SimulatedInstrument:
    """Software instrument simulator; does not represent physical hardware."""

    def __init__(self, instrument_type, timeout_ms=5000):
        self.instrument_type = instrument_type
        self.timeout_ms = timeout_ms
        self.closed = False
        self.write_history = []

        self.values = {
            "DMM": {
                "MEAS:VOLT?": "3.2985",
                "MEAS:CURR?": "0.102",
            },
            "SCOPE": {
                "MEAS:FREQ?": "1000000",
                "MEAS:VPP?": "0.250",
            },
        }

    def query(self, command):
        if self.closed:
            raise InstrumentError("Instrument connection is closed")

        command = command.strip().upper()

        if command == "*IDN?":
            return f"OPENAI,SIMULATED_{self.instrument_type},001,1.0"

        if command == "SYST:ERR?":
            return '0,"No error"'

        if command in self.values[self.instrument_type]:
            return self.values[self.instrument_type][command]

        raise ValueError(f"Unsupported SCPI command: {command}")

    def write(self, command):
        if self.closed:
            raise InstrumentError("Instrument connection is closed")

        self.write_history.append(command.strip())

    def check_error(self):
        return self.query("SYST:ERR?")

    def close(self):
        self.closed = True


class VisaInstrument:
    """PyVISA connection to a real SCPI-compatible instrument."""

    def __init__(self, resource_name, timeout_ms=5000):
        self.resource_name = resource_name
        self.timeout_ms = timeout_ms
        self.closed = False
        self.rm = None
        self.instrument = None

        try:
            self.rm = pyvisa.ResourceManager()
            self.instrument = self.rm.open_resource(resource_name)
            self.instrument.timeout = timeout_ms
        except Exception as exc:
            if self.instrument is not None:
                try:
                    self.instrument.close()
                except Exception:
                    pass
            if self.rm is not None:
                try:
                    self.rm.close()
                except Exception:
                    pass
            raise InstrumentError(
                f"Could not connect to instrument {resource_name}: {exc}"
            ) from exc

    def query(self, command):
        if self.closed:
            raise InstrumentError("Instrument connection is closed")

        try:
            return self.instrument.query(command).strip()
        except Exception as exc:
            raise InstrumentError(
                f"SCPI query failed ({command}): {exc}"
            ) from exc

    def write(self, command):
        if self.closed:
            raise InstrumentError("Instrument connection is closed")

        try:
            return self.instrument.write(command)
        except Exception as exc:
            raise InstrumentError(
                f"SCPI write failed ({command}): {exc}"
            ) from exc

    def check_error(self):
        return self.query("SYST:ERR?")

    def close(self):
        if self.closed:
            return

        try:
            if self.instrument is not None:
                self.instrument.close()
        finally:
            if self.rm is not None:
                self.rm.close()
            self.closed = True


def create_instrument(instrument_type, resource=None, timeout_ms=5000):
    instrument_type = instrument_type.upper()

    if instrument_type not in ("DMM", "SCOPE"):
        raise ValueError("instrument_type must be DMM or SCOPE")

    if not isinstance(timeout_ms, int) or timeout_ms <= 0:
        raise ValueError("timeout_ms must be a positive integer")

    if resource:
        return VisaInstrument(resource, timeout_ms)

    return SimulatedInstrument(instrument_type, timeout_ms)
