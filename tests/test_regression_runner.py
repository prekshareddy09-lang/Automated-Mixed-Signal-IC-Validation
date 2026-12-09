import json
import subprocess
from types import SimpleNamespace

import pytest

import automation.run_regression as regression


def setup_runner(tmp_path, monkeypatch, stages):
    reports = tmp_path / "reports"
    logs = reports / "regression_logs"
    logs.mkdir(parents=True)

    monkeypatch.setattr(regression, "ROOT", tmp_path)
    monkeypatch.setattr(regression, "REPORTS", reports)
    monkeypatch.setattr(regression, "LOGS", logs)
    monkeypatch.setattr(regression, "STAGES", stages)

    return reports, logs


def test_regression_all_stages_pass(tmp_path, monkeypatch):
    stages = [
        ("Stage A", ["command-a"]),
        ("Stage B", ["command-b"]),
    ]
    reports, logs = setup_runner(tmp_path, monkeypatch, stages)

    monkeypatch.setattr(
        regression.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(
            returncode=0, stdout="success", stderr=""
        ),
    )

    regression.main()

    summary = json.loads(
        (reports / "regression_summary.json").read_text()
    )
    assert summary["overall_status"] == "PASS"
    assert summary["completed_stages"] == 2
    assert summary["passed_stages"] == 2
    assert (logs / "stage_1.log").exists()
    assert (logs / "stage_2.log").exists()


def test_regression_stops_after_failed_stage(tmp_path, monkeypatch):
    stages = [
        ("Stage A", ["command-a"]),
        ("Stage B", ["command-b"]),
    ]
    reports, logs = setup_runner(tmp_path, monkeypatch, stages)
    calls = []

    def fake_run(command, **kwargs):
        calls.append(command)
        return SimpleNamespace(
            returncode=1,
            stdout="stage output",
            stderr="stage error",
        )

    monkeypatch.setattr(regression.subprocess, "run", fake_run)

    with pytest.raises(SystemExit) as error:
        regression.main()

    assert error.value.code == 1
    assert len(calls) == 1

    summary = json.loads(
        (reports / "regression_summary.json").read_text()
    )
    assert summary["overall_status"] == "FAIL"
    assert summary["failed_stages"] == 1
    assert "stage output" in (logs / "stage_1.log").read_text()


def test_regression_handles_timeout(tmp_path, monkeypatch):
    stages = [("Slow Stage", ["slow-command"])]
    reports, logs = setup_runner(tmp_path, monkeypatch, stages)

    def fake_run(command, **kwargs):
        raise subprocess.TimeoutExpired(
            command,
            timeout=180,
            output="partial output",
            stderr="partial error",
        )

    monkeypatch.setattr(regression.subprocess, "run", fake_run)

    with pytest.raises(SystemExit) as error:
        regression.main()

    assert error.value.code == 1

    summary = json.loads(
        (reports / "regression_summary.json").read_text()
    )
    assert summary["stages"][0]["return_code"] == 124
    log = (logs / "stage_1.log").read_text()
    assert "Stage timed out." in log
    assert "partial output" in log
