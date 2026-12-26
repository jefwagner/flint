"""Do the elementary functions contain the true range of the function?

sqrt and abs do, and are part of flint's guarantee. The other functions are
approximate for now: the xfail tests below pin down their known logic bugs
(see backlog.md and notes/elementary-functions.md). They are strict, so
fixing a bug makes its test fail until the xfail is removed.

The accuracy of the C math library is deliberately not tested here: it
differs per platform, and the wheel builds run these tests on all of them.
"""
import math
import random
from fractions import Fraction

import pytest

from flint import flint

INF = math.inf
SAMPLES = 2000


def make(a, b, v=None):
    """A flint with exactly these bounds (the constructor widens floats)"""
    f = flint(0)
    f.__setstate__((float(a), float(b),
                    float(a + (b - a) / 2 if v is None else v)))
    return f


def random_intervals(seed):
    """Intervals of all sizes; about half of them span zero"""
    rng = random.Random(seed)
    for _ in range(SAMPLES):
        scale = 2.0**rng.randint(-60, 60)
        a, b = sorted((rng.uniform(-1, 1) * scale, rng.uniform(-1, 1) * scale))
        yield make(a, b), [a, b, 0.0 if a <= 0 <= b else a, rng.uniform(a, b)]


# ---- The functions the guarantee covers ----

def test_sqrt_contains_exact_result():
    """lower <= sqrt(p) <= upper, checked exactly by squaring"""
    for f, points in random_intervals(1):
        r = f.sqrt()
        if f.b < 0:
            assert math.isnan(r.a) and math.isnan(r.b)
            continue
        for p in points:
            if p >= 0:
                assert r.a <= 0 or Fraction(r.a)**2 <= Fraction(p)
                assert r.b >= 0 and Fraction(p) <= Fraction(r.b)**2


def test_sqrt_contains_exact_result_for_integers():
    """Exact operands: nothing but sqrt's own rounding helps"""
    rng = random.Random(2)
    for _ in range(SAMPLES):
        n = rng.randint(1, 2**53 - 1)
        r = flint(n).sqrt()
        assert Fraction(r.a)**2 <= n <= Fraction(r.b)**2


def test_abs_contains_exact_result():
    for f, points in random_intervals(3):
        r = abs(f)
        assert r.a >= 0
        for p in points:
            assert r.a <= abs(p) <= r.b


# ---- Known logic bugs ----

@pytest.mark.xfail(strict=True, reason="sin misses a minimum that follows a "
                                       "maximum in the same interval")
def test_sin_over_maximum_and_minimum():
    r = make(0, 5).sin()        # pi/2 and 3 pi/2 are inside
    assert r.b >= 1
    assert r.a <= -1


@pytest.mark.xfail(strict=False, reason="the number of periods overflows an "
                                        "int: undefined behaviour in C, so "
                                        "this could pass on some platform")
@pytest.mark.parametrize("name", ["sin", "cos"])
def test_sin_cos_large_negative(name):
    # Wider than a full period, so both extrema are inside
    r = getattr(make(-1e11, -1e11 + 7), name)()
    assert r.a <= -1
    assert r.b >= 1


@pytest.mark.xfail(strict=True, reason="tan misses a pole when the width "
                                       "exceeds pi by less than its rounding")
def test_tan_width_just_over_pi():
    # The exact width is pi + 1e-16, but b - a rounds to the double below pi
    r = make(-4.7125188515668235, -1.5709261979770301).tan()
    assert (r.a, r.b) == (-INF, INF)


@pytest.mark.xfail(strict=True, reason="power only looks at the bounds, and "
                                       "misses the minimum at a zero base")
def test_even_power_of_interval_around_zero():
    r = make(-1, 1)**flint(2)
    assert r.a <= 0 <= r.b


@pytest.mark.xfail(strict=True, reason="power only looks at the bounds, and "
                                       "misses the pole at a zero base")
@pytest.mark.parametrize("n, lower", [(-1, -INF), (-2, 1.0)])
def test_negative_power_of_interval_around_zero(n, lower):
    r = make(-1, 1)**flint(n)
    assert r.a <= lower
    assert r.b == INF


@pytest.mark.xfail(strict=True, reason="atan2(+0, x < 0) is +pi, where the "
                                       "code expects the branch near -pi")
@pytest.mark.parametrize("x, angle", [
    (make(-2, -1), math.atan2(-0.5, -1.5)),
    (make(-1, 1), math.atan2(-0.5, 0.5)),
    (make(0, 1), math.atan2(-0.5, 0.5)),
], ids=["x < 0", "x spans 0", "x from 0"])
def test_atan2_y_up_to_zero(x, angle):
    r = make(-1, 0).arctan2(x)
    assert r.a <= angle <= r.b
