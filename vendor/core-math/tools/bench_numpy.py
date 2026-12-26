"""Nanoseconds per element for arrays of flints, as JSON or as a comparison

usage: python bench_numpy.py OUT.json            measure the installed flint
       python bench_numpy.py --compare A B...    ratios of B... to A
"""
import functools
import json
import sys
import timeit


def measure():
    import numpy as np
    from flint import flint, numpy_flint
    n = 5000
    rng = np.random.default_rng(0)
    x, y = rng.uniform(-10, 10, n), rng.uniform(-5, 5, n)
    f, g = x.astype(flint), y.astype(flint)
    positive = (abs(x) + 0.1).astype(flint)
    above_1 = (abs(x) + 1.1).astype(flint)
    inside_1 = (x / 10.1).astype(flint)
    one = flint(1.1)
    tests = {"x + y": lambda: f + g, "x**y": lambda: positive**g,
             "hypot": lambda: np.hypot(f, g),
             "arctan2": lambda: np.arctan2(f, g)}
    for names, a in (("cbrt exp exp2 expm1 sin cos tan arctan sinh cosh tanh "
                      "arcsinh", f), ("log log2 log10 log1p", positive),
                     ("arccosh", above_1), ("arcsin arccos arctanh", inside_1)):
        for name in names.split():
            tests[name] = functools.partial(getattr(np, name), a)
    tests["one sin"] = lambda: [one.sin() for _ in range(n)]
    times = {name: min(timeit.repeat(call, number=1, repeat=60)) / n * 1e9
             for name, call in tests.items()}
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
