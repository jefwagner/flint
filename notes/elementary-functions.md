# Do the elementary functions contain the exact result?

Checked 2026-12-26 for 0.4.1, on flint's C code as of `1ced8e1`, where
these functions are the same as in 0.4.0. **The logic bugs were fixed later
that day** (0.4.2). **The accuracy was solved after that** (0.5.0), with
CORE-MATH (`notes/core-math.md`): in the Python package, every function is
now covered by the guarantee. For `*` and `/` the operands need finite
bounds (`backlog.md`).

The accuracy figures below are about the C math libraries. They still apply
to C programs that include `flint.h`, and to builds without CORE-MATH.

## The logic now

- **`sin`, `cos`:** 2 pi wide or more gives [-1, 1]. Otherwise the slopes at
  both ends say which extrema are inside: rising then falling is a maximum,
  falling then rising a minimum, and the same slope twice is neither or
  both, told apart by a width over pi. Nothing is reduced by a rounded
  2 pi, so this holds for any finite argument.
- **`tan`:** a rounded width at or above the double just below pi counts as
  a pole. That can be too wide by an ULP of width, never too narrow.
- **Infinite bounds** of `sin`, `cos` and `tan` give the whole range, and
  NaN or a single infinity gives NaN.
- **`power`:** a base containing zero gets the minimum of an even power or
  the pole of a negative one. `[0, 0]` to a negative odd power is
  [-inf, inf], like a division by zero. A negative base needs a single
  integer exponent, otherwise the result is NaN; before, an exponent like
  [2, 3] slipped through.
- **`arctan2`:** one half plane is computed and the other mirrored. The
  sign of a zero bound doesn't matter, except that y = [-0.0, -0.0] with a
  negative x keeps -pi. The origin counts as angle 0, as in C, so y around
  zero with x = [-1, 0] now gives [-pi, pi]; it gave the left half plane,
  without 0.

Checked with mpmath as under Method, on 12,000 random intervals each (6000
boxes for `arctan2`), with arguments up to 1e300: no point outside the
bounds. The same script finds the old `sin` and `arctan2` bugs at once.

## Logic bugs, as they were in 0.4.1

These don't depend on the math library, except where noted. Their tests are
in `tests/test_elementary.py`.

| Function | Example | Result | Should contain |
|---|---|---|---|
| `sin` | `[0, 5]` | `[-0.959, 1]` | -1 |
| `sin`, `cos` | `cos` of `[-1e11, -1e11+3]` | `[-0.236, 0.371]` | 1 |
| `tan` | `[-4.7125188515668235, -1.5709261979770301]` | about `[7699.9, 7699.9]` | a pole: `[-inf, inf]` |
| `power` | `[-1, 1]**2` | `[1, 1]` | 0 |
| `power` | `[-1, 1]**-1` | `[-1, 1]` | `[-inf, inf]` |
| `atan2` | `y = [-1, 0]`, `x = [-2, -1]` | `[3.14, -2.36]` | -pi to -3 pi/4 |

- **`sin`:** when the interval starts before a maximum and goes past it,
  the branch sets the upper bound to 1 and never looks for the minimum
  after it.
- **`sin` and `cos`, large negative arguments:** the number of periods is
  cast to an `int`, which overflows below about -1.35e10 (2^31 periods).
  That is undefined behaviour; on x86-64 it misses about half of the
  extrema. Large positive arguments overflow too, but there the result is
  `[-1, 1]`, which is only too wide. An infinite bound does the same, and
  can also give a NaN bound, because `sin(inf)` is NaN.
- **`tan`:** a pole is found by `tan(a) > tan(b)` or a width over pi. An
  interval whose exact width is over pi, but whose `b - a` rounds to the
  double below pi, passes both tests. Poles inside narrower intervals are
  found.
- **`power`:** only the four corners are looked at. That is right for a
  positive base, but a base that spans zero has a minimum (even exponent)
  or a pole (negative exponent) inside.
- **`atan2`:** when the upper bound of y is exactly 0, `atan2(+0, x)` is
  +pi for a negative x, where the code expects the branch near -pi, so the
  bounds come out inverted. If x spans or touches 0, only y's upper bound
  is looked at, which misses the angles below the axis.

The other functions passed: `cbrt`, `hypot`, `exp`, `exp2`, `expm1`, the
logarithms (also with a bound at or below the edge of the domain), `asin`,
`acos`, `atan`, `sinh`, `cosh`, `tanh`, `asinh`, `acosh`, `atanh`. `erf` and
`erfc` have no Python binding, so they were only read; both are monotonic
and use the right bounds.

Not containment bugs, but close by:

- `flint(-2)**2` was NaN: the plain `2` was widened to an interval around 2,
  and a negative base to a non-integer power is NaN. Fixed: integer operands
  of `**` are exact. Floats and arrays still widen.
- `np.array([flint(-2)])**2` raises TypeError on numpy 2.5.5: numpy turns
  it into `np.square`, which flint doesn't register.
- When y spans zero and x is negative, `atan2` returns angles past +-pi, to
  keep the interval in one piece. The checks accept its results modulo
  2 pi. The tracked value can then lie outside the bounds.

## Library accuracy

The functions round outward by 2 ULP from the C library's result, and
`sqrt` and the logarithms by 1. Worst errors found, in ULP:

| Function | Allowed | Here | glibc 2.42 | macOS | Windows |
|---|---|---|---|---|---|
| `sqrt` | 1 | 0.500 | 0.500 | 0.500 | 0.500 |
| `cbrt` | 2 | **3.041** | **3.67** | 0.729 | 1.86 |
| `exp` | 2 | 0.504 | 0.511 | 0.521 | 1.50 |
| `exp2` | 2 | 0.506 | 0.511 | 0.521 | **2.23** |
| `expm1` | 2 | 0.788 | 0.913 | 0.706 | **3.06** |
| `log` | 1 | 0.516 | 0.520 | 0.508 | 0.577 |
| `log10` | 1 | **1.567** | **1.62** | 0.514 | 0.633 |
| `log2` | 1 | 0.541 | 0.548 | 0.515 | 0.812 |
| `log1p` | 1 | 0.753 | 0.899 | 0.667 | **1.44** |
| `erf` | 2 | 0.964 | 1.43 | **6.41** | **4.62** |
| `erfc` | 2 | **2.855** | **5.19** | **10.7** | **8.46** |
| `sin` | 2 | 0.513 | 0.516 | 0.944 | 0.799 |
| `cos` | 2 | 0.515 | 0.516 | 0.948 | 0.897 |
| `tan` | 2 | 0.538 | 0.619 | **3.53** | 1.32 |
| `asin` | 2 | 0.511 | 0.516 | 0.709 | 1.05 |
| `acos` | 2 | 0.516 | 0.523 | 1.06 | 0.934 |
| `atan` | 2 | 0.508 | 0.523 | 0.876 | 0.863 |
| `sinh` | 2 | 1.706 | 1.93 | 0.539 | 1.51 |
| `cosh` | 2 | 1.005 | 1.93 | 0.523 | 1.91 |
| `tanh` | 2 | **2.102** | **2.21** | 0.613 | 1.44 |
| `asinh` | 2 | 1.454 | 1.92 | 1.58 | **2.05** |
| `acosh` | 2 | 1.901 | **2.25** | **2.25** | **3.22** |
| `atanh` | 2 | 1.542 | 1.78 | **2.01** | **2.50** |
| `atan2` | 2 | 0.516 | 0.524 | 0.747 | 0.750 |
| `hypot` | 2 | 0.569 | 0.792 | 1.21 | 1.22 |
| `power` | 2 | 0.505 | 0.523 | 0.757 | **91.3** |

**Bold:** more than flint allows, so some results leave out the exact value.

- **Here** is this container: x86-64, glibc 2.39, Python 3.12. For exact
  inputs, the flint result left out the exact value for `log10` (2669 of
  200,000 points), `cbrt` (829) and `tanh` (9); `erfc` was over 2 ULP for
  119 of 200,000.
- **The other columns** are the largest known errors from Gladman,
  Innocente, Mather and Zimmermann, "Accuracy of Mathematical Functions in
  Single, Double, Double Extended, and Quadruple Precision", August 2025,
  Table 3 (<https://homepages.loria.fr/PZimmermann/papers/glibc242.pdf>):
  glibc 2.42 on x86-64, Apple's library 15.3.2 on an M1, and the UCRT from
  Visual Studio 2022. In double precision they are lower bounds on the
  worst error, not guarantees.
- **All columns are lower bounds.** Random sampling finds typical bad
  cases, not the worst one.

What the platforms document:

- **glibc** promises nothing per function; its goal is "within a few ulp"
  (<https://snapshots.sourceware.org/glibc/trunk/latest/manual/html_node/Errors-in-Math-Functions.html>).
- **Windows:** Microsoft says "in most cases" within 1 ULP of the correctly
  rounded result, sometimes worse, and that it can differ per CPU and UCRT
  version
  (<https://learn.microsoft.com/en-us/cpp/c-runtime-library/floating-point-support>;
  read in search results, not on the page itself).
- **macOS:** no figure found in Apple's documentation.

The wheels load the platform's own math library, so the error depends on
the user's system, not on the build.

## The fix

- Done for the Python package, by bundling CORE-MATH. The alternative was a
  wider margin per function, sized from the published worst cases (`power`
  on Windows would need about 100 ULP).
- jef-flint has the same open question for its Rust functions.

## Method

Scratch scripts, not kept; none of this runs in the test suite, because the
wheel builds run it on every platform.

- **Logic:** for each one-argument function, 3000 random intervals
  (fixed seed) that cross extrema, poles and domain edges, with 9 points
  each compared with mpmath 1.4.1 at 200 bits. A miss of over 1000 ULP
  counted as logic. For `hypot`, `atan2` and `power`, 1500 pairs of
  intervals each, plus cases with a bound at zero, and integer exponents
  -2, -1, 2 and 3. Large arguments up to 1e18, and widths near pi for
  `tan`, were tried separately.
- **Accuracy:** 200,000 random points per function, as flints of zero
  width, compared with mpmath at 140 bits. `erf` and `erfc` went through
  Python's `math` module, which uses the same C library.
