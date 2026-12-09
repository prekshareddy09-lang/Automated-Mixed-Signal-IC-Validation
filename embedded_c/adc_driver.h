#ifndef ADC_DRIVER_H
#define ADC_DRIVER_H

#include <stdint.h>

typedef struct {
    volatile uint32_t CR;
    volatile uint32_t SR;
    volatile uint32_t DR;
} adc_registers_t;

typedef enum {
    ADC_OK = 0,
    ADC_ERROR_INVALID_ARGUMENT,
    ADC_ERROR_INVALID_CONFIGURATION,
    ADC_ERROR_NOT_ENABLED,
    ADC_ERROR_NOT_READY,
    ADC_ERROR_OUT_OF_RANGE
} adc_status_t;

typedef struct {
    volatile adc_registers_t *registers;
    float reference_voltage;
    uint8_t resolution_bits;
    uint32_t maximum_code;
} adc_device_t;

#define ADC_CR_ENABLE       (1U << 0)
#define ADC_CR_START        (1U << 1)
#define ADC_SR_EOC          (1U << 0)

adc_status_t adc_init(
    adc_device_t *device,
    volatile adc_registers_t *registers,
    float reference_voltage,
    uint8_t resolution_bits
);

adc_status_t adc_start_conversion(adc_device_t *device);

adc_status_t adc_read_raw(
    adc_device_t *device,
    uint32_t *raw_code
);

adc_status_t adc_code_to_voltage(
    const adc_device_t *device,
    uint32_t raw_code,
    float *voltage
);

adc_status_t adc_read_voltage(
    adc_device_t *device,
    float *voltage
);

#endif
