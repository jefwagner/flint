"""Tests for the flint <-> float16 casts.

flint -> float16 converts the tracked value ``v``, as the float32 cast does,
with numpy's own double -> half rounding: the result (and any warning) must
be exactly ``np.asarray(v, np.float64).astype(np.float16)``.

float16 -> flint follows float32 -> flint: ``v`` is the half value, and the
bounds are its neighbouring halves (``np.nextafter`` toward -inf and +inf).
"""
import warnings

import numpy as np
import pytest

from flint import flint

XFAIL_HALF = pytest.mark.xfail(
    strict=True, reason="no flint <-> float16 cast is registered")

H = np.float16
TINY = float(np.finfo(H).smallest_subnormal)  # 2**-24
HMAX = float(np.finfo(H).max)                 # 65504

VALUES = [
    # ordinary
    0.0, -0.0, 1.0, -1.0, 1.5, 0.1, -0.1, 2.7, 1000.0, 1 / 3, -1 / 3,
    # ties and near-ties at 1 (ulp 2**-10): even, odd, just above a tie
    1 + 2**-11, 1 + 3 * 2**-11, 1 + 2**-11 + 2**-40, 1 + 2**-11 - 2**-40,
    # specials
    np.inf, -np.inf, np.nan, -np.nan,
    # subnormals, and values that round to a subnormal or to zero
    TINY, -TINY, 3 * TINY, 1023 * TINY, TINY / 2, TINY / 2 + 2**-60,
    TINY / 4, -TINY / 4, 1e-300, 5e-324, -5e-324,
    float(np.finfo(H).tiny), float(np.finfo(H).tiny) * (1 - 2**-12),
    # largest finite, and beyond float16's range
    HMAX, -HMAX, 65519.0, 65520.0, -65520.0, 70000.0, 1e10, -1e300,
    1.7976931348623157e308,
]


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


def caught(func):
    """Call func, returning its result and the warnings it raised."""
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        result = func()
    return result, sorted({(type(x.message), str(x.message)) for x in w})


def assert_same_half(result, exp):
    assert result.dtype == np.float16
    assert result.shape == exp.shape
    r = result.view(np.uint16)
    e = exp.view(np.uint16)
    nan = np.isnan(exp)
    assert np.array_equal(np.isnan(result), nan)
    assert np.array_equal(np.signbit(result), np.signbit(exp))
    assert np.array_equal(r[~nan], e[~nan])


@XFAIL_HALF
def test_flint_to_float16_matches_numpy():
    vals = np.array(VALUES, np.float64)
    result, w_result = caught(lambda: flint_array(VALUES).astype(H))
    exp, w_exp = caught(lambda: vals.astype(H))
    assert_same_half(result, exp)
    assert w_result == w_exp


@XFAIL_HALF
@pytest.mark.parametrize("v", VALUES)
def test_flint_to_float16_one_value(v):
    result, w_result = caught(lambda: flint_array([v]).astype(H))
    exp, w_exp = caught(lambda: np.asarray([v], np.float64).astype(H))
    assert_same_half(result, exp)
    assert w_result == w_exp


@XFAIL_HALF
def test_flint_to_float16_in_range_does_not_warn():
    vals = [v for v in VALUES if np.isnan(v) or abs(v) <= HMAX]
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        flint_array(vals).astype(H)


@XFAIL_HALF
@pytest.mark.parametrize("view", [
    lambda a: a, lambda a: a[::2], lambda a: a[::-1], lambda a: a[1::3],
])
def test_flint_to_float16_strided(view):
    vals = VALUES * 40
    src = view(flint_array(vals))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        result = src.astype(H)
        exp = view(np.array(vals, np.float64)).astype(H)
    assert_same_half(result, exp)


@XFAIL_HALF
def test_assign_flint_into_float16_array():
    vals = [1.5, -0.0, 0.1, np.inf, TINY]
    dst = np.zeros(len(vals), H)
    dst[:] = flint_array(vals)
    assert_same_half(dst, np.array(vals, np.float64).astype(H))


HALVES = np.array(
    [0.0, -0.0, 1.0, -1.0, 1.5, 0.1, -2.7, 1000.0, 65504.0, -65504.0,
     6.1035e-05, -6.1035e-05, np.inf, -np.inf, np.nan], H)
HALVES = np.concatenate([
    HALVES,
    np.array([1, 2, 3, 1023, 1024, 0x7bfe, 0x8001, 0x83ff], np.uint16).view(H),
])


@XFAIL_HALF
def test_float16_to_flint():
    result = HALVES.astype(flint)
    a = np.array([x.a for x in result])
    b = np.array([x.b for x in result])
    v = np.array([x.v for x in result])
    exp_v = HALVES.astype(np.float64)
    exp_a = np.nextafter(HALVES, H(-np.inf)).astype(np.float64)
    exp_b = np.nextafter(HALVES, H(np.inf)).astype(np.float64)
    for got, exp in [(a, exp_a), (b, exp_b), (v, exp_v)]:
        assert np.array_equal(got, exp, equal_nan=True)
        assert np.array_equal(np.signbit(got), np.signbit(exp))


@XFAIL_HALF
def test_float16_to_flint_follows_float32_pattern():
    """For a value exact in both, the float16 flint holds the same v and
    brackets it with the neighbouring halves, as float32 -> flint brackets
    with the neighbouring floats."""
    x16 = np.array([1.5], H).astype(flint)[0]
    x32 = np.array([1.5], np.float32).astype(flint)[0]
    assert x16.v == x32.v == 1.5
    assert x16.a == 1.5 - 2**-10 and x16.b == 1.5 + 2**-10
    assert x32.a == 1.5 - 2**-23 and x32.b == 1.5 + 2**-23


@XFAIL_HALF
def test_float16_round_trip():
    finite = HALVES[np.isfinite(HALVES)]
    back = finite.astype(flint).astype(H)
    assert np.array_equal(back.view(np.uint16), finite.view(np.uint16))


@XFAIL_HALF
def test_float16_coerces_to_flint_like_float32():
    assert np.can_cast(H, flint) == np.can_cast(np.float32, flint)
    assert (np.array([1.5], H) + np.array([1.5], flint)).dtype == flint
