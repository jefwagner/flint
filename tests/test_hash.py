"""Tests for flint.__hash__.

A flint hashes its tracked value ``v`` with Python's float hash:
``hash(f) == hash(float(f.v))`` for every non-NaN ``v``. A NaN ``v`` hashes
the way Python hashes a NaN float, by object identity. The hash does not
agree with overlap equality: flints with different ``v`` may be ``==`` and
still hash differently.
"""
import math
import sys

import pytest

from flint import flint

XFAIL_HASH = pytest.mark.xfail(
    strict=True, reason="pyflint_hash hashes the pointer &f, not the flint")


def make_flint(a, b, v):
    """A flint with the given bounds and tracked value."""
    x = flint(0)
    x.__setstate__((a, b, v))
    return x


VALUES = [
    0.0, -0.0, 1.5, -1.5, 2.0, 0.1, 1e300, -1e-300, 5e-324, -5e-324,
    sys.float_info.max, sys.float_info.min, 2.0**52 + 1, 12345678.9,
    math.inf, -math.inf,
]


@XFAIL_HASH
def test_hash_equal_for_same_value():
    for v in VALUES:
        assert hash(flint(v)) == hash(flint(v))


@XFAIL_HASH
def test_hash_equal_for_different_arithmetic_paths():
    paths = [flint(1.5), flint(3.0) / 2, flint(0.5) + 1, flint(0.75) * 2,
             flint(2.5) - 1, -flint(-1.5)]
    assert {p.v for p in paths} == {1.5}
    assert len({hash(p) for p in paths}) == 1


@XFAIL_HASH
def test_hash_equal_for_same_value_different_bounds():
    x = make_flint(1.0, 2.0, 1.5)
    y = make_flint(1.4, 1.6, 1.5)
    assert hash(x) == hash(y)


@XFAIL_HASH
@pytest.mark.parametrize("v", VALUES)
def test_hash_is_float_hash_of_v(v):
    assert hash(flint(v)) == hash(float(flint(v).v))


@XFAIL_HASH
def test_hash_of_signed_zeros():
    assert hash(flint(0.0)) == hash(flint(-0.0)) == hash(0.0) == 0


@XFAIL_HASH
def test_hash_of_infinities():
    assert hash(flint(math.inf)) == hash(math.inf)
    assert hash(flint(-math.inf)) == hash(-math.inf)


@XFAIL_HASH
def test_hash_of_integral_values_matches_int():
    for n in [0, 1, -1, 2, 1000, -(2**40)]:
        assert hash(flint(n)) == hash(n)


def test_hash_of_nan_flint_does_not_raise():
    for x in [flint(math.nan), make_flint(math.nan, math.nan, math.nan),
              make_flint(0.0, 1.0, math.nan)]:
        assert isinstance(hash(x), int)
        assert hash(x) == hash(x)


def test_nan_flint_is_never_equal():
    """A NaN-v flint hashes by identity, which is consistent only if it is
    never == anything, itself included."""
    x = flint(math.nan)
    y = make_flint(0.0, 1.0, math.nan)
    for a in [x, y]:
        assert not (a == a)
        assert a != a
        for b in [x, y, flint(0.5), flint(math.inf), 0.5]:
            assert not (a == b)
            assert not (b == a)


@XFAIL_HASH
def test_flint_as_dict_key():
    d = {flint(1.5): "a", flint(-0.0): "z", flint(math.inf): "i"}
    assert d[flint(1.5)] == "a"
    assert d[flint(3.0) / 2] == "a"
    assert d[flint(0.0)] == "z"
    assert d[flint(math.inf)] == "i"


@XFAIL_HASH
def test_flint_in_set():
    s = {flint(1.5), flint(1.5), flint(3.0) / 2, flint(2.0)}
    assert len(s) == 2
    assert flint(1.5) in s
    assert flint(0.5) + 1.5 in s


@XFAIL_HASH
def test_nan_flint_in_dict_by_identity():
    """Like a NaN float (Python >= 3.10), a NaN-v flint hashes by identity:
    _Py_HashDouble(self, nan) is the pointer hash, object.__hash__."""
    x = flint(math.nan)
    assert hash(x) == object.__hash__(x)
    d = {x: 1}
    assert d[x] == 1
    assert flint(math.nan) not in d
