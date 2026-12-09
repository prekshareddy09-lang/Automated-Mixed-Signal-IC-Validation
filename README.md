# Automated Mixed-Signal IC Characterization and Silicon Validation Framework

A Python-based framework demonstrating automated mixed-signal characterization, simulation-based validation, SCPI instrument-control workflows, embedded C driver testing and regression automation.

The project is structured around reusable validation modules that generate measurement data, evaluate specifications and produce reports.

> **Project scope:** This is a software and simulation-based validation framework. Synthetic ADC data, behavioral circuit simulation and simulated instrument readings are used. No physical silicon characterization or laboratory measurements are claimed.

## Project Architecture

```mermaid
flowchart TB
    A["Mixed-Signal Validation Framework"]
    A --> B["ADC Characterization"]
    A --> C["Advanced ADC Characterization"]
    A --> D["Voltage Regulator Characterization"]
    A --> E["SCPI Instrument Automation"]
    A --> F["Embedded C ADC Driver"]

    B --> G["Central Regression Automation"]
    C --> G
    D --> G
    E --> G
    F --> G

    G --> H["Python Test Suite"]
    G --> I["PASS / FAIL Evaluation"]
    G --> J["Execution Logs"]

    B --> K["CSV / JSON / PNG Reports"]
    C --> K
    D --> K
    E --> K
    G --> L["Regression Summary"]
```

## Technical Modules

### 1. ADC Characterization

Implements ADC transfer-characteristic analysis and static performance evaluation.

- Configurable ADC resolution and reference voltage.
- Voltage-to-digital-code conversion.
- Least Significant Bit (LSB) calculation.
- Quantization-noise estimation.
- Offset and gain error analysis.
- Differential Non-Linearity (DNL).
- Integral Non-Linearity (INL).
- Missing-code detection.
- Monotonicity analysis.
- CSV, JSON and graphical report generation.

### 2. Advanced ADC Characterization

A configurable non-ideal ADC model using synthetic transition-level data.

- Offset and gain error injection.
- Transition nonlinearity modelling.
- Reproducible input-referred noise.
- Transition-level analysis.
- DNL and endpoint-fit INL calculation.
- Missing-code and monotonicity checks.
- Configurable specification limits.
- Automatic PASS/FAIL evaluation.

### 3. Voltage Regulator Characterization

Behavioral 3.3 V regulator simulation using ngspice.

- Input-voltage sweep.
- Load-current sweep.
- Line regulation calculation.
- Load regulation calculation.
- Load-transient response.
- Output-voltage droop analysis.
- Recovery-time evaluation.
- CSV, JSON and graphical reports.

### 4. SCPI Instrument Automation

Instrument-control architecture supporting simulated instruments and optional PyVISA communication.

- Digital multimeter measurement workflow.
- Voltage and current measurement commands.
- Oscilloscope measurement workflow.
- Frequency and peak-to-peak voltage measurements.
- SCPI command execution.
- Measurement collection and report generation.
- Simulated backend for software testing.

Physical instrument operation requires compatible hardware, VISA connectivity, configured resource addresses and instrument-specific SCPI command verification.

### 5. Embedded C ADC Driver

A generic, host-testable ADC driver implemented in C.

- ADC initialization.
- Conversion start operation.
- End-of-conversion status checking.
- Raw ADC data retrieval.
- ADC code-to-voltage conversion.
- Error handling.
- Host-side C unit testing.

The driver uses a generic register model and is not a target-specific microcontroller peripheral implementation.

## Characterization Results

The following results are from the generated simulation reports.

### Advanced ADC Results

| Parameter | Result |
|---|---:|
| Resolution | 12 bits |
| Reference voltage | 0.75 V |
| Ideal LSB | 183.105 µV |
| Offset error | 0.20971 LSB |
| Gain error | -0.49372 LSB |
| Noise RMS | 0.02992 LSB |
| Maximum absolute DNL | 0.28401 LSB |
| Maximum absolute INL | 0.26207 LSB |
| Missing codes | 0 |
| Monotonicity | PASS |
| Specification checks | PASS |

### ADC Characterization Plots

**Transfer Characteristic**

![ADC Transfer Characteristic](reports/adc_transfer_characteristic.png)

**Differential Non-Linearity (DNL)**

![ADC DNL](reports/adc_dnl.png)

**Integral Non-Linearity (INL)**

![ADC INL](reports/adc_inl.png)

**Advanced ADC Linearity**

![Advanced ADC Linearity](reports/advanced_adc_linearity.png)

### Voltage Regulator Results

Behavioral ngspice simulation of a nominal 3.3 V regulator.

| Parameter | Result |
|---|---:|
| Input voltage range | 4.5–5.5 V |
| Load current range | 50–250 mA |
| Line regulation | 19.94 mV/V |
| Load regulation | -99.1 mV/A |
| Transient droop | 19.97 mV |
| Recovery time | 48.2 µs |

**Line Regulation**

![Regulator Line Regulation](reports/regulator_line_regulation.png)

**Load Regulation**

![Regulator Load Regulation](reports/regulator_load_regulation.png)

**Transient Response**

![Regulator Transient Response](reports/regulator_transient.png)

### Instrument Automation

The simulated instrument backend generated four measurement records:

- DMM voltage: 3.2985 V
- DMM current: 0.102 A
- Oscilloscope frequency: 1 MHz
- Oscilloscope peak-to-peak voltage: 0.250 V

These are simulated readings, not physical instrument measurements.

## Automated Regression and Verification

The integrated regression runner executes six stages:

1. ADC characterization.
2. Voltage regulator characterization.
3. SCPI instrument automation.
4. Embedded C ADC driver tests.
5. Advanced ADC characterization.
6. Python automated test suite.

### Latest Recorded Verification

| Verification | Result |
|---|---:|
| Regression stages passed | 6/6 |
| Python tests passed | 45 |
| Advanced ADC tests passed | 12 |
| Embedded C host tests passed | 10 |
| Overall regression status | PASS |

The recorded regression summary is available at `reports/regression_summary.json`.

## Technology Stack

| Category | Technologies |
|---|---|
| Programming | Python, Embedded C, Bash |
| Numerical analysis | NumPy, SciPy |
| Data processing | Pandas |
| Visualization | Matplotlib |
| Testing | Pytest, GCC |
| Circuit simulation | ngspice |
| Instrument communication | SCPI, PyVISA |
| Operating system | Ubuntu 22.04.5 LTS |
| Version control | Git, GitHub |

## Repository Structure

```text
MIXED_SIGNAL_VALIDATION/
├── adc_characterization/
│   ├── adc_model.py
│   └── advanced_adc.py
├── automation/
│   └── run_regression.py
├── docs/
│   └── PROJECT_OVERVIEW.md
├── embedded_c/
│   ├── adc_driver.c
│   ├── adc_driver.h
│   ├── test_adc_driver.c
│   └── run_tests.sh
├── instrumentation/
│   ├── scpi_instruments.py
│   └── run_instrument_automation.py
├── reports/
│   ├── regression_logs/
│   ├── adc and regulator reports
│   ├── instrument reports
│   └── characterization plots
├── scripts/
│   ├── run_adc_characterization.py
│   └── run_advanced_adc_characterization.py
├── tests/
│   ├── test_adc_model.py
│   ├── test_advanced_adc.py
│   ├── test_instrumentation.py
│   └── test_regulator_characterization.py
├── voltage_regulator/
│   └── regulator_characterization.py
├── .gitignore
└── README.md
```

## Installation and Execution

### Prerequisites

- Ubuntu 22.04 or compatible Linux distribution.
- Python 3.10 or later.
- GCC compiler.
- ngspice.
- Git.

Install system dependencies:

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip gcc ngspice git
```

### Clone the repository

```bash
git clone https://github.com/prekshareddy09-lang/Automated-Mixed-Signal-IC-Validation.git

cd Automated-Mixed-Signal-IC-Validation
```

### Create and activate a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Install Python dependencies

```bash
python -m pip install numpy scipy pandas matplotlib pytest pyvisa pyvisa-py
```

### Execute individual modules

ADC characterization:

```bash
python scripts/run_adc_characterization.py
```

Advanced ADC characterization:

```bash
python scripts/run_advanced_adc_characterization.py
```

Voltage regulator characterization:

```bash
python voltage_regulator/regulator_characterization.py
```

Instrument automation using the simulated backend:

```bash
python instrumentation/run_instrument_automation.py
```

Embedded C driver tests:

```bash
bash embedded_c/run_tests.sh
```

### Execute the complete regression

```bash
python automation/run_regression.py
```

### Execute Python unit tests

```bash
python -m pytest -v
```

Generated reports and regression logs are stored in the `reports/` directory.

## Simulation Versus Physical Silicon Validation

It is important to distinguish the implemented workflows from actual laboratory characterization.

| Project component | Current implementation |
|---|---|
| Basic ADC characterization | Synthetic simulation data |
| Advanced ADC characterization | Configurable non-ideal synthetic ADC model |
| Voltage regulator | Behavioral ngspice simulation |
| Instrumentation | Simulated instruments by default; optional PyVISA interface |
| Embedded C ADC driver | Generic host-testable register model |
| Regression framework | Executable software automation and testing |

### What is not claimed

- No physical DUT measurements.
- No transistor-level regulator implementation.
- No target-specific MCU peripheral driver.
- No verified communication with physical DMM or oscilloscope hardware.

Actual silicon characterization would require a device under test, suitable evaluation hardware, calibrated instruments, defined test conditions and physical measurement data.

## Future Extensions

Potential directions for extending the framework include:

- Hardware-in-the-loop characterization.
- Target-specific ADC driver integration.
- Physical DMM and oscilloscope connectivity.
- Automated test sequencing and instrument configuration.
- Temperature and supply-voltage corner testing.
- Measurement traceability and enhanced validation reporting.

## Documentation

See [`docs/PROJECT_OVERVIEW.md`](docs/PROJECT_OVERVIEW.md) for the project objective, architecture, methodology, validation results and technical limitations.

## Author

Developed as a mixed-signal characterization and validation automation portfolio project.

**Focus areas:** ADC characterization, analog validation workflows, SCPI instrumentation, embedded C, Python automation and regression testing.

---

## 🏆 Test Coverage

### Detailed Coverage Report

![Detailed Python Coverage Report](docs/images/coverage-report.webp)


![Coverage](https://img.shields.io/badge/Statement_Coverage-100%25-brightgreen?style=for-the-badge) ![Tests](https://img.shields.io/badge/Tests-121_Passed-success?style=for-the-badge)

| Metric | Result |
|---|---:|
| Tests passed | **121** |
| Statements measured | **712** |
| Statements covered | **712** |
| Missed statements | **0** |
| Statement coverage | **100%** |

*Verified using pytest and Coverage.py. This is statement coverage, not branch coverage.*

