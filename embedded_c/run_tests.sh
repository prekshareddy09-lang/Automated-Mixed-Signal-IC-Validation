#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BUILD_DIR="$(mktemp -d)"

cleanup() {
    rm -rf "$BUILD_DIR"
}
trap cleanup EXIT

echo "EMBEDDED C ADC DRIVER BUILD"
echo "==========================="

gcc \
    -std=c11 \
    -Wall \
    -Wextra \
    -Werror \
    -pedantic \
    -I "$ROOT/embedded_c" \
    "$ROOT/embedded_c/adc_driver.c" \
    "$ROOT/embedded_c/test_adc_driver.c" \
    -lm \
    -o "$BUILD_DIR/test_adc_driver"

echo "Compilation: PASS"
echo ""
echo "Running C unit tests..."
"$BUILD_DIR/test_adc_driver"
