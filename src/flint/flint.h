/**
 * Rounded floating point interval arithmetic and simple math functions in C
 */
// Copyright (c) 2023, Jef Wagner <jefwagner@gmail.com>
// SPDX-License-Identifier: MIT
//
#ifndef __FLINT_H__
#define __FLINT_H__

#ifdef __cplusplus
extern "C" {
#endif

#include <math.h>
#include <stdio.h>

// The math library. The numpy extension defines both of these before it includes this
// file, to use CORE-MATH, which rounds correctly. Everyone else gets the C library.
//
// FLINT_MATH(name) is the function to call for sin, exp, ...
// FLINT_MATH_ULP is how far its results can be from the exact ones, in ULP: 1 or 2. The
// logarithms always get 1.
#ifndef FLINT_MATH
#define FLINT_MATH(name) name
#define FLINT_MATH_ULP 2
#endif

// Get the max of 4 inputs
static inline double max4( double a, double b, double c, double d) {
    a = a>b?a:b;
    b = c>d?c:d;
    return a>b?a:b;
}

// Get the min of 4 inputs
static inline double min4( double a, double b, double c, double d) {
    a = a<b?a:b;
    b = c<d?c:d;
    return a<b?a:b;
}


/**
 * Rounded floating point interval with tracked value
 * 
 * There are three tracked values a lower and upper bound of the interval as well as a
 * tracked valuse that acts exactly like a 64 bit float (c double) for easy cast back
 * to a float.
 */
typedef struct {
    /**
     * The lower bound
     */
    double a;
    /**
     * The upper bound
     */
    double b;
    /**
     * The tracked value
     */
    double v;
} flint;

/**
 * .. _Constants:
 *
 * Pre-defined constants in flint types
 * ------------------------------------
 *
 * These are the real number mathicatical constants as flint types. They the lower and
 * upper boundaries are two consecutive floating point numbers that bound the actual
 * constant, and the tracked value is the boundary value that is closer to the
 * constant's value.
 *
 * .. todo::
 *
 *     Add in the other constants defined in the GNU math.h header file.
 */

/**
 * .. _flint_2pi:
 */
#define FLINT_2PI ((flint) {6.283185307179586, 6.283185307179587, 6.283185307179586})
/**
 * .. _flint_pi:
 */
#define FLINT_PI ((flint) {3.141592653589793, 3.1415926535897936, 3.141592653589793})
/**
 * .. _flint_pi_2:
 */
#define FLINT_PI_2 ((flint) {1.5707963267948966, 1.5707963267948968, 1.5707963267948966})

// 64 bit floating point values that capture the largest and smallest integers that are
// exactly reprentable.
#define MAX_DOUBLE_INT 9.007199254740991e15
#define MIN_DOUBLE_INT -9.007199254740991e15

/**
 * .. _Casting:
 * 
 * Casting to and from flints
 * --------------------------
 * 
 * The following rules are followed when casting *to* flints:
 * 
 * 1. For integers, if the integer can be exactly represented as a 64-bit float, then
 *    the lower, upper, and tracked values are all set to the tracked values
 * 2. For intergers, if they are larger than can be represented as a 64-bit float, then
 *    the tracked value is set the the closest floating point value, and the lower and
 *    upper values are raised and lowered by 1 ULP.
 * 3. For floating point values, it will be assumed that the intended value is NOT
 *    exactly represetned by the input. The tracked value shall be set to the input
 *    and the upper and lower bounds are moved outware by 1 ULP of the input type.
 * 
 * When casting *from* flints, the tracked value is returns as a 64 bit floating
 * point (c double) which can then be cast using standard C casting rules.
 */

/**
 * .. _int_to_flint:
 */
static inline flint int_to_flint(long long l) {
    double d = (double) l;
    flint f = {d, d, d};
    if (d > MAX_DOUBLE_INT || d < MIN_DOUBLE_INT) {
        f.a = nextafter(d,-INFINITY);
        f.b = nextafter(d,INFINITY);
    }
    return f;
}

/**
 * .. _float_to_flint:
 */
static inline flint float_to_flint(float f) {
    double a = nextafterf(f, -INFINITY);
    double b = nextafterf(f, INFINITY);
    return (flint) {a, b, (double) f};
}

/**
 * .. _double_to_flint:
 */
static inline flint double_to_flint(double f) {
    return (flint) {
        nextafter(f, -INFINITY),
        nextafter(f, INFINITY),
        f
    };
}

/**
 *  .. _flint_to_double:
*/
static inline double flint_to_double(flint f) {
    return f.v;
}


/**
 * .. _special_value_query:
 *
 * Floating point special value queries
 * ------------------------------------
 *
 * There are several special values in the `IEEE-754 floating point representation
 * <https://en.wikipedia.org/wiki/IEEE_754>`_ including +/- infinity and not-a-number
 * (NaN). Since those values might be fed as inputs into various functions that have
 * been chained together, `numpy <https://numpy.org/>`_ requires four functions to check
 * for those values: ``nonzero``, ``isnan``, ``isinf``, and ``isfinite``.
 *
 * For the flint types:
 *
 * ``nonzero`` : the interval does NOT contain zero. ``isnan`` : neither boundary or
 * tracked value are a NaN. ``isinf`` : one of the two boundaries is infinite.
 * ``isfinite`` : neither boundary is infinite.
 */

/**
 * .. _flint_nonzero:
 */
static inline int flint_nonzero(flint f) {
    return f.a > 0.0 || f.b < 0.0;
}

/**
 * .. _flint_isnan:
 */
static inline int flint_isnan(flint f) {
    return isnan(f.a) || isnan(f.b) || isnan(f.v);
}

/**
 * .. _flint_isinf:
 */
static inline int flint_isinf(flint f) {
    return isinf(f.a) || isinf(f.b);
}

/**
 * .. _flint_isinfinite:
 */
static inline int flint_isfinite(flint f) {
    return isfinite(f.a) && isfinite(f.b);
}

/**
 * .. _Comparisons:
 *
 * Comparisons
 * -----------
 *
 * For comparisons we have to worry about equality as well as a sense or order (greater
 * than or less than). Since flints are intervals, with an lower and upper boundary
 * we can use standard `interval order <https://en.wikipedia.org/wiki/Interval_order>`_ 
 * where we define equality as the intervals overlapping, and less that or greater than
 * as an intervals not overlapping at all and lying completely to the left or right
 * along the number line.
 * 
 * .. note::
 * 
 *     Although the flints have a partial order, they do not have a strict total
 *     order. Specifically the equality of values is NOT transitive.
 *    
 *     .. math::
 *     
 *         a = b, \quad\text{and}\quad b = c, \quad\text{but}\quad a \ne c.
 *        
 * The following functions implement all comparisons ``==``, ``!=``, ``>``, ``>=``, 
 * ``<``, and ``<=``. The return value is 1 if it evalutes true, 0 if false.
 */


/**
 * .. _flint_eq:
 */
static inline int flint_eq(flint f1, flint f2) {
    return 
        !flint_isnan(f1) && !flint_isnan(f2) &&
        (f1.a <= f2.b) && (f1.b >= f2.a);
}

/**
 * .. _flint_ne:
 */
static inline int flint_ne(flint f1, flint f2) {
    return
        flint_isnan(f1) || flint_isnan(f2) ||
        (f1.a > f2.b) || (f1.b < f2.a);
}

/**
 * .. _flint_le:
 */
static inline int flint_le(flint f1, flint f2) {
    return
        !flint_isnan(f1) && !flint_isnan(f2) &&
        f1.a <= f2.b;
}

/**
 * .. _flint_lt:
 */
static inline int flint_lt(flint f1, flint f2) {
    return 
        !flint_isnan(f1) && !flint_isnan(f2) &&
        f1.b < f2.a;
}

/**
 * .. _flint_ge:
 */
static inline int flint_ge(flint f1, flint f2) {
    return 
        !flint_isnan(f1) && !flint_isnan(f2) &&
        f1.b >= f2.a;
}

/**
 * .. _flint_gt:
 */
static inline int flint_gt(flint f1, flint f2) {
    return 
        !flint_isnan(f1) && !flint_isnan(f2) &&
        f1.a > f2.b;
}

/**
 * .. _Arithmetic:
 *
 * Arithmetic
 * ----------
 *
 * The IEEE-754 standard for floating point operations is as follows:
 *
 * 1. Assume that all input operand are exact
 * 2. The result should be calculated exactly. If the result can not be exactly
 *    represented by a floating point value it should be rounded to a neighboring
 *    floating point value.
 * 
 * In this work, we assume that the flint contains the exact value somewhere within the 
 * interval, whose boundaries are given by floating point numbers. We can then carry
 * out exact `interval arithmetic <https://en.wikipedia.org/wiki/Interval_arithmetic>`_
 * and then round lower and upper the boundarys of the result down and up to gaurantee 
 * that the result lies somewhere in the new rounded interval.
 */

/**
 * Unary operations
 * ^^^^^^^^^^^^^^^^
 * 
 * There are two unary operators defined:
 * 1. plus ``+``
 * 2. negation ``-``
 */

/**
 * .. _flint_positive:
 */
static inline flint flint_positive(flint f) {
    return f;
}

/**
 * .. _flint_negative:
 */
static inline flint flint_negative(flint f) {
    flint _f = {-f.b, -f.a, -f.v};
    return _f;
}

/**
 * Binary operations
 * ^^^^^^^^^^^^^^^^^
 * 
 * There are 4 binary operations defined and their in-place versions:
 */

/**
 * Addition ``+`` and ``+=``
 * """""""""""""""""""""""""
 */

/**
 * .. _flint_add:
 */
static inline flint flint_add(flint f1, flint f2) {
    flint _f = {
        nextafter(f1.a+f2.a, -INFINITY),
        nextafter(f1.b+f2.b, INFINITY),
        f1.v+f2.v
    };
    return _f;
}

/**
 * .. _flint_inplace_add:
 */
static inline void flint_inplace_add(flint* f1, flint f2) {
    f1->a = nextafter(f1->a + f2.a, -INFINITY);
    f1->b = nextafter(f1->b + f2.b, INFINITY);
    f1->v += f2.v;
    return;
}

/**
 * .. _flint_scalar_add:
 */
static inline flint flint_scalar_add(double s, flint f) {
    return flint_add(f, double_to_flint(s));
}

/**
 * .. _flint_add_scalar:
 */
static inline flint flint_add_scalar(flint f, double s) {
    return flint_add(f, double_to_flint(s));    
}

/**
 * .. _flint_inplace_add_scalar:
 */
static inline void flint_inplace_add_scalar(flint* f, double s) {
    flint_inplace_add(f, double_to_flint(s));
    return;
}

/**
 * Subtraction ``-`` and ``-=``
 * """"""""""""""""""""""""""""
 */

/**
 * .. _flint_subtract:
 */
static inline flint flint_subtract(flint f1, flint f2) {
    flint _f = {
        nextafter(f1.a-f2.b, -INFINITY),
        nextafter(f1.b-f2.a, INFINITY),
        f1.v-f2.v
    };
    return _f;
}

/**
 * .. _flint_inplace_subtract:
 */
static inline void flint_inplace_subtract(flint* f1, flint f2) {
    f1->a = nextafter(f1->a - f2.b, -INFINITY);
    f1->b = nextafter(f1->b - f2.a, INFINITY);
    f1->v -= f2.v;
    return;
}

/**
 * .. _flint_scalar_subtract:
 */
static inline flint flint_scalar_subtract(double s, flint f) {
    return flint_subtract(double_to_flint(s), f);
}

/**
 * .. _flint_subtract_scalar:
 */
static inline flint flint_subtract_scalar(flint f, double s) {
    return flint_subtract(f, double_to_flint(s));
}

/**
 * .. _flint_inplace_subtract_scalar:
 */
static inline void flint_inplace_subtract_scalar(flint* f, double s) {
    flint_inplace_subtract(f, double_to_flint(s));
}

/**
 * Multiplication ``-`` and ``-=``
 * """""""""""""""""""""""""""""""
 */

/**
 * .. _flint_mulitply:
 */
static inline flint flint_multiply(flint f1, flint f2) {
    double a = min4(f1.a*f2.a, f1.a*f2.b, f1.b*f2.a, f1.b*f2.b);
    double b = max4(f1.a*f2.a, f1.a*f2.b, f1.b*f2.a, f1.b*f2.b);
    flint _f = {
        nextafter(a, -INFINITY),
        nextafter(b, INFINITY),
        f1.v*f2.v
    };
    return _f;
}

/**
 * .. _flint_inplace_mulitply:
 */
static inline void flint_inplace_multiply(flint* f1, flint f2) {
    *f1 = flint_multiply(*f1, f2);
    return;
}

/**
 * .. _flint_scalar_mulitply:
 */
static inline flint flint_scalar_multiply(double s, flint f) {
    return flint_multiply(double_to_flint(s), f);
}

/**
 * .. _flint_mulitply_scalar:
 */
static inline flint flint_multiply_scalar(flint f, double s) {
    return flint_multiply(f, double_to_flint(s));
}

/**
 * .. _flint_inplace_mulitply_scalar:
 */
static inline void flint_inplace_multiply_scalar(flint* f, double s) {
    flint_inplace_multiply(f, double_to_flint(s));
}

/**
 * Division ``/`` and ``/=``
 * """""""""""""""""""""""""
 */

/**
 * .. _flint_divide:
 */
static inline flint flint_divide(flint f1, flint f2) {
    double a, b;
    if (f2.a <= 0.0 && f2.b >= 0.0 && !isnan(f1.a) && !isnan(f1.b)) {
        // The divisor contains zero, so the quotient is unbounded
        a = -INFINITY;
        b = INFINITY;
    } else {
        a = min4(f1.a/f2.a, f1.a/f2.b, f1.b/f2.a, f1.b/f2.b);
        b = max4(f1.a/f2.a, f1.a/f2.b, f1.b/f2.a, f1.b/f2.b);
        a = nextafter(a, -INFINITY);
        b = nextafter(b, INFINITY);
    }
    flint _f = {a, b, f1.v/f2.v};
    return _f;
}

/**
 * .. _flint_inplace_divide:
 */
static inline void flint_inplace_divide(flint* f1, flint f2) {
    *f1 = flint_divide(*f1, f2);
    return;
}

/**
 * .. _flint_scalar_divide:
 */
static inline flint flint_scalar_divide(double s, flint f) {
    return flint_divide(double_to_flint(s), f);
}

/**
 * .. _flint_divide_scalar:
 */
static inline flint flint_divide_scalar(flint f, double s) {
    return flint_divide(f, double_to_flint(s));
}

/**
 * .. _flint_inplace_divide_scalar:
 */
static inline void flint_inplace_divide_scalar(flint* f, double s) {
    flint_inplace_divide(f, double_to_flint(s));
}

/**
 * .. _MathFunctions:
 *
 * Math functions
 * --------------
 *
 * In addition to arithmetic, we need to make sure that we can apply most of the
 * `elementary` functions to the flints and preserve our guarantee that the result
 * interval included the exact value of the function applied to any value in the input
 * interval. There are few parts to consider for this: how accurate is the result for
 * the elementary function on floating point values? And how do we convert a function
 * for a floating point number into a function for a flint object?
 *
 * To address the first issue: how accurate are the elementary function on floating
 * point numbers, we have to turn to the documentation for the math libraries. The only
 * one I was able to find was the `Errors in Math Functions
 * <https://www.gnu.org/software/libc/manual/html_node/Errors-in-Math-Functions.html>`_
 * section of the gnu libc manual. The answer turned ot to be more complicated that I
 * anticipated, depending on the hardware architecture as well as the individual
 * functions. But for a quick look through seemed to indicate that for most functions
 * for the arm 64bit and x86 32 and 64 bit, the double precision versions of most math
 * functions had either 1 or 2 ULP of accuracy.
 *
 * .. caution::
 *
 *     In a C program that includes this file, only ``sqrt`` and ``absolute`` are
 *     guaranteed to contain the exact result. The other functions are approximate: the C
 *     math library can be off by more than the 2 ULP (1 ULP for the logarithms) allowed
 *     for here. The python package uses a correctly rounded math library instead, and
 *     there all of them are guaranteed, with a margin of 1 ULP.
 *
 * Now lets discuss a naive implementation of the math functions for a flint object. If
 * the function is monotonic,
 *
 * .. math::
 *
 *     a > b \to f(a) > f(b),
 *
 * then the endpoints of the boundaries of the input interval will be become the
 * boundaries of the output interval. So for a function `double func(double x)` we can
 * write the flint version as
 *
 * .. code:: c
 *
 *     flint flint_func(flint x) {
 *         flint res;
 *         res.a = nextafter(nextafter(func(x.a), -INFINITY), -INFINITY);
 *         res.b = nextafter(nextafter(func(x.b), INFINITY) INFINITY);
 *         res.v = func(x.v);
 *         return res;
 *     }
 *
 * This works for all monotonically increasing functions whose domain is the full real
 * number line, and will work with trivial changes for monotonically decreasing
 * functions. However, what happens when the input interval contains an extremum of the
 * function? What happens if the domain is NOT the full number line. We will need some
 * special consideration for each case.
 *
 * The first case is what happens when the function is not monotoic. In most cases,
 * there will be a single extremum, such as the minium in the `hypot` function as either
 * value goes through zero. If the interval contains that extremum, then the upper or
 * lower boundary of the output flint need to be reset to use the extremum as the
 * boundary AND that particular boundary value does not need to be expanded. Finally
 * some care need to be taken in the case of sine and cosine, that oscillat with
 * multiple extrememum.
 *
 * The second case is what happens when the function's domain does not cover the entire
 * number line. The standard response is for a C function to return NaN for an input
 * ouside of it's accepted domain. However for flints, we can be a little more robust.
 * If the interval spans the edge of the domain, then the function would return NaN for
 * one boundary value and a non NaN number for the other. In that case we will assume
 * that the value's we're interested in are only the 'real' (non NaN) values and replace
 * the NaN's with the corresponding values at the edge of the domain. To give an
 * explicity example, consider the C ``sqrt`` function. lets say we have a flint whose
 * lower value is slightly below zero (1.5e-16) and upper value is above zero (1.0e-8). 
 * The endpoints would evaluate to NaN and 1.0e-4, but we can replace the lower endpoint
 * with 0.0 instead of NaN. The tracked value is either kept as the direct result or
 * replaced with the value at the edge of the domain if it would be NaN.
 * 
 * .. note::
 * 
 *     It is because of the special behavior depending on the interval spaning extremums
 *     or domain boundaries that make the evaluation of these functions for flints
 *     significantly slower compared to using floating point value directly
 * 
 * The following functions defined in the c99 ``math.h`` header file have flint
 * implementation with the following signature:
 * 
 * .. c:function:: static inline flint flint_FUNCNAME(flint fa, ...)
 * 
 * Functions
 * ^^^^^^^^^
 * 
 * ``power``
 * ``absolute``
 * ``sqrt``
 * ``cbrt``
 * ``hypot``
 * ``exp``
 * ``exp2``
 * ``expm1``
 * ``log``
 * ``log10``
 * ``log2``
 * ``log1p``
 * ``erf``
 * ``erfc``
 * ``sin``
 * ``cos``
 * ``tan``
 * ``asin``
 * ``acos``
 * ``atan``
 * ``atan2``
 * ``sinh``
 * ``cosh``
 * ``tanh``
 * ``asinh``
 * ``acosh``
 * ``atanh``
 */


/**
 * A lower or upper bound for the exact result, from the math library's. If that is
 * correctly rounded, the exact result is less than 1 ULP away.
 */
static inline double flint_math_down(double x) {
    x = nextafter(x, -INFINITY);
#if FLINT_MATH_ULP > 1
    x = nextafter(x, -INFINITY);
#endif
    return x;
}

static inline double flint_math_up(double x) {
    x = nextafter(x, INFINITY);
#if FLINT_MATH_ULP > 1
    x = nextafter(x, INFINITY);
#endif
    return x;
}

/**
 * .. _foo:
 */
#define FLINT_MONOTONIC(fname) \
static inline flint flint_##fname(flint f) { \
    flint _f = { \
        flint_math_down(FLINT_MATH(fname)(f.a)), \
        flint_math_up(FLINT_MATH(fname)(f.b)), \
        FLINT_MATH(fname)(f.v) \
    }; \
    return _f; \
}

/**
 * The corners of the box of bases and exponents hold the extremes for a base that isn't
 * negative. A negative base only has a real power for an integer exponent, so there the
 * exponent has to be a single integer, and the result is NaN otherwise. If the base also
 * contains zero, the minimum of an even power, or the pole of a negative one, is inside
 * the interval instead of at the corners.
 */
static inline flint flint_power(flint f1, flint f2) {
    double n = f2.a;
    int is_integer = (f2.a == f2.b) && isfinite(n) && (floor(n) == n);
    int is_even = is_integer && (fmod(n, 2.0) == 0);
    // A lower bound of -0.0 would put the pole on the wrong side
    double a = (f1.a == 0) ? 0.0 : f1.a;
    double b = f1.b;
    double aa = FLINT_MATH(pow)(a, f2.a);
    double ab = FLINT_MATH(pow)(a, f2.b);
    double ba = FLINT_MATH(pow)(b, f2.a);
    double bb = FLINT_MATH(pow)(b, f2.b);
    double v = FLINT_MATH(pow)(f1.v, f2.v);
    flint ret = {0.0, 0.0, 0.0};
    if (isnan(aa) || isnan(ab) || isnan(ba) || isnan(bb) || isnan(v) ||
        (a < 0 && !is_integer)) {
        v = NAN;
        ret.a = v; ret.b = v; ret.v = v;
        return ret;
    }
    ret.a = flint_math_down(min4(aa,ab,ba,bb));
    ret.b = flint_math_up(max4(aa,ab,ba,bb));
    ret.v = v;
    if (is_integer && a <= 0 && b >= 0) {
        if (n > 0 && is_even) {
            ret.a = 0.0;
        } else if (n < 0 && is_even) {
            ret.b = INFINITY;
        } else if (n < 0) {
            // The pole goes to -inf below zero, and to inf above it
            if (a < 0 || b == 0) {
                ret.a = -INFINITY;
            }
            if (b > 0 || a == 0) {
                ret.b = INFINITY;
            } else {
                ret.b = flint_math_up(aa);
            }
        }
    }
    return ret;
}

static inline void flint_inplace_power(flint* f1, flint f2) {
    *f1 = flint_power(*f1, f2);
}

static inline flint flint_absolute(flint f) {
    flint _f = f;
    if (f.b < 0.0) { // interval is all negative - so invert
        _f.a = -f.b;
        _f.b = -f.a;
        _f.v = -f.v;
    } else if (f.a < 0) { // interval spans 0
        _f.a = 0.0; // 0 is the new lower bound
        _f.b = ((-f.a > f.b)? -f.a : f.b); // upper bound is the greater
        _f.v = ((f.v > 0.0)? f.v : -f.v); // value is absolute valued
    }
    return _f;
}

static inline flint flint_sqrt(flint f) {
    flint _f;
    if (f.b < 0.0) {
        double nan = NAN;
        _f.a = nan; _f.b = nan; _f.v = nan;
    } else if (f.a < 0) {
        _f.a = 0.0;
        _f.b = nextafter(sqrt(f.b), INFINITY);
        _f.v = (f.v > 0.0) ? sqrt(f.v) : 0.0;
    } else {
        _f.a = nextafter(sqrt(f.a), -INFINITY);
        _f.b = nextafter(sqrt(f.b), INFINITY);
        _f.v = sqrt(f.v);
    }
    return _f;
}

FLINT_MONOTONIC(cbrt)

static inline flint flint_hypot(flint f1, flint f2) {
    double f1a, f1b, f2a, f2b;
    double a, b, v;
    // Set f1a and f1b to arguments that give min and max outputs wrt f1
    if (f1.a<0) {
        if (f1.b<0) {
            f1a = f1.b;
            f1b = f1.a;
        } else {
            f1a = 0;
            f1b = (-f1.a>f1.b)?(-f1.a):f1.b;
        }
    } else {
        f1a = f1.a;
        f1b = f1.b;
    }
    // Set f2a and f2b to arguments that give min and max outputs wrt f2
    if (f2.a<0) {
        if (f2.b<0) {
            f2a = f2.b;
            f2b = f2.a;
        } else {
            f2a = 0;
            f2b = -f2.a>f2.b?-f2.a:f2.b;
        }
    } else {
        f2a = f2.a;
        f2b = f2.b;
    }
    a = FLINT_MATH(hypot)(f1a, f2a);
    // don't shift down if it's already zero
    a = (a==0)?0:flint_math_down(a);
    b = flint_math_up(FLINT_MATH(hypot)(f1b, f2b));
    v = FLINT_MATH(hypot)(f1.v, f2.v);
    flint _f = {a, b, v};
    return _f;
}

FLINT_MONOTONIC(exp)

FLINT_MONOTONIC(exp2)

FLINT_MONOTONIC(expm1)

#define FLINT_LOGFUNC(log, min) \
static inline flint flint_##log(flint f) { \
    flint _f; \
    if (f.b < min) { \
        double nan = NAN; \
        _f.a = nan; _f.b = nan; _f.v = nan; \
    } else if (f.a < min) { \
        _f.a = -INFINITY; \
        _f.b = nextafter(FLINT_MATH(log)(f.b), INFINITY); \
        _f.v = (f.v > min) ? FLINT_MATH(log)(f.v) : -INFINITY; \
    } else { \
        _f.a = nextafter(FLINT_MATH(log)(f.a), -INFINITY); \
        _f.b = nextafter(FLINT_MATH(log)(f.b), INFINITY); \
        _f.v = FLINT_MATH(log)(f.v); \
    } \
    return _f; \
}

FLINT_LOGFUNC(log, 0.0)

FLINT_LOGFUNC(log10, 0.0)

FLINT_LOGFUNC(log2, 0.0)

FLINT_LOGFUNC(log1p, -1.0)

// Always the C library's functions: CORE-MATH has them, but they aren't in the Python
// package
static inline flint flint_erf(flint f) {
    flint _f = {
        nextafter(nextafter(erf(f.a), -INFINITY), -INFINITY),
        nextafter(nextafter(erf(f.b), INFINITY), INFINITY),
        erf(f.v)
    };
    return _f;
}

static inline flint flint_erfc(flint f) {
    flint _f = {
        nextafter(nextafter(erfc(f.b), -INFINITY), -INFINITY),
        nextafter(nextafter(erfc(f.a), INFINITY), INFINITY),
        erfc(f.v)
    };
    return _f;
}


/**
 * True if a periodic function has no value anywhere on the interval: a NaN, or both
 * bounds at the same infinity
 */
static inline int flint_no_angle(flint f) {
    return isnan(f.a) || isnan(f.b) || isnan(f.v) || (f.a == f.b && isinf(f.a));
}

/**
 * Bounds of ``sin`` or ``cos`` over an interval, from the values and the slopes at its
 * ends. The slopes tell which extrema are inside without reducing the argument by a
 * rounded 2 pi, which would drift for large arguments: the math library reduces the
 * ends itself.
 *
 * The caller has made sure that the interval is narrower than 2 pi. Then
 *
 * - rising at a and falling at b: there is a maximum inside, and no minimum,
 * - falling at a and rising at b: there is a minimum inside, and no maximum,
 * - the same direction at both: there are either no extrema inside, and the interval is
 *   narrower than pi, or one of each, and it is wider than pi.
 */
static inline flint flint_wave_bounds(flint f, double fa, double fb,
                                      int rising_a, int rising_b) {
    flint _f;
    int both = (rising_a == rising_b) && (f.b-f.a >= FLINT_PI.a);
    _f.a = flint_math_down(fa<fb?fa:fb);
    _f.b = flint_math_up(fa>fb?fa:fb);
    if (both || (rising_a && !rising_b)) {
        _f.b = 1.0;
    }
    if (both || (!rising_a && rising_b)) {
        _f.a = -1.0;
    }
    _f.v = f.v;
    return _f;
}

static inline flint flint_sin(flint f) {
    flint _f;
    if (flint_no_angle(f)) {
        double nan = NAN;
        _f.a = nan; _f.b = nan; _f.v = nan;
        return _f;
    }
    // Rounded to nearest, so a width of 2 pi or more never comes out below FLINT_2PI.a
    if (f.b-f.a >= FLINT_2PI.a) {
        _f.a = -1.0;
        _f.b = 1.0;
    } else {
        _f = flint_wave_bounds(f, FLINT_MATH(sin)(f.a), FLINT_MATH(sin)(f.b), FLINT_MATH(cos)(f.a) > 0, FLINT_MATH(cos)(f.b) > 0);
    }
    _f.v = FLINT_MATH(sin)(f.v);
    return _f;
}

static inline flint flint_cos(flint f) {
    flint _f;
    if (flint_no_angle(f)) {
        double nan = NAN;
        _f.a = nan; _f.b = nan; _f.v = nan;
        return _f;
    }
    // Rounded to nearest, so a width of 2 pi or more never comes out below FLINT_2PI.a
    if (f.b-f.a >= FLINT_2PI.a) {
        _f.a = -1.0;
        _f.b = 1.0;
    } else {
        // The slope is -sin, which is 0 only at 0, a maximum: falling after it (a) and
        // rising before it (b)
        _f = flint_wave_bounds(f, FLINT_MATH(cos)(f.a), FLINT_MATH(cos)(f.b), FLINT_MATH(sin)(f.a) < 0, FLINT_MATH(sin)(f.b) <= 0);
    }
    _f.v = FLINT_MATH(cos)(f.v);
    return _f;
}

static inline flint flint_tan(flint f) {
    flint _f;
    if (flint_no_angle(f)) {
        double nan = NAN;
        _f.a = nan; _f.b = nan; _f.v = nan;
        return _f;
    }
    _f.a = -INFINITY;
    _f.b = INFINITY;
    // Rounded to nearest, so a width of pi or more never comes out below FLINT_PI.a
    if (f.b-f.a < FLINT_PI.a) {
        double ta = FLINT_MATH(tan)(f.a);
        double tb = FLINT_MATH(tan)(f.b);
        // Narrower than pi, tan only decreases across a pole
        if (ta <= tb) {
            _f.a = flint_math_down(ta);
            _f.b = flint_math_up(tb);
        }
    }
    _f.v = FLINT_MATH(tan)(f.v);
    return _f;
}

static inline flint flint_asin(flint f) {
    flint _f;
    if (f.b < -1.0 || f.a > 1.0) {
        double nan = NAN;
        _f.a = nan; _f.b = nan; _f.v = nan;
    } else {
        if (f.a < -1.0) {
            _f.a = -FLINT_PI_2.b;
        } else {
            _f.a = flint_math_down(FLINT_MATH(asin)(f.a));
        }
        if (f.b > 1.0) {
            _f.b = FLINT_PI_2.b;
        } else {
            _f.b = flint_math_up(FLINT_MATH(asin)(f.b));
        }
        if (f.v < -1.0) {
            _f.v = -FLINT_PI_2.v;
        } else if (f.v > 1.0) {
            _f.v = FLINT_PI_2.v;
        } else {
            _f.v = FLINT_MATH(asin)(f.v);
        }
    }
    return _f;
}

static inline flint flint_acos(flint f) {
    flint _f;
    if (f.b < -1.0 || f.a > 1.0) {
        double nan = NAN;
        _f.a = nan; _f.b = nan; _f.v = nan;
    } else {
        if (f.a < -1.0) {
            _f.b = FLINT_PI.b;
        } else {
            _f.b = flint_math_up(FLINT_MATH(acos)(f.a));
        }
        if (f.b > 1.0) {
            _f.a = 0.0;
        } else {
            _f.a = flint_math_down(FLINT_MATH(acos)(f.b));
        }
        if (f.v < -1.0) {
            _f.v = FLINT_PI.v;
        } else if (f.v > 1.0) {
            _f.v = 0;
        } else {
            _f.v = FLINT_MATH(acos)(f.v);
        }
    }
    return _f;
}

FLINT_MONOTONIC(atan)

/**
 * The angles of a box in the upper half plane, from y = ya >= 0 to yb and x = xa to xb,
 * not rounded outward. They go from 0 to pi, so the smallest one is at the right and the
 * largest one at the left. C defines the angle of the origin as 0, and it is included if
 * the origin is in the box. Zeros must be +0.0.
 */
static inline flint flint_atan2_upper(double ya, double yb, double xa, double xb) {
    flint _f;
    int origin = (ya == 0 && xa <= 0 && xb >= 0);
    _f.a = origin ? 0.0 : FLINT_MATH(atan2)(xb > 0 ? ya : yb, xb);
    _f.b = FLINT_MATH(atan2)(xa < 0 ? ya : yb, xa);
    _f.v = 0.0;
    return _f;
}

/**
 * The angles modulo 2 pi: an interval that crosses the branch cut, along the negative x
 * axis, goes on past pi or -pi to stay in one piece.
 */
static inline flint flint_atan2(flint fy, flint fx) {
    flint _f;
    int shifted_a = 0, shifted_b = 0;
    // Adding 0.0 turns -0.0 into 0.0, so that a bound at zero doesn't pick the branch
    double ya = fy.a + 0.0;
    double yb = fy.b + 0.0;
    double xa = fx.a + 0.0;
    double xb = fx.b + 0.0;
    if (isnan(ya) || isnan(yb) || isnan(fy.v) ||
        isnan(xa) || isnan(xb) || isnan(fx.v)) {
        double nan = NAN;
        _f.a = nan; _f.b = nan; _f.v = nan;
        return _f;
    }
    if (yb < 0 || (yb == 0 && (ya < 0 || signbit(fy.b)))) {
        // lower half plane, up to and including the x axis: mirror the upper one
        flint up = flint_atan2_upper(-yb + 0.0, -ya + 0.0, xa, xb);
        _f.a = -up.b;
        _f.b = -up.a;
    } else if (ya >= 0) {
        // upper half plane, down to and including the x axis
        _f = flint_atan2_upper(ya, yb, xa, xb);
    } else if (xa > 0) {
        // along positive x axis
        _f.a = FLINT_MATH(atan2)(ya, xa);
        _f.b = FLINT_MATH(atan2)(yb, xa);
    } else if (xb >= 0) {
        // around the origin
        _f.a = -FLINT_PI.a;
        _f.b = FLINT_PI.a;
    } else {
        // has the branch line
        _f.a = FLINT_MATH(atan2)(yb, xb); // always between pi/2 and pi
        _f.b = FLINT_MATH(atan2)(ya, xb); // always between -pi and -pi/2
        if (fy.v > 0) {
            // on positive branch
            _f.b += FLINT_2PI.a; // move to positive branch
            shifted_b = 1;
        } else {
            // on negative branch
            _f.a -= FLINT_2PI.a; // move to negative branch
            shifted_a = 1;
        }
    }
    // A shifted angle always gets 2 ULP: 2 pi is rounded, and so is the sum
    _f.a = shifted_a ? nextafter(nextafter(_f.a, -INFINITY), -INFINITY)
                     : flint_math_down(_f.a);
    _f.b = shifted_b ? nextafter(nextafter(_f.b, INFINITY), INFINITY)
                     : flint_math_up(_f.b);
    _f.v = FLINT_MATH(atan2)(fy.v, fx.v);
    return _f;
}

FLINT_MONOTONIC(sinh)

static inline flint flint_cosh(flint f) {
    double a = FLINT_MATH(cosh)(f.a);
    double b = FLINT_MATH(cosh)(f.b);
    flint _f;
    if (f.a > 0.0 || f.b < 0) {
        _f.a = flint_math_down(a<b?a:b);
    } else { // interval spans 0
        _f.a = 1.0; // 1 is the new lower bound
    }
    _f.b = flint_math_up(a>b?a:b);
    _f.v = FLINT_MATH(cosh)(f.v);
    return _f;
}

FLINT_MONOTONIC(tanh)

FLINT_MONOTONIC(asinh)

static inline flint flint_acosh(flint f) {
    flint _f;
    if (f.b < 1.0) {
        double nan = NAN;
        _f.a = nan; _f.b = nan; _f.v = nan;
    } else if (f.a < 1.0) {
        _f.a = 0.0;
        _f.b = flint_math_up(FLINT_MATH(acosh)(f.b));
        _f.v = (f.v > 1.0) ? FLINT_MATH(acosh)(f.v) : 0.0;
    } else {
        _f.a = flint_math_down(FLINT_MATH(acosh)(f.a));
        _f.b = flint_math_up(FLINT_MATH(acosh)(f.b));
        _f.v = FLINT_MATH(acosh)(f.v);
    }
    return _f;
}

static inline flint flint_atanh(flint f) {
    flint _f;
    if (f.b < -1.0 || f.a > 1.0) {
        double nan = NAN;
        _f.a = nan; _f.b = nan; _f.v = nan;
    } else {
        if (f.a < -1.0) {
            _f.a = -INFINITY;
        } else {
            _f.a = flint_math_down(FLINT_MATH(atanh)(f.a));
        }
        if (f.b > 1.0) {
            _f.b = INFINITY;
        } else {
            _f.b = flint_math_up(FLINT_MATH(atanh)(f.b));
        }
        if (f.v < -1.0) {
            _f.v = -INFINITY;
        } else if (f.v > 1.0) {
            _f.v = INFINITY;
        } else {
            _f.v = FLINT_MATH(atanh)(f.v);
        }
    }
    return _f;
} 


#ifdef __cplusplus
}
#endif

#endif // __FLINT_H__
