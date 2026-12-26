"""How flint treats the other operand: numbers of any type, ints too big for
a float, and things that aren't numbers

A flint should behave like a float here: huge ints raise OverflowError
(== and != answer instead), and with a non-number the operators return
NotImplemented, so that == is False and the others raise TypeError.
"""
import gc
import math
import operator
import tracemalloc
from decimal import Decimal
from fractions import Fraction

import numpy as np
import pytest

from flint import flint

BIG = 10**400

ARITHMETIC = {
    "+": (operator.add, operator.iadd),
    "-": (operator.sub, operator.isub),
    "*": (operator.mul, operator.imul),
    "/": (operator.truediv, operator.itruediv),
    "**": (operator.pow, operator.ipow),
}
ORDERING = [operator.lt, operator.le, operator.gt, operator.ge]


class WithFloat:
    def __float__(self):
        return 2.0


class WithIndex:
    def __index__(self):
        return 2


class BadFloat:
    def __float__(self):
        raise ValueError("no float today")


class Reflected:
    """Has no float value, but knows what to do with a flint"""
    def __radd__(self, other):
        return "radd"

    def __eq__(self, other):
        return "eq"

    def __gt__(self, other):
        return "gt"


NOT_NUMBERS = {
    "str": "1",
    "bytes": b"1",
    "bytearray": bytearray(b"1"),
    "np.str_": np.str_("1"),
    "None": None,
    "list": [1],
    "complex": 1j,
    "object": object(),
}
not_numbers = pytest.mark.parametrize("x", NOT_NUMBERS.values(),
                                      ids=NOT_NUMBERS)
arithmetic = pytest.mark.parametrize("op", ARITHMETIC)


def bits(f):
    """The three members as hex strings: compares NaN and -0.0 exactly"""
    return tuple(float(x).hex() for x in (f.a, f.b, f.v))


def check_arithmetic_raises(error, op, x):
    """f op x, x op f and f op= x all raise, and f keeps its value"""
    plain, iop = ARITHMETIC[op]
    f = flint(1)
    before = bits(f)
    calls = [lambda: plain(f, x), lambda: iop(f, x)]
    # A flint is a np.generic, which exports its raw bytes, so bytes + flint
    # concatenates them, as bytes + np.float64 does: not flint's to refuse
    if not (op == "+" and isinstance(x, (bytes, bytearray))):
        calls.append(lambda: plain(x, f))
    for call in calls:
        with pytest.raises(error):
            call()
        assert bits(f) == before


# ---- A. Huge ints ----

@pytest.mark.parametrize("n", [
    0, 2**53 - 1, -(2**53 - 1), 2**63, -2**63, 2**64 + 1, 2**70, -2**70,
    10**308])
def test_construct_from_int(n):
    f = flint(n)
    assert Fraction(f.a) <= n <= Fraction(f.b)
    assert f.v == float(n)
    if abs(n) < 2**53:
        assert f.a == f.b


@pytest.mark.parametrize("n", [BIG, -BIG], ids=["BIG", "-BIG"])
def test_construct_from_huge_int(n):
    with pytest.raises(OverflowError):
        flint(n)


@arithmetic
@pytest.mark.parametrize("n", [BIG, -BIG, Fraction(BIG)],
                         ids=["BIG", "-BIG", "Fraction"])
def test_huge_int_arithmetic(op, n):
    check_arithmetic_raises(OverflowError, op, n)


@pytest.mark.parametrize("n", [BIG, -BIG], ids=["BIG", "-BIG"])
def test_huge_int_comparison(n):
    f = flint(1)
    assert (f == n) is False
    assert (n == f) is False
    assert (f != n) is True
    assert (n != f) is True
    for compare in ORDERING:
        with pytest.raises(OverflowError):
            compare(f, n)
        with pytest.raises(OverflowError):
            compare(n, f)


def test_huge_int_arrays():
    a = np.array([flint(1), flint(2)])
    with pytest.raises(OverflowError):
        a[0] = BIG
    assert bits(a[0]) == bits(flint(1))
    with pytest.raises(OverflowError):
        np.array([BIG], dtype=flint)
    for op in (operator.add, operator.eq, operator.lt):
        with pytest.raises(OverflowError):
            op(a, BIG)


# ---- B. Things that aren't numbers ----

@not_numbers
def test_not_a_number_equality(x):
    f = flint(1)
    assert not (f == x)
    assert not (x == f)
    assert f != x
    assert x != f


def test_not_a_number_in_list():
    assert flint(1) not in [None, "1"]
    assert flint(1) in [None, "1", 1]


# Without bytes and bytearray: Python may order those against a flint's raw
# bytes, as it does for np.float64
@pytest.mark.parametrize("name", ["str", "np.str_", "None", "list", "complex",
                                  "object"])
@pytest.mark.parametrize("compare", ORDERING)
def test_not_a_number_ordering(compare, name):
    x = NOT_NUMBERS[name]
    f = flint(1)
    with pytest.raises(TypeError):
        compare(f, x)
    with pytest.raises(TypeError):
        compare(x, f)


@not_numbers
@arithmetic
def test_not_a_number_arithmetic(op, x):
    check_arithmetic_raises(TypeError, op, x)


@pytest.mark.parametrize("name", ["str", "bytes", "bytearray", "np.str_",
                                  "None", "complex"])
def test_not_a_number_assignment(name):
    a = np.array([flint(3)])
    with pytest.raises(TypeError):
        a[0] = NOT_NUMBERS[name]
    assert bits(a[0]) == bits(flint(3))


def test_reflected_operand():
    f, r = flint(1), Reflected()
    assert f + r == "radd"
    assert (f == r) == "eq"
    assert (f < r) == "gt"


def test_float_error_propagates():
    f, bad = flint(1), BadFloat()
    a = np.array([flint(3)])
    for call in (lambda: f + bad, lambda: bad + f, lambda: f == bad,
                 lambda: f < bad, lambda: operator.setitem(a, 0, bad)):
        with pytest.raises(ValueError, match="no float today"):
            call()


# ---- C. Numbers still work ----

NUMBERS = {
    "int": 2,
    "bool": True,
    "float": 0.1,
    "np.float32": np.float32(0.1),
    "np.int64": np.int64(3),
    "Decimal": Decimal("0.1"),
    "Fraction": Fraction(1, 3),
    "0-d array": np.array(0.1),
    "__float__": WithFloat(),
    "__index__": WithIndex(),
}


@pytest.mark.parametrize("x", NUMBERS.values(), ids=NUMBERS)
def test_numeric_operands(x):
    f = flint(1.5)
    d = x.__index__() if isinstance(x, WithIndex) else float(x)
    for op, (plain, iop) in ARITHMETIC.items():
        # Only ** takes an integer as exact; the others widen it like a float
        exact = op == "**" and isinstance(x, (int, np.integer, WithIndex))
        expected = plain(f, flint(operator.index(x)) if exact else d)
        assert bits(plain(f, x)) == bits(expected)
        assert bits(iop(flint(f), x)) == bits(expected)
        assert plain(x, f).v == plain(d, f).v
    for compare in ORDERING + [operator.eq, operator.ne]:
        assert bool(compare(f, x)) == compare(f, d)
        assert bool(compare(x, f)) == compare(d, f)
    a, b = np.zeros(1, dtype=flint), np.zeros(1, dtype=flint)
    a[0], b[0] = x, d
    if isinstance(x, np.float32):
        # numpy uses its float32 -> flint cast, which widens by a float32 ULP
        b = np.array([x]).astype(flint)
    assert bits(a[0]) == bits(b[0])


@pytest.mark.parametrize("a", [
    np.array([2.0]), np.array([1.0, 3.0]), np.array([[1.0, 2.0], [3.0, 4.0]]),
    np.array([flint(1), flint(2)])], ids=["1", "2", "2x2", "flint"])
def test_array_operands(a):
    f = flint(1)
    operators = [plain for plain, _ in ARITHMETIC.values()]
    for op in operators:
        result, expected = op(f, a), op(np.array([f]), a)
        assert isinstance(result, np.ndarray)
        assert result.shape == a.shape
        assert ([bits(x) for x in result.flat]
                == [bits(x) for x in expected.flat])
    for op in ORDERING + [operator.eq, operator.ne]:
        result = op(f, a)
        assert isinstance(result, np.ndarray)
        assert result.tolist() == op(np.array([f]), a).tolist()


# ---- D. Methods, the interval setter and leaks ----

@pytest.mark.parametrize("name", ["hypot", "arctan2"])
def test_two_argument_methods(name):
    method = getattr(flint(3), name)
    expected = getattr(math, {"hypot": "hypot", "arctan2": "atan2"}[name])
    for x in (4, 4.0, flint(4)):
        assert method(x) == expected(3, 4)
    for args in (("1",), (None,), (), (1, 2)):
        with pytest.raises(TypeError):
            method(*args)
    with pytest.raises(OverflowError):
        method(BIG)


@pytest.mark.parametrize("value, error", [
    (("a", 2), ValueError),
    (("1", "2"), ValueError),
    ((1,), ValueError),
    ((1, 2, 3, 4), ValueError),
    (5, ValueError),
    ((1, None), ValueError),
    ((1, 2, None), ValueError),
    ((1, BIG), OverflowError),
], ids=lambda p: None)
def test_set_interval_errors(value, error):
    f = flint(7)
    with pytest.raises(error):
        f.interval = value
    assert bits(f) == bits(flint(7))


def test_operands_do_not_leak():
    calls = 5000
    f, g = flint(1), flint(1)
    # Distinct objects per call, so that a leak of any one of them shows
    def call():
        f + 2.5
        2.5 + f
        operator.iadd(flint(1), 2)
        f == 2
        f == "1"
        f == BIG
        f.hypot(2)
        f ** 1000
        f ** np.int64(1000)
        f ** WithIndex()
        g.interval = (1, 2)
        g.interval = [1, 2, 1.5]
        for fails in (lambda: f + BIG, lambda: f ** BIG, lambda: f + "1", lambda: f < None,
                      lambda: f.hypot("1")):
            try:
                fails()
            except (TypeError, OverflowError):
                pass

    for _ in range(100):
        call()
    gc.collect()
    tracemalloc.start()
    try:
        before, _ = tracemalloc.get_traced_memory()
        for _ in range(calls):
            call()
        gc.collect()
        after, _ = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    # One leaked float per call would be about 120 KB
    assert after - before < 32 * 1024


# ---- E. Integer operands of ** are exact ----

@pytest.mark.parametrize("n", [
    0, 1, 2, 3, -1, -2, -3, 10, True, False, 2**53 - 1, 2**53 + 2, 2**70,
    np.int8(3), np.int64(2), np.int64(-3), np.uint64(2), np.uint64(2**64 - 1),
    WithIndex()], ids=lambda n: type(n).__name__
    + " " + str(operator.index(n)))
@pytest.mark.parametrize("base", [flint(-2), flint(3), flint(0.5), flint(0)],
                         ids=repr)
def test_power_with_integer_exponent(base, n):
    expected = bits(base**flint(operator.index(n)))
    assert bits(base**n) == expected
    f = flint(base)
    f **= n
    assert bits(f) == expected


@pytest.mark.parametrize("n", [0, 1, 2, -2, 3, True, 2**70])
def test_power_with_integer_base(n):
    for exponent in (flint(2), flint(3), flint(-1)):
        assert bits(n**exponent) == bits(flint(n)**exponent)


def test_negative_base_squared():
    r = flint(-2)**2
    assert r.a <= 4 <= r.b
    assert r.v == 4


def test_power_with_float_exponent_is_inexact():
    """A float is widened, and a negative base needs an integer"""
    for x in (2.0, np.float64(2)):
        assert math.isnan((flint(-2)**x).v)
        assert (flint(2)**x).eps > (flint(2)**2).eps


def test_other_operators_still_widen_integers():
    f = flint(3)
    for op in "+-*/":
        plain, _ = ARITHMETIC[op]
        assert bits(plain(f, 2)) == bits(plain(f, 2.0))
