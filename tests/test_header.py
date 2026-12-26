"""Does flint.h work in a C program that doesn't have CORE-MATH?

It gets the C library's functions, and bounds of 2 ULP, 1 for the logarithms.
"""
import os
import shutil
import subprocess
import sys

import pytest

from flint import get_include

CC = shutil.which("cc")
PROGRAM = r"""
#include "flint.h"

static int count = 0;

static void check(const char* name, flint f, double x, int ulp) {
    double a = x, b = x;
    for (int i = 0; i < ulp; i++) {
        a = nextafter(a, -INFINITY);
        b = nextafter(b, INFINITY);
    }
    if (f.a != a || f.b != b || f.v != x) printf("wrong: %s\n", name);
    count++;
}

#define CHECK(name, x, ulp) \
    { volatile double y = x; check(#name, flint_##name(exact(y)), name(y), ulp); }

static flint exact(double x) { flint f = {x, x, x}; return f; }

int main(void) {
    volatile double x = 0.7, y = 0.3;
    CHECK(cbrt, 0.7, 2) CHECK(exp, 0.7, 2) CHECK(exp2, 0.7, 2)
    CHECK(expm1, 0.7, 2) CHECK(erf, 0.7, 2) CHECK(erfc, 0.7, 2)
    CHECK(tan, 0.7, 2) CHECK(asin, 0.7, 2) CHECK(acos, 0.7, 2)
    CHECK(atan, 0.7, 2) CHECK(sinh, 0.7, 2) CHECK(cosh, 0.7, 2)
    CHECK(tanh, 0.7, 2) CHECK(asinh, 0.7, 2) CHECK(acosh, 1.7, 2)
    CHECK(atanh, 0.7, 2)
    CHECK(log, 0.7, 1) CHECK(log2, 0.7, 1) CHECK(log10, 0.7, 1)
    CHECK(log1p, 0.7, 1)
    check("pow", flint_power(exact(x), exact(y)), pow(x, y), 2);
    check("hypot", flint_hypot(exact(x), exact(y)), hypot(x, y), 2);
    check("atan2", flint_atan2(exact(x), exact(y)), atan2(x, y), 2);
    printf("%d checked\n", count);
    return 0;
}
"""


@pytest.mark.skipif(CC is None or sys.platform == "win32",
                    reason="needs a C compiler called cc")
def test_c_program_gets_the_c_library(tmp_path):
    source, program = tmp_path / "header.c", tmp_path / "header"
    source.write_text(PROGRAM)
    # Not sin and cos: compilers may merge them into sincos, which can differ
    subprocess.run([CC, "-std=c99", "-O1", "-fno-builtin",
                    "-I" + os.fspath(get_include()), str(source), "-o",
                    str(program), "-lm"], check=True)
    out = subprocess.run([str(program)], check=True, capture_output=True,
                         text=True).stdout
    assert out == "23 checked\n"
