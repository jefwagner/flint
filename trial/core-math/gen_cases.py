"""Write tests/core_math_cases.txt: arguments and correctly rounded results, from mpmath

usage, in this folder: python gen_cases.py <core-math checkout>/src/binary64

Half of the arguments are random, half come from CORE-MATH's own lists of
worst cases (*.wc), the values that are the hardest to round. Everything is
the hex of the double's bits: name x y result (y is 0 for one argument).
"""
import math
import random
import struct
import sys
from fractions import Fraction

import mpmath as mp

COUNT = 1000
rng = random.Random(20261226)


def bits(x):
    return "%016x" % struct.unpack("<Q", struct.pack("<d", x))[0]


def rounded(name, *args):
    """The double nearest to the exact result, ties to even"""
    with mp.workprec(2400 if name in ("sin", "cos") else 700):
        f = {"pow": mp.power}.get(name) or getattr(mp, name)
        sign = 1
        if name == "cbrt" and args[0] < 0:
            args, sign = (-args[0],), -1
        y = f(*map(mp.mpf, args)) * sign
    with mp.workprec(500):      # snaps results that are exact
        y = +y
    s, man, exp, _ = y._mpf_
    q = Fraction(int(man)) * Fraction(2)**exp * (-1 if s else 1)
    try:
        return float(q)         # int / int rounds correctly, subnormals too
    except OverflowError:
        return math.inf if q > 0 else -math.inf


def random_args(name):
    if name == "pow":
        if rng.random() < 0.3:  # also exact and halfway cases
            return (float(rng.randint(1, 2**27)),
                    rng.choice([0.25, 0.5, 1.5, 2.0, 3.0, -1.0, -2.0]))
        return 10**rng.uniform(-3, 3), rng.uniform(-30, 30)
    if name == "cbrt":
        return (rng.uniform(-1, 1) * 10**rng.uniform(-300, 300),)
    big = 10**rng.uniform(-10, 300) if rng.random() < 0.3 else 20
    return (rng.uniform(-1, 1) * big,)


def worst_args(name, folder):
    found = []
    for line in open(f"{folder}/{name}/{name}.wc"):
        line = line.split("#")[0].strip()
        if line:
            try:
                args = tuple(float.fromhex(a) for a in line.split(","))
            except ValueError:  # a few entries are signalling NaNs
                continue
            if all(map(math.isfinite, args)) and args[0] != 0 and (
                    name != "pow" or (args[0] > 0 and abs(
                        args[1] * math.log2(args[0])) < 1080)):
                found.append(args)
    return rng.sample(found, COUNT)


if __name__ == "__main__":
    with open("../../tests/core_math_cases.txt", "w", newline="\n") as out:
        for name in ("pow", "sin", "cos", "cbrt"):
            args = [random_args(name) for _ in range(COUNT)]
            args += worst_args(name, sys.argv[1])
            for a in args:
                y = a[1] if len(a) > 1 else 0.0
                print(name, bits(a[0]), bits(y), bits(rounded(name, *a)),
                      file=out)
