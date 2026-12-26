"""Are pow, sin, cos and cbrt correctly rounded, whatever the CPU has?

For builds with CORE-MATH (vendor/core-math). core_math_cases.txt has the
hex of the arguments and of the correctly rounded result, half of them the
hardest known cases (trial/core-math/gen_cases.py).
"""
import os
import subprocess
import sys

import numpy as np
import pytest

from flint import flint, numpy_flint

CASES = os.path.join(os.path.dirname(__file__), "core_math_cases.txt")
LIBRARY = numpy_flint._math_library

pytestmark = pytest.mark.skipif(LIBRARY == "system",
                                reason="built with the system's math library")


def exact(x):
    """An array of flints of zero width"""
    a = np.empty(len(x), dtype=flint)
    a.view(np.uint8).reshape(len(x), -1)[:] = np.repeat(
        x, 3).view(np.uint8).reshape(len(x), -1)
    return a


def load(name):
    rows = [line.split()[1:] for line in open(CASES)
            if line.split()[0] == name]
    return [np.array([int(row[i], 16) for row in rows], np.uint64).view(float)
            for i in range(3)]


def check(name):
    x, y, expected = load(name)
    assert len(x) == 2000
    function = {"pow": np.power}.get(name) or getattr(np, name)
    args = (exact(x), exact(y)) if name == "pow" else (exact(x),)
    with np.errstate(all="ignore"):     # some results overflow
        result = function(*args)
    v = np.array([f.v for f in result])
    assert (v.view(np.uint64) == expected.view(np.uint64)).all()
    assert all(f.a < e < f.b for f, e in zip(result, expected)
               if abs(e) not in (0, np.inf))


@pytest.mark.parametrize("name", ["pow", "sin", "cos", "cbrt"])
def test_correctly_rounded(name):
    check(name)


def test_correctly_rounded_without_fma():
    """The functions for CPUs without FMA, in a new process"""
    code = ("import test_core_math as t; print(t.LIBRARY)\n"
            "for name in ('pow', 'sin', 'cos', 'cbrt'): t.check(name)")
    path = os.pathsep.join([os.path.dirname(__file__), *sys.path])
    r = subprocess.run([sys.executable, "-c", code], text=True,
                       capture_output=True,
                       env={**os.environ, "FLINT_NO_FMA": "1",
                            "PYTHONPATH": path})
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "core-math"
