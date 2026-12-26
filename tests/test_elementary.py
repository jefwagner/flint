"""Do the elementary functions contain the true range of the function?

sqrt and abs do, and are part of flint's guarantee. The other functions are
approximate for now, because of the C math library. These tests check that
sin, cos, tan, ** and arctan2 don't miss an extremum, a pole or a branch
inside the interval (see notes/elementary-functions.md).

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


def just_above(bound, x):
    """At or above x, by 4 ULP at most. flint goes 2 ULP outward from the math
    library's result, but the library can have two of them for one x: compilers
    merge sin(x) and cos(x) into one call, sincos, which may round differently"""
    return x <= bound <= up2(up2(x))


def just_below(bound, x):
    return just_above(-bound, -x)


def library(name, x):
    """The function as flint computes it: its math library can differ from
    Python's by an ULP"""
    return getattr(make(x, x), name)().v


def check_wave(name, a, b):
    """The bounds are +-1 where an extremum is inside, and otherwise the
    larger and smaller value at the ends, rounded outward"""
    r = getattr(make(a, b), name)()
    ends = [library(name, x) for x in (a, b)]
    maximum, minimum = EXTREMA[name]
    if has_point(a, b, maximum, 4):
        assert r.b >= 1, (a, b)
    elif abs((b - a) - math.pi) > 1e-15:
        assert just_above(r.b, max(ends)), (a, b)
    if has_point(a, b, minimum, 4):
        assert r.a <= -1, (a, b)
    elif abs((b - a) - math.pi) > 1e-15:
        assert just_below(r.a, min(ends)), (a, b)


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
        assert just_below(r.a, library("tan", a)), (a, b)
        assert just_above(r.b, library("tan", b)), (a, b)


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


def power(base, n):
    """base**n, after checking that **= gives the same"""
    r = base**flint(n)
    f = flint(base)
    f **= flint(n)
    assert repr((f.a, f.b, f.v)) == repr((r.a, r.b, r.v))
    return r


def test_even_power_of_interval_around_zero():
    r = power(make(-1, 1), 2)
    assert r.a == 0
    assert 1 <= r.b <= up2(1)


@pytest.mark.parametrize("n, lower", [(-1, -INF), (-2, 1.0)])
def test_negative_power_of_interval_around_zero(n, lower):
    r = power(make(-1, 1), n)
    assert r.a <= lower
    assert r.b == INF


@pytest.mark.parametrize("a, b, n, lower, upper", [
    (-1, 0.0, -1, -INF, -1), (-1, -0.0, -1, -INF, -1),
    (0.0, 1, -1, 1, INF), (-0.0, 1, -1, 1, INF),
    (-2, 0.0, -2, 0.25, INF), (-0.0, 2, -2, 0.25, INF),
    (-2, 0.0, 2, 0, 4), (-0.0, 2, 3, 0, 8), (-2, 0.0, 3, -8, 0),
    (-2, 3, 0, 1, 1), (-INF, 1, 2, 0, INF), (-INF, INF, 3, -INF, INF),
])
def test_integer_power_touching_zero(a, b, n, lower, upper):
    r = power(make(a, b, b), n)
    assert down2(down2(lower)) <= r.a <= lower
    assert upper <= r.b <= up2(up2(upper))


# The C library may be off by some ULP, and differs per platform
SLACK = Fraction(1000, 2**53)


def test_integer_power_random_intervals():
    rng = random.Random(7)
    for _ in range(SAMPLES):
        n = rng.randint(-5, 6)
        scale = 2.0**rng.randint(-60, 60)
        a, b = sorted(rng.uniform(-1, 1) * scale for _ in range(2))
        a, b = rng.choice([(a, b), (a, b), (min(a, -b), 0.0), (0.0, abs(b))])
        a, b = min(a, b), max(a, b)
        r = power(make(a, b), n)
        assert r.a <= r.b
        points = [a, b, *(rng.uniform(a, b) for _ in range(5))]
        if a <= 0 <= b:
            points += [0.0, a * 1e-9, b * 1e-9]
        for p in points:
            if p == 0 and n < 0:
                # The pole is reached from each side that has points
                assert b == 0 or r.b == INF
                assert a == 0 or (r.a == -INF if n % 2 else r.b == INF)
                continue
            exact = Fraction(p)**n
            slack = abs(exact) * SLACK
            assert r.a == -INF or Fraction(r.a) <= exact + slack, (a, b, n)
            assert r.b == INF or exact - slack <= Fraction(r.b), (a, b, n)


def test_power_of_nonnegative_base_random_intervals():
    rng = random.Random(8)
    for _ in range(SAMPLES):
        a, b = sorted(rng.uniform(0, 4) for _ in range(2))
        a = rng.choice([a, a, 0.0, -0.0])
        c, d = sorted(rng.uniform(-4, 4) for _ in range(2))
        r = make(a, b)**make(c, d)
        for _ in range(5):
            p, q = rng.uniform(a, b), rng.uniform(c, d)
            if p > 0:
                exact = p**q
                assert r.a <= exact * (1 + 1e-12)
                assert exact * (1 - 1e-12) <= r.b
        if a == 0 and c < 0:
            assert r.b == INF


@pytest.mark.parametrize("n", [make(1.5, 1.5), make(2, 3), make(1.9, 2.1)],
                         ids=["1.5", "[2, 3]", "[1.9, 2.1]"])
def test_negative_base_needs_an_exact_integer(n):
    for base in (make(-2, -1), make(-1, 1), make(-1, 0)):
        r = base**n
        assert math.isnan(r.a) and math.isnan(r.b) and math.isnan(r.v)


@pytest.mark.parametrize("zero", [0.0, -0.0])
@pytest.mark.parametrize("x, angle", [
    (make(-2, -1), math.atan2(-0.5, -1.5)),
    (make(-1, 1), math.atan2(-0.5, 0.5)),
    (make(0, 1), math.atan2(-0.5, 0.5)),
], ids=["x < 0", "x spans 0", "x from 0"])
def test_atan2_y_up_to_zero(x, angle, zero):
    r = make(-1, zero).arctan2(x)
    assert r.a <= angle <= r.b
    assert down2(-math.pi) <= r.a
    assert r.b <= up2(0)


def contains_angle(r, angle):
    return any(r.a - 1e-12 <= angle + 2 * k * math.pi <= r.b + 1e-12
               for k in (-1, 0, 1))


def test_atan2_random_boxes():
    """Sides at zero, of either sign, are where the branches meet"""
    rng = random.Random(9)

    def side():
        a, b = sorted(rng.uniform(-1, 1) for _ in range(2))
        zero = rng.choice([0.0, -0.0])
        return rng.choice([(a, b), (a, b), (-abs(a), zero), (zero, abs(a)),
                           (a, a), (zero, zero)])

    for _ in range(3 * SAMPLES):
        y, x = side(), side()
        r = make(*y).arctan2(make(*x))
        assert r.a <= r.b, (y, x)
        assert r.b - r.a <= 2 * math.pi + 1e-14, (y, x)
        ys = [*y, *(rng.uniform(*y) for _ in range(4))]
        xs = [*x, *(rng.uniform(*x) for _ in range(4))]
        ys += [0.0] if y[0] <= 0 <= y[1] else []
        xs += [0.0] if x[0] <= 0 <= x[1] else []
        for q in ys:
            for p in xs:
                # + 0.0: the sign of a zero x is no part of its value
                angle = math.atan2(q, p + 0.0)
                assert contains_angle(r, angle), (y, x, q, p)


def test_atan2_of_exact_zeros():
    for y, x in [(0.0, 1.0), (0.0, -1.0), (-0.0, -1.0), (0.0, 0.0),
                 (-0.0, 0.0)]:
        r = make(y, y).arctan2(make(x, x))
        assert r.a <= math.atan2(y, x) <= r.b
        assert r.b - r.a < 1e-14


def test_atan2_nan():
    nan = make(math.nan, math.nan, math.nan)
    for y, x in [(nan, flint(1)), (flint(1), nan)]:
        r = y.arctan2(x)
        assert math.isnan(r.a) and math.isnan(r.b) and math.isnan(r.v)
