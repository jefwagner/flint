# Copyright (c) 2023, Jef Wagner <jefwagner@gmail.com>
# SPDX-License-Identifier: MIT
"""Tests for pickling flint scalars and flint arrays.

A pickled flint must unpickle to bit-identical bounds and tracked value
under every pickle protocol from 2 to the highest, including +-0.0, +-inf
and NaN.
"""
import copy
import pickle
import struct

import numpy as np
import pytest

from flint import flint


PROTOCOLS = list(range(2, pickle.HIGHEST_PROTOCOL + 1))

NEG_NAN = -np.float64(np.nan)  # NaN with the sign bit set


def make_flint(a, b, v):
    """A flint with the given bounds and tracked value."""
    x = flint(0)
    x.__setstate__((a, b, v))
    return x


def bits(d):
    return struct.pack("<d", d)


def flint_bits(x):
    return (bits(x.a), bits(x.b), bits(x.v))


SCALARS = [
    flint(1.5),
    flint(0.2) * 3,
    flint(1) / 3,
    make_flint(1.0, 2.0, 1.25),
    make_flint(-0.0, 0.0, -0.0),
    make_flint(0.0, -0.0, 0.0),
    make_flint(-np.inf, np.inf, 0.0),
    make_flint(np.inf, np.inf, np.inf),
    make_flint(-np.inf, -np.inf, -np.inf),
    make_flint(np.nan, np.nan, np.nan),
    make_flint(NEG_NAN, np.nan, NEG_NAN),
    make_flint(-np.inf, np.nan, 5e-324),
]


def sample_array(n=24):
    vals = (SCALARS * (n // len(SCALARS) + 1))[:n]
    out = np.empty(n, dtype=flint)
    for i, x in enumerate(vals):
        out[i] = x
    return out


def raw(arr):
    return np.ascontiguousarray(arr).tobytes()


PICKLE_BROKEN = pytest.mark.xfail(
    strict=True,
    reason="flint's tp_name has no module path, so pickle looks the type up "
           "in builtins; and __reduce__ rebuilds with flint(a, b, v), which "
           "the one-argument constructor rejects",
)


@PICKLE_BROKEN
@pytest.mark.parametrize("protocol", PROTOCOLS)
@pytest.mark.parametrize("index", range(len(SCALARS)))
def test_scalar_round_trip(protocol, index):
    x = SCALARS[index]
    y = pickle.loads(pickle.dumps(x, protocol=protocol))
    assert type(y) is type(x)
    assert flint_bits(y) == flint_bits(x)


@PICKLE_BROKEN
@pytest.mark.parametrize("protocol", PROTOCOLS)
def test_scalar_in_container_round_trip(protocol):
    data = {"xs": SCALARS, "t": (SCALARS[0], SCALARS[-1])}
    out = pickle.loads(pickle.dumps(data, protocol=protocol))
    assert [flint_bits(x) for x in out["xs"]] == [flint_bits(x) for x in SCALARS]
    assert flint_bits(out["t"][1]) == flint_bits(SCALARS[-1])


@PICKLE_BROKEN
@pytest.mark.parametrize("protocol", PROTOCOLS)
@pytest.mark.parametrize("make_view", [
    pytest.param(lambda a: a, id="1d"),
    pytest.param(lambda a: a.reshape(4, 6), id="2d"),
    pytest.param(lambda a: a.reshape(4, 6).T, id="2d-fortran"),
    pytest.param(lambda a: a[::3], id="1d-strided"),
    pytest.param(lambda a: a[::-1], id="1d-reversed"),
    pytest.param(lambda a: a.reshape(4, 6)[1:, ::2], id="2d-strided"),
    pytest.param(lambda a: a[:1], id="one-element"),
    pytest.param(lambda a: a[:0], id="empty"),
])
def test_array_round_trip(protocol, make_view):
    a = make_view(sample_array())
    b = pickle.loads(pickle.dumps(a, protocol=protocol))
    assert isinstance(b, np.ndarray)
    assert b.dtype == a.dtype
    assert b.dtype.type is flint
    assert b.shape == a.shape
    assert raw(b) == raw(a)
    for x, y in zip(a.flat, b.flat):
        assert isinstance(y, flint)
        assert flint_bits(y) == flint_bits(x)


def test_copy_and_deepcopy():
    for x in SCALARS:
        assert flint_bits(copy.copy(x)) == flint_bits(x)
        assert flint_bits(copy.deepcopy(x)) == flint_bits(x)
    a = sample_array().reshape(4, 6)
    assert raw(copy.deepcopy(a)) == raw(a)
