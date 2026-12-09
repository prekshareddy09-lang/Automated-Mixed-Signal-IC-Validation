# Automated Mixed-Signal IC Characterization and Silicon Validation Framework

A Python-based project demonstrating ADC characterization, behavioral
voltage-regulator simulation, SCPI instrumentation automation, and
automated regression testing.

## Environment

Ubuntu 22.04, Python 3, ngspice, and the project virtual environment.

## Activate environment

```bash
source .venv/bin/activate
```

## Run individual modules

```bash
python scripts/run_adc_characterization.py
python voltage_regulator/regulator_characterization.py
python instrumentation/run_instrument_automation.py
```

## Run complete regression

```bash
python automation/run_regression.py
```

## Run tests separately

```bash
python -m pytest -v
```

## Reports

Generated CSV, JSON, and PNG files are stored in `reports/`.
Regression execution logs are stored in `reports/regression_logs/`.

See `docs/PROJECT_OVERVIEW.md` for project scope and limitations.

## Advanced ADC characterization

The advanced ADC module models configurable non-ideal behavior using
synthetic transition-level data.

Supported parameters:

- ADC resolution and reference voltage.
- Offset and gain error.
- Harmonic transition nonlinearity.
- Reproducible input-referred noise.
- DNL and endpoint-fit INL.
- Missing-code and monotonicity checks.
- Configurable specification limits and automatic PASS/FAIL.

Run independently:

```bash
python scripts/run_advanced_adc_characterization.py
```

Generated files include advanced ADC summary JSON, transition-level CSV,
DNL CSV, INL CSV and a linearity plot.

All advanced ADC transition data are synthetic simulation results.
They are not physical ADC measurements.
