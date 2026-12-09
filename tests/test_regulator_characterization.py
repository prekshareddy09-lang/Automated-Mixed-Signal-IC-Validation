import numpy as np
import pytest

from voltage_regulator.regulator_characterization import (
    build_netlist,
    calculate_line_regulation,
    calculate_load_regulation,
    extract_operating_voltage,
)


def test_line_regulation_calculation():
    result = calculate_line_regulation(3.29, 3.31, 4.5, 5.5)
    assert result == pytest.approx(0.02)


def test_load_regulation_calculation():
    result = calculate_load_regulation(3.295, 3.275, 0.05, 0.25)
    assert result == pytest.approx(-0.1)


def test_extract_operating_voltage():
    output = "Operating Point\nv(out) = 3.290000e+00\n"
    assert extract_operating_voltage(output) == pytest.approx(3.29)


def test_extract_operating_voltage_rejects_missing_value():
    with pytest.raises(ValueError):
        extract_operating_voltage("No operating point found")


def test_netlist_contains_regulator_model():
    netlist = build_netlist(5.0, 0.1)
    assert "BREG" in netlist
    assert "RREG" in netlist
    assert "COUT" in netlist
    assert "RLOAD" in netlist


def test_transient_netlist_contains_load_step():
    netlist = build_netlist(
        5.0, 0.05, "/tmp/transient.dat", transient=True
    )
    assert "PULSE" in netlist
    assert "wrdata" in netlist
    assert "tran" in netlist
