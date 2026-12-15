"""Tests for flint -> integer casts outside the target's range.

A flint casts its tracked value ``v`` to an integer type exactly as numpy
casts the float64 ``v``: the same values, and the same RuntimeWarning (or
none), for NaN, +-inf, values just and far outside the range, and negatives
into unsigned types. In-range values are covered in test_casts.py.
"""
import warnings

import numpy as np
import pytest

from flint import flint

INT_CODES = "bhilqBHILQ"


def make_flint(a, b, v):
    """A flint with the given bounds and tracked value."""
    x = flint(0)
    x.__setstate__((a, b, v))
    return x


def flint_array(vals):
    """Flints whose bounds are far from v, so a cast of a or b shows."""
    out = np.empty(len(vals), dtype=flint)
    for i, v in enumerate(vals):
        out[i] = make_flint(v - 1.0, v + 1.0, v)
    return out


def out_of_range(dtype):
    """float64 values outside dtype's range, plus NaN and +-inf."""
    info = np.iinfo(dtype)
    hi = float(info.max)
    lo = float(info.min)
    vals = [np.nan, -np.nan, np.inf, -np.inf, 1e20, -1e20, 1e300, -1e300]
    # just outside: the next doubles past max + 1 and min - 1
    vals += [hi + 1, np.nextafter(hi + 1, np.inf), hi + 1.5, 2 * (hi + 1)]
    if info.min < 0:
        vals += [lo - 1, np.nextafter(lo, -np.inf), lo - 1.5, 2 * lo]
    else:
        vals += [-0.5, -1.0, -2.7, -128.0, -1e10, -2.0**63, -2.0**64]
    # keep only values outside the range (hi + 1 rounds to hi for 64 bits)
    return [v for v in vals
            if np.isnan(v) or v >= hi + 1 or v <= lo - 1 or v < lo]


def caught(func):
    """Call func, returning its result and the warnings it raised."""
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        result = func()
    return result, [(type(x.message), str(x.message)) for x in w]


def check(vals, dtype):
    result, w_result = caught(lambda: flint_array(vals).astype(dtype))
    exp, w_exp = caught(lambda: np.asarray(vals, np.float64).astype(dtype))
    assert result.dtype == exp.dtype
    assert np.array_equal(result, exp), (vals, result, exp)
    assert w_result == w_exp


@pytest.mark.parametrize("code", list(INT_CODES))
def test_out_of_range_array(code):
    dtype = np.dtype(code)
    check(out_of_range(dtype), dtype)


@pytest.mark.parametrize("code", list(INT_CODES))
def test_out_of_range_one_value_at_a_time(code):
    dtype = np.dtype(code)
    for v in out_of_range(dtype):
        check([v], dtype)


@pytest.mark.parametrize("code", list(INT_CODES))
def test_out_of_range_mixed_with_in_range(code):
    dtype = np.dtype(code)
    vals = [1.0, 2.7] + out_of_range(dtype) + [0.0, -0.0, 99.0] * 50
    check(vals, dtype)


@pytest.mark.parametrize("code", list(INT_CODES))
def test_in_range_does_not_warn(code):
    dtype = np.dtype(code)
    info = np.iinfo(dtype)
    vals = [0.0, -0.0, 1.5, 99.99, float(info.max) if info.bits < 64 else 1e18]
    if info.min < 0:
        vals += [-1.5, float(info.min)]
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        result = flint_array(vals).astype(dtype)
    assert np.array_equal(result, np.asarray(vals, np.float64).astype(dtype))


@pytest.mark.parametrize("code", list(INT_CODES))
@pytest.mark.parametrize("view", [
    lambda a: a[::2], lambda a: a[::-1], lambda a: a[1::3],
])
def test_out_of_range_strided(code, view):
    """Against numpy's cast of a contiguous float64 array of the same
    values: numpy's own float64 -> integer cast of a *strided* source can
    give other out-of-range values (its SIMD and scalar loops differ)."""
    dtype = np.dtype(code)
    vals = (out_of_range(dtype) + [3.0, -0.0]) * 300
    src = view(flint_array(vals))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        result = src.astype(dtype)
        exp = np.ascontiguousarray(view(np.asarray(vals, np.float64)))
        exp = exp.astype(dtype)
    assert np.array_equal(result, exp)


@pytest.mark.parametrize("code", list(INT_CODES))
def test_out_of_range_errstate_raise(code):
    """np.errstate applies as it does to numpy's float64 cast."""
    dtype = np.dtype(code)
    with np.errstate(invalid="raise"):
        with pytest.raises(FloatingPointError):
            np.asarray([np.nan], np.float64).astype(dtype)
        with pytest.raises(FloatingPointError):
            flint_array([np.nan]).astype(dtype)


@pytest.mark.parametrize("code", list(INT_CODES))
def test_assign_out_of_range_into_int_array(code):
    dtype = np.dtype(code)
    vals = out_of_range(dtype)
    dst = np.zeros(len(vals), dtype)
    exp = np.zeros(len(vals), dtype)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        dst[:] = flint_array(vals)
        exp[:] = np.asarray(vals, np.float64)
    assert np.array_equal(dst, exp)
