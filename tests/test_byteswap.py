# Copyright (c) 2023, Jef Wagner <jefwagner@gmail.com>
# SPDX-License-Identifier: MIT
"""Tests for byteswap on flint arrays.

A flint is three doubles (a, b, v); byteswap reverses the bytes of each
double. It used to segfault (npyflint_copyswapn mishandled the in-place
swap, src=NULL).
"""
import numpy as np
import pytest

from flint import flint


DOUBLES_PER_FLINT = 3


def make_flint(a, b, v):
    """A flint with the given bounds and tracked value."""
    x = flint(0)
    x.__setstate__((a, b, v))
    return x


def sample_array(n=12):
    """A flint array with distinct, asymmetric byte patterns in every double,
    plus the special values."""
    vals = [make_flint(-np.inf, np.inf, np.nan),
            make_flint(-0.0, 0.0, -0.0)]
    vals += [make_flint(1.5 * i - 1.0, 1.5 * i + 0.25, 1.5 * i + 1e-9)
             for i in range(n - len(vals))]
    out = np.empty(len(vals), dtype=flint)
    for i, x in enumerate(vals):
        out[i] = x
    return out


def swapped_bytes(arr):
    """The bytes of `arr` (as if contiguous) with each double reversed,
    computed with numpy's float64 byteswap."""
    d = np.frombuffer(np.ascontiguousarray(arr).tobytes(), dtype=np.float64)
    return d.byteswap().tobytes()


def raw(arr):
    return np.ascontiguousarray(arr).tobytes()


# ---- checks ----

def check_contiguous():
    a = sample_array()
    before = raw(a)
    s = a.byteswap()
    assert raw(a) == before, "byteswap() changed its source"
    assert s.dtype == a.dtype and s.shape == a.shape
    assert raw(s) == swapped_bytes(a)
    assert raw(s.byteswap()) == before


def check_strided():
    base = sample_array(24)
    for view in (base[::2], base[1::3], base[::-1],
                 base.reshape(4, 6)[:, 1::2], base.reshape(4, 6).T):
        before_base = raw(base)
        before = raw(view)
        s = view.byteswap()
        assert raw(base) == before_base, "byteswap() changed its source"
        assert raw(s) == swapped_bytes(view)
        assert raw(s.byteswap()) == before


def check_inplace_contiguous():
    a = sample_array()
    before = raw(a)
    r = a.byteswap(inplace=True)
    assert r is a
    assert raw(a) == swapped_bytes(np.frombuffer(before, dtype=flint))
    a.byteswap(inplace=True)
    assert raw(a) == before


def check_inplace_strided():
    base = sample_array(24)
    before = raw(base)
    view = base[1::3]
    expected_view = swapped_bytes(view)
    view.byteswap(inplace=True)
    assert raw(view) == expected_view
    # elements outside the view are untouched
    mask = np.ones(len(base), dtype=bool)
    mask[1::3] = False
    assert raw(base[mask]) == raw(np.frombuffer(before, dtype=flint)[mask])
    view.byteswap(inplace=True)
    assert raw(base) == before

    base2 = sample_array(24).reshape(4, 6)
    before2 = raw(base2)
    base2.T.byteswap(inplace=True)
    assert raw(base2) == swapped_bytes(np.frombuffer(before2, dtype=flint))
    base2[:, ::2].byteswap(inplace=True)
    base2[:, 1::2].byteswap(inplace=True)
    assert raw(base2) == before2


def check_single_element():
    a = sample_array(3)
    one = a[2:3]
    assert raw(one.byteswap()) == swapped_bytes(one)
    assert raw(one.byteswap().byteswap()) == raw(one)


@pytest.mark.parametrize("check", [
    check_contiguous,
    check_strided,
    check_inplace_contiguous,
    check_inplace_strided,
    check_single_element,
])
def test_byteswap(check):
    check()
