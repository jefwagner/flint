"""Write tests/core_math_cases.txt: arguments and exact results, from mpmath

usage: python gen_cases.py <core-math checkout>

Half of the arguments are random, half come from CORE-MATH's own lists of
worst cases (*.wc), the values that are the hardest to round. Each line is

    name x y result rest

y is 0 for functions of one argument. The numbers are the hex of the double's
bits. result is the exact value rounded to nearest, and result + rest is the
exact value to twice the precision of a double.
"""
import math
import random
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from pathlib import Path

import mpmath as mp

COUNT = 250
OUT = Path(__file__).resolve().parents[3] / "tests/core_math_cases.txt"
TINY = 5e-324


def cbrt(x):
    return mp.cbrt(x) if x >= 0 else -mp.cbrt(-x)


# name: function, domain (None is everything), largest argument
FUNCTIONS = {
    "pow": (mp.power, None, None),
    "hypot": (mp.hypot, None, None),
    "atan2": (mp.atan2, None, None),
    "cbrt": (cbrt, None, 1e300),
    "exp": (mp.exp, None, 745.0),
    "exp2": (lambda x: mp.power(2, x), None, 1075.0),
    "expm1": (mp.expm1, None, 709.0),
    "log": (mp.log, lambda x: x > 0, 1e300),
    "log2": (lambda x: mp.log(x) / mp.log(2), lambda x: x > 0, 1e300),
    "log10": (lambda x: mp.log(x) / mp.log(10), lambda x: x > 0, 1e300),
    "log1p": (mp.log1p, lambda x: x > -1, 1e300),
    "sin": (mp.sin, None, 1e300),
    "cos": (mp.cos, None, 1e300),
    "tan": (mp.tan, None, 1e300),
    "asin": (mp.asin, lambda x: abs(x) <= 1, 1.0),
    "acos": (mp.acos, lambda x: abs(x) <= 1, 1.0),
    "atan": (mp.atan, None, 1e300),
    "sinh": (mp.sinh, None, 710.0),
    "cosh": (mp.cosh, None, 710.0),
    "tanh": (mp.tanh, None, 40.0),
    "asinh": (mp.asinh, None, 1e300),
    "acosh": (mp.acosh, lambda x: x >= 1, 1e300),
    "atanh": (mp.atanh, lambda x: abs(x) < 1, 1.0),
}


def bits(x):
    return "%016x" % struct.unpack("<Q", struct.pack("<d", x))[0]


def to_double(q):
    """The nearest double, ties to even"""
    try:
        return float(q)     # int / int rounds correctly, subnormals too
    except OverflowError:
        return math.inf if q > 0 else -math.inf


def exact(name, args):
    """The result as a double, and what is left of the exact value"""
    with mp.workprec(2600 if name in ("sin", "cos", "tan") else 1400):
        y = FUNCTIONS[name][0](*map(mp.mpf, args))
    with mp.workprec(1000):     # snaps results that are exact
        y = +y
    s, man, exp, _ = y._mpf_
    q = Fraction(int(man)) * Fraction(2)**exp * (-1 if s else 1)
    result = to_double(q)
    if math.isinf(result):
        return result, 0.0
    if q == 0:
        return math.copysign(0.0, args[0]), 0.0
    left = q - Fraction(result)
    rest = to_double(left)
    if rest == 0 and left != 0:
        rest = TINY if left > 0 else -TINY
    return result, rest


def random_args(name, rng):
    def wide(low, high):
        return rng.choice((-1, 1)) * 10**rng.uniform(low, high)

    if name == "pow":
        if rng.random() < 0.3:      # also exact and halfway cases
            return (float(rng.randint(1, 2**27)),
                    rng.choice([0.25, 0.5, 1.5, 2.0, 3.0, -1.0, -2.0]))
        return 10**rng.uniform(-3, 3), rng.uniform(-30, 30)
    if name in ("hypot", "atan2"):
        kind = rng.random()
        if kind < 0.2:              # exact and halfway cases
            return (float(rng.randint(-2**12, 2**12) or 1),
                    float(rng.randint(-2**12, 2**12) or 1))
        x = wide(-300, 300)
        return x, x * wide(-3, 3) if kind < 0.7 else wide(-300, 300)
    _, domain, largest = FUNCTIONS[name]
    while True:
        kind = rng.random()
        if kind < 0.5:
            x = rng.uniform(-1, 1) * min(largest, 20)
        elif kind < 0.7:            # up to the largest and down to the smallest
            x = wide(-310, math.log10(largest))
        elif kind < 0.85:
            x = rng.uniform(-1, 1) * min(largest, 1000)
        else:                       # next to 1, an edge or a zero for many
            x = rng.choice((-1, 1)) * (1 + wide(-15, -1))
        if domain is None or domain(x):
            return (x,)


def worst_args(name, upstream, rng):
    _, domain, largest = FUNCTIONS[name]
    found = []
    for line in open(upstream / f"src/binary64/{name}/{name}.wc"):
        line = line.split("#")[0].strip()
        try:
            args = tuple(float.fromhex(a) for a in line.split(","))
        except ValueError:          # empty lines and signalling NaNs
            continue
        if not all(map(math.isfinite, args)) or 0 in args:
            continue
        if name == "pow":
            if args[0] < 0 or abs(args[1] * math.log2(args[0])) > 1080:
                continue
        elif len(args) == 1 and (abs(args[0]) > largest or
                                 domain and not domain(args[0])):
            continue
        found.append(args)
    return rng.sample(sorted(set(found)), min(COUNT, len(set(found))))


def lines(name, upstream):
    rng = random.Random(name + "20261226")
    worst = worst_args(name, upstream, rng)
    args = [random_args(name, rng) for _ in range(2 * COUNT - len(worst))]
    out = []
    for a in args + worst:
        x, y = (a + (0.0,))[:2]
        out.append(" ".join([name, *map(bits, (x, y, *exact(name, a)))]))
    return len(worst), out


if __name__ == "__main__":
    upstream = Path(sys.argv[1])
    with ProcessPoolExecutor(8) as pool:
        results = list(pool.map(lines, FUNCTIONS, [upstream] * len(FUNCTIONS)))
    with open(OUT, "w", newline="\n") as out:
        for name, (worst, rows) in zip(FUNCTIONS, results):
            print(f"{name}: {len(rows)} cases, {worst} of them worst cases")
            out.write("\n".join(rows) + "\n")
