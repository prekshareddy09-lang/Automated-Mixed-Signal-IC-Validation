"""SCPI instrument abstraction with simulation and PyVISA backends."""

import pyvisa


class SimulatedInstrument:
    """Software instrument simulator; does not represent physical hardware."""

    def __init__(self, instrument_type):
        self.instrument_type = instrument_type
        self.closed = False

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
            raise RuntimeError("Instrument connection is closed")

        command = command.strip().upper()

        if command == "*IDN?":
            return f"OPENAI,SIMULATED_{self.instrument_type},001,1.0"

        if command in self.values[self.instrument_type]:
            return self.values[self.instrument_type][command]

        raise ValueError(f"Unsupported SCPI command: {command}")

    def write(self, command):
        if self.closed:
            raise RuntimeError("Instrument connection is closed")
        return None

    def close(self):
        self.closed = True


class VisaInstrument:
    """PyVISA connection to a real SCPI-compatible instrument."""

    def __init__(self, resource_name, timeout_ms=5000):
        self.rm = pyvisa.ResourceManager()
        self.instrument = self.rm.open_resource(resource_name)
        self.instrument.timeout = timeout_ms

    def query(self, command):
        return self.instrument.query(command).strip()

    def write(self, command):
        return self.instrument.write(command)

    def close(self):
        self.instrument.close()
        self.rm.close()


def create_instrument(instrument_type, resource=None):
    if instrument_type not in ("DMM", "SCOPE"):
        raise ValueError("instrument_type must be DMM or SCOPE")

    if resource:
        return VisaInstrument(resource)

    return SimulatedInstrument(instrument_type)
