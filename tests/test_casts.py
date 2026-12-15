# Copyright (c) 2023, Jef Wagner <jefwagner@gmail.com>
# SPDX-License-Identifier: MIT
"""Tests for casts from flint arrays to numpy's builtin numeric dtypes.

The casts convert each flint's tracked value ``v``: a C cast ``(type) v`` for
real types, ``v != 0`` for bool, and real part ``v`` with imaginary part 0 for
complex types (notes/numpy2-port.md). The expected values here are computed
independently of the cast, from each flint's ``v`` with numpy's own scalar
conversions.

Only values in range for every target type are checked exactly: a C cast of
an out-of-range double to an integer type is undefined behaviour.
"""
import os
import subprocess
import sys

import numpy as np
import pytest

import flint as flint_pkg
from flint import flint


INT_CODES = "bhilqBHILQ"
FLOAT_CODES = "fdg"
COMPLEX_CODES = "FDG"
# bool, the signed and unsigned C integer types, float32/64, longdouble and
# the three complex types. float16 has no cast from flint (see
# test_astype_float16_has_no_cast).
CAST_CODES = "?" + INT_CODES + FLOAT_CODES + COMPLEX_CODES


def make_flint(a, b, v):
    """A flint with the given bounds and tracked value."""
    x = flint(0)
    x.__setstate__((a, b, v))
    return x


def tracked_values(dtype):
    """Tracked values that every target in `dtype`'s kind can hold."""
    vals = [0.0, -0.0, 1.0, 1.5, 2.7, 99.99, 127.0]
    if dtype.kind == "i":
        vals += [-1.0, -1.5, -2.7, -99.99, -128.0]
    if dtype.kind in "fcb":
        vals += [-1.5, -2.7, 1e-30, -1e30, 0.1, np.inf, -np.inf, np.nan]
    return vals


def flint_array(vals):
    """A flint array whose bounds differ from the tracked values.

    The bounds are set one unit below and above v (in value, not ULP), so a
    cast that used `a` or `b` instead of `v` gives a different answer.
    """
    out = np.empty(len(vals), dtype=flint)
    for i, v in enumerate(vals):
        out[i] = make_flint(v - 1.0, v + 1.0, v)
    return out


def expected(vals, dtype):
    """Convert tracked values with numpy's own scalar conversions."""
    return np.array([np.float64(v).astype(dtype) for v in vals], dtype=dtype)


def assert_same(result, exp):
    """Exact equality, NaN equal to NaN, and the sign of zero preserved."""
    assert result.dtype == exp.dtype
    assert result.shape == exp.shape
    if exp.dtype.kind in "fc":
        assert np.array_equal(result, exp, equal_nan=True)
        for part in ("real", "imag"):
            r = getattr(result, part)
            e = getattr(exp, part)
            assert np.array_equal(np.signbit(r), np.signbit(e))
    else:
        assert np.array_equal(result, exp)


@pytest.mark.parametrize("code", list(CAST_CODES))
class TestAstype:

    def test_contiguous(self, code):
        dtype = np.dtype(code)
        vals = tracked_values(dtype)
        a = flint_array(vals)
        assert a.flags.c_contiguous
        assert_same(a.astype(dtype), expected(vals, dtype))

    def test_strided(self, code):
        dtype = np.dtype(code)
        vals = tracked_values(dtype)
        a = flint_array(vals)
        assert_same(a[::2].astype(dtype), expected(vals[::2], dtype))
        assert_same(a[::-3].astype(dtype), expected(vals[::-3], dtype))

    def test_two_dimensional(self, code):
        dtype = np.dtype(code)
        vals = tracked_values(dtype)[:12]
        vals += [0.0] * (12 - len(vals))
        a = flint_array(vals).reshape(3, 4)
        exp = expected(vals, dtype).reshape(3, 4)
        assert_same(a.astype(dtype), exp)
        assert_same(a.T.astype(dtype), exp.T)
        assert_same(a[:, 1::2].astype(dtype), exp[:, 1::2])

    def test_uses_tracked_value(self, code):
        dtype = np.dtype(code)
        # bounds 1.0 and 3.0, tracked value 2.0: every type tells them apart
        a = np.array([make_flint(1.0, 3.0, 2.0)] * 5, dtype=flint)
        assert_same(a.astype(dtype), expected([2.0] * 5, dtype))


@pytest.mark.xfail(strict=True, reason="no flint -> float16 cast")
def test_astype_float16():
    """flint -> float16 converts v with numpy's double -> half rounding
    (tests/test_float16.py has the edge cases)."""
    vals = [v for v in tracked_values(np.dtype(np.float16))
            if not abs(v) > 65504]  # out of range: test_float16.py
    a = flint_array(vals)
    assert_same(a.astype(np.float16), expected(vals, np.dtype(np.float16)))


def test_many_casts_in_one_process():
    """The old casts overran their destination buffer, and the heap
    corruption showed only after several casts. Run every cast many times,
    over contiguous and strided sources, and check each result."""
    for _ in range(20):
        for code in CAST_CODES:
            dtype = np.dtype(code)
            vals = tracked_values(dtype) * 7
            a = flint_array(vals)
            assert_same(a.astype(dtype), expected(vals, dtype))
            assert_same(a[1::3].astype(dtype), expected(vals[1::3], dtype))


def test_many_casts_in_a_subprocess():
    """Many casts in a fresh interpreter, which must exit cleanly: heap
    corruption can surface only at interpreter shutdown."""
    snippet = (
        "import numpy as np\n"
        "from flint import flint\n"
        "a = np.array([flint(x) for x in np.linspace(-100, 100, 1001)],"
        " dtype=flint)\n"
        "for _ in range(50):\n"
        "    for c in '?bhilqBHILQfdgFDG':\n"
        "        a.astype(c); a[::7].astype(c); a[::-1].astype(c)\n"
        "print('ok')\n"
    )
    env = dict(os.environ)
    src = os.path.dirname(os.path.dirname(flint_pkg.__file__))
    env["PYTHONPATH"] = os.pathsep.join(
        [src] + [p for p in [env.get("PYTHONPATH")] if p])
    proc = subprocess.run(
        [sys.executable, "-W", "ignore", "-c", snippet],
        capture_output=True, text=True, env=env, timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "ok"


class TestAssignIntoFloat64:

    def test_contiguous(self):
        vals = tracked_values(np.dtype("d"))
        a = flint_array(vals)
        out = np.full(len(vals), 7.0)
        out[...] = a
        assert_same(out, expected(vals, np.float64))

    def test_strided_source(self):
        vals = tracked_values(np.dtype("d"))
        a = flint_array(vals)
        out = np.full(len(vals[::2]), 7.0)
        out[:] = a[::2]
        assert_same(out, expected(vals[::2], np.float64))

    def test_strided_destination(self):
        vals = tracked_values(np.dtype("d"))
        a = flint_array(vals)
        out = np.full(2 * len(vals), 7.0)
        out[::2] = a
        assert_same(out[::2], expected(vals, np.float64))
        # the elements between are untouched
        assert np.all(out[1::2] == 7.0)

    def test_two_dimensional(self):
        vals = [0.5 * i for i in range(12)]
        a = flint_array(vals).reshape(3, 4)
        out = np.zeros((4, 3))
        out[...] = a.T
        assert_same(out, expected(vals, np.float64).reshape(3, 4).T.copy())

    def test_single_element(self):
        a = flint_array([2.0])
        out = np.zeros(3)
        out[1] = a[0]
        assert out[1] == 2.0
        assert out[0] == 0.0 and out[2] == 0.0
