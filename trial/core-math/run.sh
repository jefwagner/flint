#!/bin/sh
# Build and run the trial on Linux: ./run.sh (CC=clang ./run.sh for clang)
cd "$(dirname "$0")" || exit 1
mkdir -p build
status=0
for options in "" "-mfma"; do
    echo "=== ${CC:-gcc} -O2 $options"
    ${CC:-gcc} -O2 -ffp-contract=off -fno-builtin $options -o build/trial \
        trial.c loops_system.c loops_vendored.c \
        ../../vendor/core-math/pow.c ../../vendor/core-math/sin.c ../../vendor/core-math/cos.c ../../vendor/core-math/cbrt.c -lm \
        && ./build/trial ../../tests/core_math_cases.txt || status=1
done
exit $status
