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


import json
import voltage_regulator.regulator_characterization as regulator


def test_run_ngspice_success(monkeypatch, tmp_path):
    class Result:
        returncode = 0
        stdout = "Simulation completed"
        stderr = ""

    monkeypatch.setattr(regulator, "REPORTS", tmp_path)
    monkeypatch.setattr(
        regulator.subprocess, "run",
        lambda *args, **kwargs: Result()
    )

    output = regulator.run_ngspice("test netlist", "test.cir")

    assert "Simulation completed" in output
    assert (tmp_path / "test.cir").exists()


def test_run_ngspice_failure(monkeypatch, tmp_path):
    class Result:
        returncode = 1
        stdout = ""
        stderr = "Simulation failed"

    monkeypatch.setattr(regulator, "REPORTS", tmp_path)
    monkeypatch.setattr(
        regulator.subprocess, "run",
        lambda *args, **kwargs: Result()
    )

    with pytest.raises(RuntimeError, match="ngspice failed"):
        regulator.run_ngspice("test netlist", "failure.cir")


def test_regulator_main_generates_reports(monkeypatch, tmp_path):
    monkeypatch.setattr(regulator, "REPORTS", tmp_path)

    def fake_operating_point(vin, current, filename):
        return 3.3 + 0.02 * (vin - 5.0) - 0.10 * (current - 0.10)

    monkeypatch.setattr(
        regulator, "simulate_operating_point", fake_operating_point
    )

    def fake_ngspice(netlist, filename):
        time_s = np.linspace(0, 0.006, 601)
        voltage = np.full_like(time_s, 3.3)
        voltage[(time_s >= 0.001) & (time_s < 0.003)] = 3.28
        np.savetxt(
            tmp_path / "regulator_transient.dat",
            np.column_stack((time_s, voltage))
        )
        return "Simulation completed"

    monkeypatch.setattr(regulator, "run_ngspice", fake_ngspice)

    regulator.main()

    expected_files = [
        "regulator_line_regulation.csv",
        "regulator_load_regulation.csv",
        "regulator_transient.csv",
        "regulator_summary.json",
        "regulator_summary.csv",
        "regulator_line_regulation.png",
        "regulator_load_regulation.png",
        "regulator_transient.png",
    ]

    for filename in expected_files:
        assert (tmp_path / filename).exists()

    with open(tmp_path / "regulator_summary.json") as file:
        summary = json.load(file)

    assert summary["data_type"] == "BEHAVIORAL_NGSPICE_SIMULATION"
    assert summary["transient_droop_mV"] > 0
    assert summary["recovery_time_s"] is not None


def test_run_ngspice_rejects_error_in_output(monkeypatch, tmp_path):
    class Result:
        returncode = 0
        stdout = "Error: convergence failed"
        stderr = ""

    monkeypatch.setattr(regulator, "REPORTS", tmp_path)
    monkeypatch.setattr(
        regulator.subprocess, "run", lambda *args, **kwargs: Result()
    )

    with pytest.raises(RuntimeError, match="ngspice reported an error"):
        regulator.run_ngspice("test netlist", "error_output.cir")


def test_simulate_operating_point_calls_ngspice(monkeypatch):
    monkeypatch.setattr(
        regulator, "build_netlist",
        lambda vin, current: "mock netlist"
    )
    monkeypatch.setattr(
        regulator, "run_ngspice",
        lambda netlist, filename: "v(out) = 3.25"
    )

    result = regulator.simulate_operating_point(5.0, 0.1, "test.cir")
    assert result == pytest.approx(3.25)


def _run_regulator_with_bad_transient(tmp_path, monkeypatch, mode):
    monkeypatch.setattr(regulator, "REPORTS", tmp_path)
    monkeypatch.setattr(
        regulator, "simulate_operating_point",
        lambda vin, current, filename: 3.3
    )

    def fake_ngspice(netlist, filename):
        output_file = tmp_path / "regulator_transient.dat"

        if mode == "missing":
            return "Simulation completed"

        if mode == "shape":
            np.savetxt(output_file, [[0.0, 3.3]])
            return "Simulation completed"

        if mode == "nonfinite":
            time_s = np.linspace(0, 0.006, 601)
            voltage = np.full_like(time_s, 3.3)
            voltage[10] = np.nan
        elif mode == "windows":
            time_s = np.linspace(0, 0.0005, 50)
            voltage = np.full_like(time_s, 3.3)

        np.savetxt(output_file, np.column_stack((time_s, voltage)))
        return "Simulation completed"

    monkeypatch.setattr(regulator, "run_ngspice", fake_ngspice)


def test_main_rejects_missing_transient_file(tmp_path, monkeypatch):
    _run_regulator_with_bad_transient(tmp_path, monkeypatch, "missing")

    with pytest.raises(RuntimeError, match="did not generate transient data"):
        regulator.main()


def test_main_rejects_invalid_transient_shape(tmp_path, monkeypatch):
    _run_regulator_with_bad_transient(tmp_path, monkeypatch, "shape")

    with pytest.raises(RuntimeError, match="Unexpected transient data format"):
        regulator.main()


def test_main_rejects_nonfinite_transient_data(tmp_path, monkeypatch):
    _run_regulator_with_bad_transient(tmp_path, monkeypatch, "nonfinite")

    with pytest.raises(RuntimeError, match="invalid values"):
        regulator.main()


def test_main_rejects_missing_analysis_windows(tmp_path, monkeypatch):
    _run_regulator_with_bad_transient(tmp_path, monkeypatch, "windows")

    with pytest.raises(RuntimeError, match="does not cover all analysis windows"):
        regulator.main()
