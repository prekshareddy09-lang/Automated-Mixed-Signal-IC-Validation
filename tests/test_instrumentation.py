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
