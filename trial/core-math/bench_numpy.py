"""Nanoseconds per element for arrays of flints, as JSON or as a comparison

usage: python bench_numpy.py OUT.json            measure the installed flint
       python bench_numpy.py --compare A B...    ratios of B... to A
"""
import json
import sys
import timeit


def measure():
    import numpy as np
    from flint import flint, numpy_flint
    n = 20000
    rng = np.random.default_rng(0)
    x, y = rng.uniform(-10, 10, n), rng.uniform(-5, 5, n)
    f, g, p = (a.astype(flint) for a in (x, y, abs(x) + 0.1))
    one = flint(1.1)
    tests = {"x + y": (lambda: f + g, n), "sin": (lambda: np.sin(f), n),
             "cos": (lambda: np.cos(f), n), "cbrt": (lambda: np.cbrt(f), n),
             "x**y": (lambda: p**g, n), "exp": (lambda: np.exp(f), n),
             "one sin": (lambda: [one.sin() for _ in range(n)], n)}
    times = {name: min(timeit.repeat(call, number=1, repeat=40)) / size * 1e9
             for name, (call, size) in tests.items()}
    return {"library": getattr(numpy_flint, "_math_library", "system"),
            "times": times}


if sys.argv[1] == "--compare":
    results = [json.load(open(path)) for path in sys.argv[2:]]
    base = results[0]["times"]
    print(" " * 9 + "".join(f"{r['library']:>18}" for r in results))
    for name in base:
        print(f"{name:9}" + "".join(
            f"{r['times'][name]:9.1f} ({r['times'][name] / base[name]:5.2f}x)"
            for r in results))
else:
    json.dump(measure(), open(sys.argv[1], "w"))
