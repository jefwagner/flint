#!/bin/sh
# Build and run the trial on Linux: ./run.sh (CC=clang ./run.sh for clang)
cd "$(dirname "$0")" || exit 1
mkdir -p build
status=0
for options in "" "-mfma"; do
    echo "=== ${CC:-gcc} -O2 $options"
    ${CC:-gcc} -O2 -ffp-contract=off -fno-builtin $options -o build/trial \
        trial.c loops_system.c loops_vendored.c \
        vendor/pow.c vendor/sin.c vendor/cos.c vendor/cbrt.c -lm \
        && ./build/trial cases.txt || status=1
done
exit $status
