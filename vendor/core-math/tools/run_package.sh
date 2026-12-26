#!/bin/sh
# Build wheels with the system's math library and with CORE-MATH, install each
# in its own environment, run the tests and compare the speed in numpy arrays.
# usage: ./run_package.sh [python version]
set -e
cd "$(dirname "$0")"
python=${1:-3.12}
rm -rf build/package && mkdir -p build/package
for kind in system core-math; do
    out=build/package/$kind
    if [ $kind = system ]; then export FLINT_SYSTEM_MATH=1; else unset FLINT_SYSTEM_MATH; fi
    echo "=== $kind, Python $python"
    # A copy without earlier builds
    mkdir -p "$out/source/src/flint"
    (cd ../../.. && cp setup.py pyproject.toml MANIFEST.in readme.md LICENSE \
        "vendor/core-math/tools/$out/source")
    mkdir -p "$out/source/vendor/core-math"
    for item in ../*; do
        [ "$item" = ../tools ] || cp -r "$item" "$out/source/vendor/core-math"
    done
    cp ../../../src/flint/*.c ../../../src/flint/*.h ../../../src/flint/*.py \
        "$out/source/src/flint"
    uv build -q --wheel -p "$python" -o "$out" "$out/source"
    uv venv -q -p "$python" "$out/venv"
    uv pip install -q -p "$out/venv/bin/python" pytest "$out"/*.whl
    "$out/venv/bin/python" -m pytest -q ../../../tests | tail -3
done
new=build/package/core-math/venv/bin/python
build/package/system/venv/bin/python bench_numpy.py build/package/1.json
$new bench_numpy.py build/package/2.json
FLINT_NO_FMA=1 $new bench_numpy.py build/package/3.json
echo "=== Nanoseconds per flint"
$new bench_numpy.py --compare build/package/1.json build/package/2.json build/package/3.json
