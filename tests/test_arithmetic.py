"""Containment tests for + - * / and their in-place versions

A flint must contain the exact result of the operation. The exact results
here come from fractions.Fraction, on fixed-seed random samples.

Operands with infinite bounds are left out on purpose: * and / don't handle
them yet (see backlog.md).
"""
import math
import operator
import random
from fractions import Fraction

import numpy as np
import pytest

from flint import flint

INF = math.inf
NAN = math.nan
SAMPLES = 2000

OPS = {
    "+": (operator.add, operator.iadd),
    "-": (operator.sub, operator.isub),
    "*": (operator.mul, operator.imul),
    "/": (operator.truediv, operator.itruediv),
}


# ---- Helpers ----

def make(a, b, v=None):
    """A flint with exactly these bounds (the constructor widens floats)"""
    if v is None:
        v = a + (b - a) / 2
    f = flint(0)
    f.__setstate__((a, b, v))
    return f


def bits(f):
    """The three members as hex strings: compares NaN and -0.0 exactly"""
    return tuple(float(x).hex() for x in (f.a, f.b, f.v))


def bounds(f):
    return (f.a, f.b)


def contains(f, exact):
    """True if the exact Fraction lies within the bounds of f"""
    above = f.a == -INF or (math.isfinite(f.a) and Fraction(f.a) <= exact)
    below = f.b == INF or (math.isfinite(f.b) and exact <= Fraction(f.b))
    return above and below


def inplace(iop, x, y):
    """x iop= y on a copy of x: in-place operators change the object"""
    return iop(flint(x), y)


def random_float(rng):
    return rng.choice((-1, 1)) * math.ldexp(rng.uniform(1, 2),
                                            rng.randint(-100, 100))


def random_interval(rng):
    """A wide interval; about half of them span zero"""
    a, b = sorted((rng.uniform(-10, 10), rng.uniform(-10, 10)))
    return make(a, b)


# ---- A. Divisors that contain zero ----

ZERO_DIVISORS = {
    "inside": make(-1.0, 2.0),
    "lower bound": make(0.0, 1.0),
    "upper bound": make(-1.0, 0.0),
    "zero": flint(0),
    "negative zero lower bound": make(-0.0, 1.0),
    "negative zero upper bound": make(-1.0, -0.0),
    "1 - 1": flint(1) - 1,
}


@pytest.mark.parametrize("d", ZERO_DIVISORS.values(), ids=ZERO_DIVISORS)
@pytest.mark.parametrize(
    "x", [flint(1), flint(-1), flint(0), make(-1.0, 1.0)],
    ids=["1", "-1", "0", "[-1, 1]"])
def test_divisor_containing_zero(x, d):
    assert bounds(x / d) == (-INF, INF)
    assert bounds(inplace(operator.itruediv, x, d)) == (-INF, INF)


def test_zero_divisor_keeps_tracked_value():
    assert (flint(1) / flint(0)).v == INF
    assert (flint(-1) / flint(0)).v == -INF
    assert math.isnan((flint(0) / flint(0)).v)
    assert (flint(1) / make(-1.0, 2.0, 0.5)).v == 2.0


def test_zero_divisor_plain_numbers():
    d = make(-1.0, 2.0)
    with np.errstate(all="ignore"):
        results = [1 / d, 1.0 / d, np.float64(1) / d,
                   flint(1) / 0, flint(1) / 0.0,
                   inplace(operator.itruediv, flint(1), 0)]
    for r in results:
        assert bounds(r) == (-INF, INF)


def test_zero_divisor_arrays():
    xs = [flint(1), flint(-1), flint(0), flint(3), flint(5), flint(-7)]
    ds = [flint(3), make(-1.0, 2.0), flint(0), flint(-3), make(0.0, 1.0),
          flint(7)]
    has_zero = [False, True, True, False, True, False]
    expected = [bits(x / d) for x, d in zip(xs, ds)]
    x, d = np.array(xs), np.array(ds)

    def check(result, expected=expected, has_zero=has_zero):
        assert [bits(r) for r in result] == expected
        for r, zero in zip(result, has_zero):
            assert (bounds(r) == (-INF, INF)) == zero

    with np.errstate(all="ignore"):
        # contiguous, reversed and strided
        check(x / d)
        check(x[::-1] / d[::-1], expected[::-1], has_zero[::-1])
        check(x[::2] / d[::2], expected[::2], has_zero[::2])
        # into an existing array, and in place
        out = np.zeros(len(xs), dtype=flint)
        np.true_divide(x, d, out=out)
        check(out)
        y = x.copy()
        y /= d
        check(y)
        # a scalar on either side
        check(flint(1) / d, [bits(flint(1) / e) for e in ds])
        check(x / flint(0), [bits(e / flint(0)) for e in xs],
              [True] * len(xs))
        check(x / flint(3), [bits(e / flint(3)) for e in xs],
              [False] * len(xs))


# ---- B. NaN and unchanged results ----

def test_divide_nan_operands():
    for x, d in [(flint(NAN), flint(0)), (flint(NAN), flint(2)),
                 (flint(1), flint(NAN))]:
        for r in (x / d, inplace(operator.itruediv, x, d)):
            assert math.isnan(r.a) and math.isnan(r.b) and math.isnan(r.v)


def test_divide_without_zero_is_unchanged():
    """Bit-identical to 0.4.0's formula when the divisor excludes zero"""
    rng = random.Random(20261226)
    checked = 0
    while checked < SAMPLES:
        x, d = random_interval(rng), random_interval(rng)
        if d.a <= 0 <= d.b:
            continue
        q = [x.a / d.a, x.a / d.b, x.b / d.a, x.b / d.b]
        expected = make(math.nextafter(min(q), -INF),
                        math.nextafter(max(q), INF), x.v / d.v)
        assert bits(x / d) == bits(expected)
        checked += 1


# ---- C. In-place matches plain ----

@pytest.mark.parametrize("op", OPS)
def test_inplace_matches_plain(op):
    plain, iop = OPS[op]
    rng = random.Random(1)
    for _ in range(SAMPLES):
        x = random_interval(rng)
        for y in (random_interval(rng), random_float(rng),
                  rng.randint(-1000, 1000)):
            assert bits(inplace(iop, x, y)) == bits(plain(x, y))


@pytest.mark.parametrize("op", ["*", "/"])
@pytest.mark.parametrize("x", [flint(3), make(-1.0, 2.0)],
                         ids=["3", "[-1, 2]"])
def test_inplace_with_itself(op, x):
    plain, iop = OPS[op]
    y = flint(x)
    expected = bits(plain(x, x))
    assert bits(iop(y, y)) == expected


# ---- D. Containment against Fraction ----

def check_containment(op, pairs, points):
    """Check every pair, plain, in place and as arrays

    points(x, y) gives exact operand values (Fractions) inside x and y.
    """
    plain, iop = OPS[op]
    xs, ys = zip(*pairs)
    with np.errstate(all="ignore"):
        array = plain(np.array(xs), np.array(ys))
        iarray = iop(np.array(xs), np.array(ys))
    for i, (x, y) in enumerate(pairs):
        results = {
            "plain": plain(x, y),
            "in-place": inplace(iop, x, y),
            "array": array[i],
            "in-place array": iarray[i],
        }
        for p, q in points(x, y):
            if op == "/" and q == 0:
                continue
            exact = plain(p, q)
            for path, r in results.items():
                assert contains(r, exact), (
                    f"{path}: {bits(x)} {op} {bits(y)} = {bits(r)} "
                    f"leaves out {p} {op} {q}")


def tracked_values(x, y):
    return [(Fraction(x.v), Fraction(y.v))]


@pytest.mark.parametrize("op", OPS)
def test_contains_exact_integers(op):
    """Exact operands, so nothing but the operation's own rounding helps"""
    rng = random.Random(2)
    top = 2**53 - 1
    pairs = [(flint(rng.randint(-top, top)), flint(rng.randint(-top, top)))
             for _ in range(SAMPLES)]
    check_containment(op, pairs, tracked_values)


@pytest.mark.parametrize("op", OPS)
def test_contains_exact_floats(op):
    rng = random.Random(3)
    pairs = [(flint(random_float(rng)), flint(random_float(rng)))
             for _ in range(SAMPLES)]
    check_containment(op, pairs, tracked_values)


@pytest.mark.parametrize("op", OPS)
def test_contains_exact_intervals(op):
    rng = random.Random(4)

    def inside(f):
        return [Fraction(p) for p in
                (f.a, f.b, rng.uniform(f.a, f.b), rng.uniform(f.a, f.b))]

    def points(x, y):
        return [(p, q) for p in inside(x) for q in inside(y)]

    pairs = [(random_interval(rng), random_interval(rng))
             for _ in range(SAMPLES)]
    check_containment(op, pairs, points)
