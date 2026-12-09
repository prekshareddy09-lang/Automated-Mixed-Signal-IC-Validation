import runpy
import sys
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

import automation.run_regression as regression
import instrumentation.measurement_uncertainty as uncertainty
import instrumentation.run_instrument_automation as instrument_runner
import voltage_regulator.monte_carlo as monte_carlo
import voltage_regulator.pvt_analysis as pvt
import voltage_regulator.regulator_characterization as regulator


def test_regression_script_entrypoint(monkeypatch):
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(
            returncode=0, stdout="success", stderr=""
        ),
    )

    runpy.run_path(regression.__file__, run_name="__main__")


def test_uncertainty_script_entrypoint():
    runpy.run_path(uncertainty.__file__, run_name="__main__")


def test_instrument_runner_rejects_nonpositive_timeout(monkeypatch):
    monkeypatch.setattr(
        sys, "argv",
        ["run_instrument_automation.py", "--timeout-ms", "0"],
    )

    with pytest.raises(SystemExit) as error:
        instrument_runner.main()

    assert error.value.code == 2


def test_instrument_runner_script_entrypoint(monkeypatch):
    monkeypatch.setattr(
        sys, "argv", ["run_instrument_automation.py"]
    )

    runpy.run_path(instrument_runner.__file__, run_name="__main__")


def test_monte_carlo_script_entrypoint():
    runpy.run_path(monte_carlo.__file__, run_name="__main__")


def test_pvt_script_entrypoint():
    runpy.run_path(pvt.__file__, run_name="__main__")


def test_regulator_script_entrypoint():
    runpy.run_path(regulator.__file__, run_name="__main__")
