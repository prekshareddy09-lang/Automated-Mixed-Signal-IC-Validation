# Automated Mixed-Signal IC Characterization and Silicon Validation Framework

## 1. Project objective

Develop a Python-based framework for automating mixed-signal IC
characterization workflows, simulation analysis, instrument communication,
and regression testing.

## 2. Implemented modules

### ADC characterization
- Configurable ADC resolution and reference voltage.
- Voltage-to-digital-code conversion.
- LSB and quantization-noise calculation.
- Offset, gain, DNL, and INL characterization.
- CSV, JSON, and graphical reports.

### Voltage regulator characterization
- Behavioral 3.3 V regulator model using ngspice.
- Input-voltage and load-current sweeps.
- Line and load regulation calculations.
- Load-transient droop and recovery analysis.
- CSV, JSON, and graphical reports.

### Instrumentation automation
- PyVISA-based SCPI communication interface.
- DMM voltage and current measurement commands.
- Oscilloscope frequency and peak-to-peak measurement commands.
- Simulated instrument backend for software testing.
- CSV and JSON measurement reports.

### Regression automation
- Sequential execution of all characterization modules.
- Automated Pytest execution.
- Individual execution logs.
- Consolidated regression summary.

## 3. Tools and technologies

- Python 3
- NumPy
- Pandas
- Matplotlib
- Pytest
- PyVISA
- ngspice
- SCPI
- Bash
- Git
- Ubuntu Linux

## 4. Validation status

The ADC model, behavioral regulator simulation, and simulated
instrumentation interface have individual automated tests.

The regression runner executes all modules and their tests.

## 5. Important limitations

- ADC transition data is synthetic.
- The regulator is a behavioral ngspice model, not a transistor-level IC.
- Instrument readings use a software simulator unless compatible
  physical instruments are connected.
- No physical silicon characterization has been performed as part
  of this implementation.

The framework demonstrates software-based characterization,
simulation, measurement automation architecture, and regression QA.

## Advanced ADC characterization

The advanced ADC model introduces configurable offset, gain, nonlinear
transition behavior and reproducible noise. It calculates DNL, endpoint-fit
INL, missing codes and monotonicity, and compares results against configurable
specification limits.

The model uses synthetic transition-level data. It is intended for software
validation and characterization workflow development, not as a replacement
for physical ADC measurements.
