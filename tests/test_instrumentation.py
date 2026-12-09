import pytest

from instrumentation.scpi_instruments import (
    SimulatedInstrument,
    create_instrument,
)
from instrumentation.run_instrument_automation import (
    read_measurement,
    run_automation,
)


def test_simulated_dmm_identity():
    dmm = create_instrument("DMM")
    assert "SIMULATED_DMM" in dmm.query("*IDN?")
    dmm.close()


def test_simulated_scope_identity():
    scope = create_instrument("SCOPE")
    assert "SIMULATED_SCOPE" in scope.query("*IDN?")
    scope.close()


def test_dmm_voltage_measurement():
    dmm = create_instrument("DMM")
    assert read_measurement(dmm, "MEAS:VOLT?") == pytest.approx(3.2985)
    dmm.close()


def test_scope_frequency_measurement():
    scope = create_instrument("SCOPE")
    assert read_measurement(scope, "MEAS:FREQ?") == pytest.approx(1e6)
    scope.close()


def test_invalid_instrument_type():
    with pytest.raises(ValueError):
        create_instrument("INVALID")


def test_unsupported_scpi_command():
    dmm = SimulatedInstrument("DMM")
    with pytest.raises(ValueError):
        dmm.query("INVALID?")
    dmm.close()


def test_closed_instrument_rejects_query():
    dmm = SimulatedInstrument("DMM")
    dmm.close()
    with pytest.raises(RuntimeError):
        dmm.query("*IDN?")


def test_automation_returns_four_measurements():
    dmm = create_instrument("DMM")
    scope = create_instrument("SCOPE")

    try:
        results = run_automation(dmm, scope)
        assert len(results) == 4
        assert {item["instrument"] for item in results} == {
            "DMM", "SCOPE"
        }
    finally:
        dmm.close()
        scope.close()


def test_instrument_timeout_configuration():
    dmm = create_instrument("DMM", timeout_ms=2000)
    assert dmm.timeout_ms == 2000
    dmm.close()


def test_invalid_timeout_rejected():
    with pytest.raises(ValueError):
        create_instrument("DMM", timeout_ms=0)


def test_scpi_error_queue():
    dmm = create_instrument("DMM")
    assert dmm.check_error() == '0,"No error"'
    dmm.close()


def test_simulated_write_history():
    dmm = SimulatedInstrument("DMM")
    dmm.write("CONF:VOLT:DC")
    assert "CONF:VOLT:DC" in dmm.write_history
    dmm.close()

import instrumentation.scpi_instruments as scpi


class FakeVisaDevice:
    def __init__(self):
        self.timeout = None
        self.closed = False
        self.writes = []
        self.query_error = None
        self.write_error = None

    def query(self, command):
        if self.query_error:
            raise self.query_error
        return '  MOCK,DEVICE,123,1.0  '

    def write(self, command):
        if self.write_error:
            raise self.write_error
        self.writes.append(command)
        return 1

    def close(self):
        self.closed = True


class FakeResourceManager:
    def __init__(self, device=None, open_error=None):
        self.device = device or FakeVisaDevice()
        self.open_error = open_error
        self.closed = False

    def open_resource(self, resource_name):
        if self.open_error:
            raise self.open_error
        return self.device

    def close(self):
        self.closed = True


def test_visa_successful_operations(monkeypatch):
    device = FakeVisaDevice()
    manager = FakeResourceManager(device)
    monkeypatch.setattr(scpi.pyvisa, "ResourceManager", lambda: manager)

    instrument = scpi.VisaInstrument("USB::MOCK", timeout_ms=2500)

    assert device.timeout == 2500
    assert instrument.query("*IDN?") == "MOCK,DEVICE,123,1.0"
    assert instrument.write("CONF:VOLT") == 1
    assert device.writes == ["CONF:VOLT"]

    instrument.close()
    instrument.close()
    assert device.closed
    assert manager.closed


def test_visa_connection_failure(monkeypatch):
    manager = FakeResourceManager(open_error=OSError("resource unavailable"))
    monkeypatch.setattr(scpi.pyvisa, "ResourceManager", lambda: manager)

    with pytest.raises(scpi.InstrumentError, match="Could not connect"):
        scpi.VisaInstrument("USB::BAD")

    assert manager.closed


def test_visa_resource_manager_failure(monkeypatch):
    def fail():
        raise OSError("VISA backend unavailable")

    monkeypatch.setattr(scpi.pyvisa, "ResourceManager", fail)

    with pytest.raises(scpi.InstrumentError, match="Could not connect"):
        scpi.VisaInstrument("USB::BAD")


def test_visa_query_failure(monkeypatch):
    device = FakeVisaDevice()
    device.query_error = OSError("query timeout")
    manager = FakeResourceManager(device)
    monkeypatch.setattr(scpi.pyvisa, "ResourceManager", lambda: manager)
    instrument = scpi.VisaInstrument("USB::MOCK")

    with pytest.raises(scpi.InstrumentError, match="SCPI query failed"):
        instrument.query("MEAS:VOLT?")

    instrument.close()


def test_visa_write_failure(monkeypatch):
    device = FakeVisaDevice()
    device.write_error = OSError("write timeout")
    manager = FakeResourceManager(device)
    monkeypatch.setattr(scpi.pyvisa, "ResourceManager", lambda: manager)
    instrument = scpi.VisaInstrument("USB::MOCK")

    with pytest.raises(scpi.InstrumentError, match="SCPI write failed"):
        instrument.write("CONF:VOLT")

    instrument.close()


def test_visa_closed_connection_rejects_operations(monkeypatch):
    device = FakeVisaDevice()
    manager = FakeResourceManager(device)
    monkeypatch.setattr(scpi.pyvisa, "ResourceManager", lambda: manager)
    instrument = scpi.VisaInstrument("USB::MOCK")
    instrument.close()

    with pytest.raises(scpi.InstrumentError, match="connection is closed"):
        instrument.query("*IDN?")
    with pytest.raises(scpi.InstrumentError, match="connection is closed"):
        instrument.write("CONF:VOLT")


def test_simulated_closed_connection_rejects_write():
    instrument = scpi.SimulatedInstrument("DMM")
    instrument.close()

    with pytest.raises(scpi.InstrumentError, match="connection is closed"):
        instrument.write("CONF:VOLT")


def test_create_instrument_uses_visa(monkeypatch):
    expected = object()
    calls = {}

    def fake_visa(resource_name, timeout_ms):
        calls["resource_name"] = resource_name
        calls["timeout_ms"] = timeout_ms
        return expected

    monkeypatch.setattr(scpi, "VisaInstrument", fake_visa)

    result = scpi.create_instrument(
        "DMM", resource="USB::MOCK", timeout_ms=3000
    )

    assert result is expected
    assert calls == {
        "resource_name": "USB::MOCK",
        "timeout_ms": 3000,
    }


def test_read_measurement_rejects_nan():
    class BadInstrument:
        def query(self, command):
            return "nan"

    with pytest.raises(ValueError, match="Invalid measurement"):
        read_measurement(BadInstrument(), "MEAS:VOLT?")


def test_read_measurement_rejects_invalid_number():
    class BadInstrument:
        def query(self, command):
            return "not-a-number"

    with pytest.raises(ValueError):
        read_measurement(BadInstrument(), "MEAS:VOLT?")


def test_automation_handles_error_queue_failure():
    class ErrorQueueInstrument(SimulatedInstrument):
        def check_error(self):
            raise RuntimeError("error queue unavailable")

    dmm = ErrorQueueInstrument("DMM")
    scope = ErrorQueueInstrument("SCOPE")

    try:
        results = run_automation(dmm, scope)
        assert len(results) == 4
        assert all(
            "ERROR_QUERY_UNAVAILABLE" in item["instrument_error_status"]
            for item in results
        )
    finally:
        dmm.close()
        scope.close()


@pytest.mark.parametrize(
    "arguments, expected_mode",
    [
        ([], "SIMULATED_INSTRUMENT_MEASUREMENTS"),
        (
            ["--dmm-resource", "USB::DMM"],
            "MIXED_SIMULATED_AND_REAL_INSTRUMENT_MEASUREMENTS",
        ),
        (
            [
                "--dmm-resource", "USB::DMM",
                "--scope-resource", "TCPIP::SCOPE",
            ],
            "REAL_INSTRUMENT_MEASUREMENTS",
        ),
    ],
)
def test_instrument_main_generates_reports(
    tmp_path, monkeypatch, arguments, expected_mode
):
    import json
    import instrumentation.run_instrument_automation as runner

    reports = tmp_path / "reports"
    reports.mkdir()
    monkeypatch.setattr(runner, "REPORTS", reports)
    monkeypatch.setattr(runner.sys, "argv", ["runner"] + arguments)

    created = []

    def fake_create(instrument_type, resource=None, timeout_ms=5000):
        instrument = SimulatedInstrument(
            instrument_type, timeout_ms=timeout_ms
        )
        created.append(instrument)
        return instrument

    monkeypatch.setattr(runner, "create_instrument", fake_create)

    runner.main()

    summary = json.loads(
        (reports / "instrument_summary.json").read_text()
    )
    assert summary["data_type"] == expected_mode
    assert summary["measurement_count"] == 4
    assert (reports / "instrument_measurements.csv").exists()
    assert all(instrument.closed for instrument in created)


def test_instrument_main_closes_dmm_if_scope_creation_fails(
    tmp_path, monkeypatch
):
    import instrumentation.run_instrument_automation as runner

    reports = tmp_path / "reports"
    reports.mkdir()
    monkeypatch.setattr(runner, "REPORTS", reports)
    monkeypatch.setattr(runner.sys, "argv", ["runner"])

    created = []

    def fake_create(instrument_type, resource=None, timeout_ms=5000):
        if instrument_type == "SCOPE":
            raise RuntimeError("scope connection failed")

        instrument = SimulatedInstrument(instrument_type)
        created.append(instrument)
        return instrument

    monkeypatch.setattr(runner, "create_instrument", fake_create)

    with pytest.raises(RuntimeError, match="scope connection failed"):
        runner.main()

    assert len(created) == 1
    assert created[0].closed


def test_visa_error_queue(monkeypatch):
    device = FakeVisaDevice()
    manager = FakeResourceManager(device)
    monkeypatch.setattr(scpi.pyvisa, "ResourceManager", lambda: manager)
    instrument = scpi.VisaInstrument("USB::MOCK")

    assert instrument.check_error() == "MOCK,DEVICE,123,1.0"
    instrument.close()


def test_visa_initialization_cleanup_handles_close_errors(monkeypatch):
    class DeviceWithCloseError(FakeVisaDevice):
        def __init__(self):
            self._timeout = None
            self.writes = []
            self.closed = False

        @property
        def timeout(self):
            return self._timeout

        @timeout.setter
        def timeout(self, value):
            raise OSError("timeout configuration failed")

        def close(self):
            raise OSError("device close failed")

    class ManagerWithCloseError(FakeResourceManager):
        def close(self):
            raise OSError("manager close failed")

    device = DeviceWithCloseError()
    manager = ManagerWithCloseError(device)
    monkeypatch.setattr(scpi.pyvisa, "ResourceManager", lambda: manager)

    with pytest.raises(scpi.InstrumentError, match="Could not connect"):
        scpi.VisaInstrument("USB::MOCK")
