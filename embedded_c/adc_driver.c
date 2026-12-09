#include "adc_driver.h"

#include <math.h>
#include <stddef.h>

adc_status_t adc_init(
    adc_device_t *device,
    volatile adc_registers_t *registers,
    float reference_voltage,
    uint8_t resolution_bits
) {
    if (device == NULL || registers == NULL) {
        return ADC_ERROR_INVALID_ARGUMENT;
    }

    if (!isfinite(reference_voltage) ||
        reference_voltage <= 0.0f ||
        resolution_bits == 0 ||
        resolution_bits > 16) {
        return ADC_ERROR_INVALID_CONFIGURATION;
    }

    device->registers = registers;
    device->reference_voltage = reference_voltage;
    device->resolution_bits = resolution_bits;
    device->maximum_code = (1U << resolution_bits) - 1U;

    registers->CR = ADC_CR_ENABLE;
    registers->SR = 0U;
    registers->DR = 0U;

    return ADC_OK;
}

adc_status_t adc_start_conversion(adc_device_t *device) {
    if (device == NULL || device->registers == NULL) {
        return ADC_ERROR_INVALID_ARGUMENT;
    }

    if ((device->registers->CR & ADC_CR_ENABLE) == 0U) {
        return ADC_ERROR_NOT_ENABLED;
    }

    device->registers->CR |= ADC_CR_START;

    return ADC_OK;
}

adc_status_t adc_read_raw(
    adc_device_t *device,
    uint32_t *raw_code
) {
    if (device == NULL ||
        device->registers == NULL ||
        raw_code == NULL) {
        return ADC_ERROR_INVALID_ARGUMENT;
    }

    if ((device->registers->CR & ADC_CR_ENABLE) == 0U) {
        return ADC_ERROR_NOT_ENABLED;
    }

    if ((device->registers->SR & ADC_SR_EOC) == 0U) {
        return ADC_ERROR_NOT_READY;
    }

    *raw_code = device->registers->DR & device->maximum_code;

    /*
     * Generic register-model behavior:
     * Reading the result clears the simulated EOC flag.
     * Actual MCU peripherals may use different flag-clearing rules.
     */
    device->registers->SR &= ~ADC_SR_EOC;

    return ADC_OK;
}

adc_status_t adc_code_to_voltage(
    const adc_device_t *device,
    uint32_t raw_code,
    float *voltage
) {
    if (device == NULL ||
        device->registers == NULL ||
        voltage == NULL) {
        return ADC_ERROR_INVALID_ARGUMENT;
    }

    if (raw_code > device->maximum_code) {
        return ADC_ERROR_OUT_OF_RANGE;
    }

    /*
     * Ideal unipolar ADC conversion:
     * Voltage = Code * Vref / (2^N - 1)
     *
     * This is a normalized software conversion model.
     * A specific ADC may require a different transfer equation.
     */
    *voltage =
        ((float)raw_code * device->reference_voltage) /
        (float)device->maximum_code;

    return ADC_OK;
}

adc_status_t adc_read_voltage(
    adc_device_t *device,
    float *voltage
) {
    uint32_t raw_code = 0U;
    adc_status_t status;

    if (voltage == NULL) {
        return ADC_ERROR_INVALID_ARGUMENT;
    }

    status = adc_read_raw(device, &raw_code);

    if (status != ADC_OK) {
        return status;
    }

    return adc_code_to_voltage(device, raw_code, voltage);
}
