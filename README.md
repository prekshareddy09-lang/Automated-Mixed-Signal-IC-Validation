# Automated Mixed-Signal IC Characterization and Silicon Validation Framework

## 1. Project Overview

A Python-based mixed-signal IC characterization and validation framework
developed to demonstrate automated testing, measurement workflows,
simulation-based characterization, embedded C driver validation and
regression testing.

The project combines ADC characterization, behavioral voltage-regulator
simulation, SCPI instrument automation, an embedded C ADC driver and
automated specification checking.

## 2. Project Modules

### 2.1 ADC Characterization

- ADC transfer-characteristic analysis.
- Offset and gain error estimation.
- Differential Non-Linearity (DNL).
- Integral Non-Linearity (INL).
- Missing-code and monotonicity analysis.
- CSV, JSON and graphical report generation.

### 2.2 Advanced ADC Characterization

Configurable non-ideal ADC model using synthetic transition-level data.

Features:
- Configurable ADC resolution and reference voltage.
- Offset and gain errors.
- Transition nonlinearity.
- Reproducible input-referred noise.
- DNL and endpoint-fit INL calculation.
- Missing-code and monotonicity detection.
- Configurable specification limits.
- Automatic PASS/FAIL evaluation.

Run:

    python scripts/run_advanced_adc_characterization.py

### 2.3 Voltage Regulator Characterization

Behavioral voltage-regulator simulation using ngspice.

Features:
- Line regulation analysis.
- Load regulation analysis.
- Transient response analysis.
- Output voltage droop and recovery evaluation.
- Automated CSV, JSON and graphical reports.

Run:

    python voltage_regulator/regulator_characterization.py

### 2.4 SCPI Instrument Automation

Instrument-control framework supporting simulated instruments and
optional PyVISA-based instrument communication.

Features:
- Digital multimeter measurement workflow.
- Oscilloscope measurement workflow.
- SCPI command execution.
- Measurement collection.
- CSV and JSON report generation.

Run using simulated instruments:

    python instrumentation/run_instrument_automation.py

Real instrument operation requires compatible hardware, VISA
connectivity, resource configuration and instrument-specific SCPI
command verification.

### 2.5 Embedded C ADC Driver

A generic, host-testable ADC driver implemented in C.

Features:
- ADC initialization.
- Conversion start.
- End-of-conversion status checking.
- Raw ADC data retrieval.
- ADC code-to-voltage conversion.
- Error handling.
- Host-side unit testing.

Run:

    bash embedded_c/run_tests.sh

The driver uses a generic register model and is not a
target-specific microcontroller implementation.

## 3. Automated Regression Framework

The integrated regression framework executes six validation stages:

1. ADC characterization.
2. Voltage-regulator characterization.
3. Instrument automation.
4. Embedded C ADC driver tests.
5. Advanced ADC characterization.
6. Python automated test suite.

Run the complete regression:

    python automation/run_regression.py

The regression framework records individual stage results and
generates a consolidated regression summary.

## 4. Environment

Development environment:

- Ubuntu 22.04.5 LTS
- Python 3.10.12
- GCC 11.4.0
- ngspice 36
- pytest
- Python virtual environment

Activate the virtual environment:

    source .venv/bin/activate

Run the Python test suite:

    python -m pytest -v

## 5. Reports and Outputs

Generated reports are stored in the reports/ directory.

Supported output formats:

- CSV: measurement and characterization data.
- JSON: structured summaries and regression results.
- PNG: characterization plots.
- LOG: regression-stage execution logs.

Important outputs include:

- ADC transfer characteristic and linearity reports.
- Advanced ADC transition, DNL and INL reports.
- Voltage-regulator line/load and transient reports.
- Instrument measurement reports.
- Integrated regression summary.

## 6. Current Verification Status

Latest recorded verification:

- Integrated regression: 6/6 stages passed.
- Python automated tests: 45 passed.
- Advanced ADC tests: 12 passed.

These results represent software tests and simulation-based
characterization in the documented development environment.

## 7. Important Technical Limitations

This project is a software and simulation-based validation framework.

- Advanced ADC transition data are synthetic.
- Voltage-regulator results are from a behavioral ngspice model.
- Instrument readings are simulated unless compatible physical
  instruments are connected and configured.
- The embedded C driver uses a generic register model.
- No physical silicon characterization or laboratory measurement
  is claimed.

Actual silicon validation requires a DUT, suitable evaluation
hardware, calibrated instruments, test procedures and measured data.

## 8. Project Documentation

See:

    docs/PROJECT_OVERVIEW.md

for project scope, methodology and technical limitations.
