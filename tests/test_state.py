"""Tests for __getstate__, __reduce__ and __reduce_ex__: no leaks, and the
recipes rebuild a flint bit for bit.

``__reduce__`` and ``__reduce_ex__`` both return ``(type, (v,), (a, b, v))``:
call ``type(v)``, then ``__setstate__((a, b, v))``.
"""
import gc
import math
import pickle
import struct
import tracemalloc

import pytest

from flint import flint

XFAIL_LEAK = pytest.mark.xfail(
    strict=True,
    reason="Py_BuildValue('O...', PyFloat_FromDouble(...)) leaks each float")
XFAIL_REDUCE = pytest.mark.xfail(
    strict=True, reason="__reduce__ returns (type, (a, b, v)), not a recipe")

CALLS = 20000
# A leak of one float per call is ~24 bytes per call, so ~470 KiB over
# CALLS calls; allow a little noise from the interpreter.
MAX_GROWTH = 32 * 1024


def make_flint(a, b, v):
    """A flint with the given bounds and tracked value."""
    x = flint(0)
    x.__setstate__((a, b, v))
    return x


def bits(d):
    return struct.pack("<d", d)


def flint_bits(x):
    return bits(x.a), bits(x.b), bits(x.v)


SAMPLES = [
    flint(1.5),
    make_flint(1.0, 2.0, 1.75),
    flint(0.1) * 3,
    make_flint(-0.0, 0.0, -0.0),
    make_flint(0.0, -0.0, 0.0),
    flint(math.inf),
    flint(-math.inf),
    flint(math.nan),
    make_flint(math.nan, -math.nan, math.nan),
    make_flint(5e-324, 1e-323, 5e-324),
]


def growth(call):
    """Bytes still allocated after CALLS calls of ``call``."""
    for _ in range(100):
        call()
    gc.collect()
    tracemalloc.start()
    try:
        before, _ = tracemalloc.get_traced_memory()
        for _ in range(CALLS):
            call()
        gc.collect()
        after, _ = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return after - before


@XFAIL_LEAK
def test_getstate_does_not_leak():
    x = make_flint(1.0, 2.0, 1.5)
    assert growth(x.__getstate__) < MAX_GROWTH


@XFAIL_LEAK
def test_reduce_does_not_leak():
    x = make_flint(1.0, 2.0, 1.5)
    assert growth(x.__reduce__) < MAX_GROWTH


@pytest.mark.parametrize("protocol", range(pickle.HIGHEST_PROTOCOL + 1))
def test_reduce_ex_does_not_leak(protocol):
    x = make_flint(1.0, 2.0, 1.5)
    assert growth(lambda: x.__reduce_ex__(protocol)) < MAX_GROWTH


def test_pickle_does_not_leak():
    x = make_flint(1.0, 2.0, 1.5)
    assert growth(lambda: pickle.loads(pickle.dumps(x))) < MAX_GROWTH


def rebuild(recipe):
    """Rebuild an object from a reduce recipe (callable, args, state)."""
    func, args, state = recipe
    obj = func(*args)
    obj.__setstate__(state)
    return obj


@XFAIL_REDUCE
@pytest.mark.parametrize("index", range(len(SAMPLES)))
def test_reduce_rebuilds_bit_for_bit(index):
    x = SAMPLES[index]
    y = rebuild(x.__reduce__())
    assert type(y) is flint
    assert flint_bits(y) == flint_bits(x)


@pytest.mark.parametrize("protocol", range(pickle.HIGHEST_PROTOCOL + 1))
@pytest.mark.parametrize("index", range(len(SAMPLES)))
def test_reduce_ex_rebuilds_bit_for_bit(index, protocol):
    x = SAMPLES[index]
    y = rebuild(x.__reduce_ex__(protocol))
    assert type(y) is flint
    assert flint_bits(y) == flint_bits(x)


@XFAIL_REDUCE
def test_reduce_matches_reduce_ex():
    x = make_flint(1.0, 2.0, 1.75)
    assert x.__reduce__() == x.__reduce_ex__(pickle.HIGHEST_PROTOCOL)


def test_getstate_values():
    x = make_flint(1.0, 2.0, 1.75)
    state = x.__getstate__()
    assert state == (1.0, 2.0, 1.75)
    assert all(type(s) is float for s in state)
