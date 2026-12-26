"""Do the math functions contain the exact result, whatever the CPU has?

For builds with CORE-MATH (vendor/core-math). core_math_cases.txt has the
arguments and the exact results, half of them the hardest known cases to
round: see vendor/core-math/tools/gen_cases.py, which computed them.
"""
import functools
import hashlib
import math
import os
import subprocess
import sys
from fractions import Fraction

import numpy as np
import pytest

from flint import flint, numpy_flint

HERE = os.path.dirname(__file__)
LIBRARY = numpy_flint._math_library
UFUNCS = {"pow": np.power, "atan2": np.arctan2, "asin": np.arcsin,
          "acos": np.arccos, "atan": np.arctan, "asinh": np.arcsinh,
          "acosh": np.arccosh, "atanh": np.arctanh}
TWO_ARGUMENTS = ("pow", "hypot", "atan2")
# 2 pi, exact to 1e-49
TWO_PI = 2 * Fraction(31415926535897932384626433832795028841971693993751, 10**49)

# SHA-256 of 20,000 results of each function, the same on every platform
CHECKSUMS = {
    "pow": "64d61d3e5793f804",
    "hypot": "ee5b578c122a1fd0",
    "atan2": "b1d54888177fbe52",
    "cbrt": "e22b2e19cbb286e1",
    "exp": "f56d8698c11ebcac",
    "exp2": "56e61bb3484577b3",
    "expm1": "fa12b0b23f45f39a",
    "log": "f366e27e1c084c6b",
    "log2": "b502bee14b6fe18d",
    "log10": "ddfcfca5aa8aec0b",
    "log1p": "c75b50b24e57270b",
    "sin": "6b00833914b216e0",
    "cos": "072f2345c1a4f86f",
    "tan": "6c5210ac9a46be10",
    "asin": "1c24483ed60ce6d3",
    "acos": "2299ca35cd302923",
    "atan": "6b75bb77a93039f8",
    "sinh": "95f7ee6f5b12996b",
    "cosh": "2a416b867c0b653e",
    "tanh": "b1f113d7d01d9777",
    "asinh": "50faaed0ca5994dd",
    "acosh": "0a09a4801e4c5cb1",
    "atanh": "59556e08b8aae0c3",
}
NAMES = ("pow hypot atan2 cbrt exp exp2 expm1 log log2 log10 log1p sin cos tan "
         "asin acos atan sinh cosh tanh asinh acosh atanh").split()

pytestmark = pytest.mark.skipif(LIBRARY == "system",
                                reason="built with the system's math library")


def flints(a, b, v):
    """An array of flints with these bounds and values"""
    out = np.empty(len(a), dtype=flint)
    fields = np.ascontiguousarray(np.stack([a, b, v], axis=1))
    out.view(np.uint8).reshape(len(a), -1)[:] = fields.view(np.uint8)
    return out


def fields(array):
    """The lower bounds, the upper bounds and the values"""
    return np.ascontiguousarray(array).view(np.uint8).reshape(
        len(array), -1).copy().view(float).T


def call(name, x, y):
    ufunc = UFUNCS.get(name) or getattr(np, name)
    with np.errstate(all="ignore"):     # some results overflow
        return fields(ufunc(x, y) if name in TWO_ARGUMENTS else ufunc(x))


@functools.lru_cache(None)
def cases():
    found = {}
    with open(os.path.join(HERE, "core_math_cases.txt")) as file:
        for line in file:
            name, *numbers = line.split()
            found.setdefault(name, []).append([int(n, 16) for n in numbers])
    return {name: np.array(rows, np.uint64).view(float).T
            for name, rows in found.items()}


def contains(a, b, result, rest, turns=(0,)):
    """Whether a <= result + rest <= b, exactly"""
    if math.isinf(result):      # overflow: the exact value is finite
        return b == math.inf if result > 0 else a == -math.inf
    exact = Fraction(result) + Fraction(rest)
    return any((a == -math.inf or Fraction(a) <= exact + turn * TWO_PI) and
               (b == math.inf or exact + turn * TWO_PI <= Fraction(b))
               for turn in turns)


def check_rounding(name):
    """Correctly rounded, and the bounds are the doubles next to that"""
    x, y, expected, rest = cases()[name]
    assert len(x) == 500
    a, b, v = call(name, flints(x, x, x), flints(y, y, y))
    assert (v.view(np.uint64) == expected.view(np.uint64)).all()
    assert all(map(contains, a, b, expected, rest))
    # A few bounds are the function's own limits: acosh(1), cosh(0), ...
    with np.errstate(all="ignore"):
        assert (a >= np.nextafter(expected, -np.inf)).all()
        assert (b <= np.nextafter(expected, np.inf)).all()


def check_intervals(name):
    """Random intervals contain the exact result for a point in them, which is
    at one of the ends for half of them"""
    x, y, expected, rest = cases()[name]
    rng = np.random.default_rng(20261226)
    turns = (-1, 0, 1) if name == "atan2" else (0,)

    def widen(p):
        ends = []
        for sign in (-1, 1):
            width = 10.0**rng.uniform(-17, 1, len(p)) * rng.integers(0, 2, len(p))
            absolute = rng.integers(0, 2, len(p)) == 1
            ends.append(p + sign * width * np.where(absolute, 1, abs(p)))
        if name == "pow" and p is x:    # negative bases need integer powers
            ends[0] = np.maximum(ends[0], 0)
        return flints(ends[0], ends[1], p)

    for _ in range(4):
        with np.errstate(all="ignore"):
            fx, fy = widen(x), widen(y)
        a, b, v = call(name, fx, fy)
        assert not np.isnan([a, b, v]).any()
        bad = [i for i in range(len(x)) if not contains(
            a[i], b[i], expected[i], rest[i], turns)]
        assert not bad, [(fx[i], fy[i], a[i], b[i], expected[i]) for i in bad[:3]]


def checksum(name):
    """Of the results for arguments that are the same everywhere: only integer
    operations and multiplications by powers of 2, no math library"""
    def numbers(seed):
        z = np.arange(1, 20001, dtype=np.uint64) * np.uint64(0x9E3779B97F4A7C15)
        z += np.uint64(seed)
        z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
        z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
        return z ^ (z >> np.uint64(31))

    def signed(seed):           # from -1 to 1
        return (numbers(seed) >> np.uint64(11)).astype(float) * 2.0**-52 - 1

    x, y = signed(1), signed(2)
    small = 2.0**-(numbers(3) % np.uint64(30)).astype(int)
    if name in ("log", "log2", "log10", "pow"):
        x = (x + 1.5) * 16 * small
        y = y * 40
    elif name == "acosh":
        x = 1 + (x + 1) * 64 * small
    elif name == "log1p":
        x = np.where(x > 0, x * 64, x * 0.99) * small
    elif name in ("asin", "acos", "atanh"):
        x = x * np.where(small < 1, 1 - small, 0.5)
    elif name in ("sin", "cos", "tan"):
        x = x * 1024 * small
        x[::10] *= 2.0**900
    else:
        x = x * 512 * small
        y = y * 512
    v = call(name, flints(x, x, x), flints(y, y, y))[2]
    assert not np.isnan(v).any()
    return hashlib.sha256(v.astype("<f8").tobytes()).hexdigest()[:16]


@pytest.mark.parametrize("name", NAMES)
def test_correctly_rounded(name):
    check_rounding(name)


@pytest.mark.parametrize("name", NAMES)
def test_intervals_contain_the_exact_result(name):
    check_intervals(name)


@pytest.mark.parametrize("name", NAMES)
def test_same_results_on_every_platform(name):
    assert checksum(name) == CHECKSUMS[name]


def test_without_fma():
    """The functions for CPUs without FMA, in a new process"""
    code = ("import test_core_math as t; print(t.LIBRARY)\n"
            "for name in t.NAMES:\n"
            "    t.check_rounding(name)\n"
            "    t.check_intervals(name)\n"
            "    assert t.checksum(name) == t.CHECKSUMS[name], name\n")
    path = os.pathsep.join([HERE, *sys.path])
    r = subprocess.run([sys.executable, "-c", code], text=True,
                       capture_output=True,
                       env={**os.environ, "FLINT_NO_FMA": "1",
                            "PYTHONPATH": path})
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "core-math"
