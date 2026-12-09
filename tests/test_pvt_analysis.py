import itertools

from voltage_regulator import pvt_analysis as pvt


def test_all_27_pvt_combinations():
    combinations = list(itertools.product(
        pvt.PROCESS_CORNERS,
        pvt.VOLTAGE_CORNERS,
        pvt.TEMPERATURE_CORNERS,
    ))
    assert len(combinations) == 27


def test_nominal_corner_output():
    result = pvt.simulate_corner("TYPICAL", "NOMINAL", "ROOM")
    assert abs(result["output_voltage_V"] - 3.29) < 1e-9


def test_all_corner_outputs_are_finite():
    for process, voltage, temperature in itertools.product(
        pvt.PROCESS_CORNERS,
        pvt.VOLTAGE_CORNERS,
        pvt.TEMPERATURE_CORNERS,
    ):
        result = pvt.simulate_corner(process, voltage, temperature)
        assert 3.0 < result["output_voltage_V"] < 3.6


def test_corner_metadata():
    result = pvt.simulate_corner("FAST", "LOW", "COLD")
    assert result["process"] == "FAST"
    assert result["input_voltage_V"] == 4.5
    assert result["temperature_C"] == -40.0
    assert result["data_type"] == "BEHAVIORAL_MODELED_PVT_SCENARIO"


def test_pvt_report_generation(tmp_path, monkeypatch):
    monkeypatch.setattr(pvt, "REPORTS", tmp_path)

    summary = pvt.run_pvt_analysis()

    assert summary["total_conditions"] == 27
    assert summary["passed_conditions"] == 27
    assert summary["failed_conditions"] == 0
    assert summary["overall_status"] == "PASS"

    assert (tmp_path / "regulator_pvt_results.csv").exists()
    assert (tmp_path / "regulator_pvt_summary.json").exists()
    assert (tmp_path / "regulator_pvt_analysis.png").exists()
