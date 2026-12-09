#include "adc_driver.h"

#include <math.h>
#include <stdio.h>

static int tests_passed = 0;
static int tests_failed = 0;

#define CHECK(condition, description)                 \
    do {                                               \
        if (condition) {                               \
            printf("[PASS] %s\n", description);        \
            tests_passed++;                            \
        } else {                                       \
            printf("[FAIL] %s\n", description);        \
            tests_failed++;                            \
        }                                              \
    } while (0)

int main(void) {
    adc_registers_t registers = {0};
    adc_device_t adc = {0};

    uint32_t raw = 0U;
    float voltage = 0.0f;
    adc_status_t status;

    printf("\nEMBEDDED C ADC DRIVER TESTS\n");
    printf("===========================\n");

    /* Test 1: Initialization */
    status = adc_init(&adc, &registers, 3.3f, 12);

    CHECK(
        status == ADC_OK &&
        (registers.CR & ADC_CR_ENABLE) != 0U &&
        adc.maximum_code == 4095U,
        "ADC initialization and 12-bit configuration"
    );

    /* Test 2: Invalid reference voltage */
    status = adc_init(&adc, &registers, 0.0f, 12);

    CHECK(
        status == ADC_ERROR_INVALID_CONFIGURATION,
        "Reject zero reference voltage"
    );

    /* Restore valid configuration */
    adc_init(&adc, &registers, 3.3f, 12);

    /* Test 3: Invalid resolution */
    status = adc_init(&adc, &registers, 3.3f, 17);

    CHECK(
        status == ADC_ERROR_INVALID_CONFIGURATION,
        "Reject unsupported resolution"
    );

    /* Restore valid configuration */
    adc_init(&adc, &registers, 3.3f, 12);

    /* Test 4: Start conversion */
    status = adc_start_conversion(&adc);

    CHECK(
        status == ADC_OK &&
        (registers.CR & ADC_CR_START) != 0U,
        "Start ADC conversion"
    );

    /* Test 5: Read before conversion completion */
    status = adc_read_raw(&adc, &raw);

    CHECK(
        status == ADC_ERROR_NOT_READY,
        "Reject ADC read when conversion is incomplete"
    );

    /* Simulate hardware completing a conversion */
    registers.DR = 2048U;
    registers.SR |= ADC_SR_EOC;

    /* Test 6: Read raw conversion result */
    status = adc_read_raw(&adc, &raw);

    CHECK(
        status == ADC_OK &&
        raw == 2048U &&
        (registers.SR & ADC_SR_EOC) == 0U,
        "Read raw ADC result and clear simulated EOC"
    );

    /* Test 7: Convert ADC code to voltage */
    status = adc_code_to_voltage(&adc, 2048U, &voltage);

    CHECK(
        status == ADC_OK &&
        fabsf(voltage - 1.6504f) < 0.001f,
        "Convert ADC code into voltage"
    );

    /* Test 8: Reject out-of-range code */
    status = adc_code_to_voltage(&adc, 4096U, &voltage);

    CHECK(
        status == ADC_ERROR_OUT_OF_RANGE,
        "Reject ADC code outside 12-bit range"
    );

    /* Test 9: Read voltage from simulated registers */
    registers.DR = 4095U;
    registers.SR |= ADC_SR_EOC;

    status = adc_read_voltage(&adc, &voltage);

    CHECK(
        status == ADC_OK &&
        fabsf(voltage - 3.3f) < 0.001f,
        "Read full-scale ADC voltage"
    );

    /* Test 10: Null argument handling */
    status = adc_read_raw(&adc, NULL);

    CHECK(
        status == ADC_ERROR_INVALID_ARGUMENT,
        "Handle invalid output pointer"
    );

    printf("\n===========================\n");
    printf("Tests passed: %d\n", tests_passed);
    printf("Tests failed: %d\n", tests_failed);
    printf("===========================\n");

    return tests_failed == 0 ? 0 : 1;
}
