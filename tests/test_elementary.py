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


# ---- Extrema, poles and branches inside the interval ----

def exact_pi():
    """pi to 420 digits as an integer over PI_ONE, by Machin's formula"""
    one = 10**430

    def arctan_inverse(n):
        total = term = one // n
        k = 1
        while term:
            term //= -n * n
            k += 2
            total += term // k
        return total
    return (16 * arctan_inverse(5) - 4 * arctan_inverse(239)) // 10**10


PI_ONE = 10**420
PI = exact_pi()


def has_point(a, b, offset, period):
    """Is offset + k*period, in units of pi/2, inside [a, b] for some k?
    Exact, also where a double can't resolve a period"""
    a, b = Fraction(a), Fraction(b)
    # x = (offset + k*period)*pi/2, so k = (2x/pi - offset)/period
    lo = (2 * a * PI_ONE / PI - offset) / period
    hi = (2 * b * PI_ONE / PI - offset) / period
    return math.floor(hi) >= math.ceil(lo)


def up2(x):
    return math.nextafter(math.nextafter(x, INF), INF)


def down2(x):
    return math.nextafter(math.nextafter(x, -INF), -INF)


# Where sin and cos have their maximum and minimum, in units of pi/2
EXTREMA = {"sin": (1, 3), "cos": (0, 2)}


def check_wave(name, a, b):
    """The bounds are +-1 where an extremum is inside, and otherwise the
    larger and smaller value at the ends, 2 ULP outward"""
    r = getattr(make(a, b), name)()
    ends = [getattr(math, name)(x) for x in (a, b)]
    maximum, minimum = EXTREMA[name]
    if has_point(a, b, maximum, 4):
        assert r.b >= 1, (a, b)
    elif abs((b - a) - math.pi) > 1e-15:
        assert r.b == up2(max(ends)), (a, b)
    if has_point(a, b, minimum, 4):
        assert r.a <= -1, (a, b)
    elif abs((b - a) - math.pi) > 1e-15:
        assert r.a == down2(min(ends)), (a, b)


@pytest.mark.parametrize("name", ["sin", "cos"])
def test_wave_every_start_and_extrema_count(name):
    """Start in each quarter of a period, end in each quarter up to two
    periods later: no, one and both extrema inside, in either order"""
    for period in (-3, -1, 0, 1, 5):
        for start in range(4):
            for end in range(start, start + 8):
                a = (4 * period + start + 0.3) * math.pi / 2
                b = (4 * period + end + 0.6) * math.pi / 2
                check_wave(name, a, b)


def test_sin_over_maximum_and_minimum():
    r = make(0, 5).sin()        # pi/2 and 3 pi/2 are inside
    assert r.b >= 1
    assert r.a <= -1


@pytest.mark.parametrize("name", ["sin", "cos"])
def test_wave_random_intervals(name):
    rng = random.Random(4)
    for _ in range(SAMPLES):
        a = rng.uniform(-50, 50)
        check_wave(name, a, a + rng.uniform(0, rng.choice([1e-9, 1, 7, 100])))


@pytest.mark.parametrize("name", ["sin", "cos"])
def test_wave_random_large_arguments(name):
    """Where a multiple of a rounded 2 pi is off by more than the width"""
    rng = random.Random(5)
    for _ in range(SAMPLES):
        a = rng.choice([-1, 1]) * 10**rng.uniform(5, 17)
        width = rng.uniform(0, rng.choice([1e-3, 1, 7]))
        check_wave(name, a, a + width)
        a = rng.choice([-1, 1]) * 10**rng.uniform(17, 300)
        check_wave(name, *sorted((a, math.nextafter(a, INF))))
        check_wave(name, a, a)


@pytest.mark.parametrize("name", ["sin", "cos"])
def test_sin_cos_large_negative(name):
    # Wider than a full period, so both extrema are inside
    r = getattr(make(-1e11, -1e11 + 7), name)()
    assert r.a <= -1
    assert r.b >= 1


HALF_INFINITE = [(-INF, INF, 0), (0, INF, 1), (-INF, 0, -1), (5, INF, INF)]
NO_VALUE = [(INF, INF, INF), (-INF, -INF, -INF),
            (math.nan, math.nan, math.nan), (0, math.nan, 0),
            (math.nan, 0, 0), (0, 1, math.nan)]


@pytest.mark.parametrize("name", ["sin", "cos"])
def test_wave_infinite_and_nan(name):
    for a, b, v in HALF_INFINITE:
        r = getattr(make(a, b, v), name)()
        assert (r.a, r.b) == (-1, 1)
    for a, b, v in NO_VALUE:
        r = getattr(make(a, b, v), name)()
        assert math.isnan(r.a) and math.isnan(r.b) and math.isnan(r.v)


def test_tan_width_just_over_pi():
    # The exact width is pi + 1e-16, but b - a rounds to the double below pi
    r = make(-4.7125188515668235, -1.5709261979770301).tan()
    assert (r.a, r.b) == (-INF, INF)


def check_tan(a, b):
    r = make(a, b).tan()
    if has_point(a, b, 1, 2):
        assert (r.a, r.b) == (-INF, INF), (a, b)
    elif b - a < math.pi - 1e-15:
        assert (r.a, r.b) == (down2(math.tan(a)), up2(math.tan(b))), (a, b)


def test_tan_random_intervals():
    rng = random.Random(6)
    for _ in range(SAMPLES):
        a = rng.uniform(-50, 50)
        check_tan(a, a + rng.uniform(0, rng.choice([1e-9, 1, 4, 100])))
        # Widths within a few ULP of pi
        check_tan(a, a + math.pi + rng.randint(-4, 4) * math.ulp(math.pi))
        a = rng.choice([-1, 1]) * 10**rng.uniform(5, 17)
        check_tan(a, a + rng.uniform(0, rng.choice([1e-3, 1, 4])))
        a = rng.choice([-1, 1]) * 10**rng.uniform(17, 300)
        check_tan(a, math.nextafter(a, INF))


def test_tan_infinite_and_nan():
    for a, b, v in HALF_INFINITE:
        r = make(a, b, v).tan()
        assert (r.a, r.b) == (-INF, INF)
    for a, b, v in NO_VALUE:
        r = make(a, b, v).tan()
        assert math.isnan(r.a) and math.isnan(r.b) and math.isnan(r.v)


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
