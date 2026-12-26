/* flint: makes flint.h use CORE-MATH, for the numpy extension only. Include it
   before flint.h. On x86-64 there are two builds of each function, with and
   without FMA instructions. Their results are the same, bit for bit, but
   without FMA they take 2 to 4 times as long. */
#ifndef FLINT_CORE_MATH_H
#define FLINT_CORE_MATH_H

#include <stdlib.h>

#if defined(__x86_64__) || defined(_M_X64)
#define FLINT_X86_64
#ifdef _MSC_VER
#include <intrin.h>
#include <immintrin.h>
#else
#include <cpuid.h>
#endif
#endif

static int flint_use_fma = 0;

#ifdef FLINT_X86_64
#define FLINT_CORE_MATH_1(name) \
double cr_##name(double x); \
double cr_##name##_fma(double x); \
static inline double flint_cr_##name(double x) { \
    return flint_use_fma ? cr_##name##_fma(x) : cr_##name(x); \
}
#define FLINT_CORE_MATH_2(name) \
double cr_##name(double x, double y); \
double cr_##name##_fma(double x, double y); \
static inline double flint_cr_##name(double x, double y) { \
    return flint_use_fma ? cr_##name##_fma(x, y) : cr_##name(x, y); \
}
#else
#define FLINT_CORE_MATH_1(name) \
double cr_##name(double x); \
static inline double flint_cr_##name(double x) { return cr_##name(x); }
#define FLINT_CORE_MATH_2(name) \
double cr_##name(double x, double y); \
static inline double flint_cr_##name(double x, double y) { return cr_##name(x, y); }
#endif

FLINT_CORE_MATH_2(pow)
FLINT_CORE_MATH_2(hypot)
FLINT_CORE_MATH_2(atan2)
FLINT_CORE_MATH_1(cbrt)
FLINT_CORE_MATH_1(exp)
FLINT_CORE_MATH_1(exp2)
FLINT_CORE_MATH_1(expm1)
FLINT_CORE_MATH_1(log)
FLINT_CORE_MATH_1(log2)
FLINT_CORE_MATH_1(log10)
FLINT_CORE_MATH_1(log1p)
FLINT_CORE_MATH_1(sin)
FLINT_CORE_MATH_1(cos)
FLINT_CORE_MATH_1(tan)
FLINT_CORE_MATH_1(asin)
FLINT_CORE_MATH_1(acos)
FLINT_CORE_MATH_1(atan)
FLINT_CORE_MATH_1(sinh)
FLINT_CORE_MATH_1(cosh)
FLINT_CORE_MATH_1(tanh)
FLINT_CORE_MATH_1(asinh)
FLINT_CORE_MATH_1(acosh)
FLINT_CORE_MATH_1(atanh)

#define FLINT_MATH(name) flint_cr_##name
/* Correctly rounded, or within 1 ULP in the cases that nobody has found yet
   where the last step of pow or atan2 can't decide */
#define FLINT_MATH_ULP 1

/* Whether the CPU has FMA, and the operating system saves the AVX registers
   that it needs */
static int flint_cpu_has_fma(void) {
#ifdef FLINT_X86_64
    const unsigned needed = (1u << 12) | (1u << 27) | (1u << 28); /* FMA, OSXSAVE, AVX */
#ifdef _MSC_VER
    int info[4];
    __cpuid(info, 1);
    return ((unsigned)info[2] & needed) == needed && (_xgetbv(0) & 6) == 6;
#else
    unsigned a, b, c, d;
    if (!__get_cpuid(1, &a, &b, &c, &d) || (c & needed) != needed) {
        return 0;
    }
    __asm__ ("xgetbv" : "=a" (a), "=d" (d) : "c" (0));
    return (a & 6) == 6;
#endif
#else
    return 0;
#endif
}

/* Call once when the module is loaded. FLINT_NO_FMA=1 in the environment picks
   the slower functions, for tests. Returns a description. */
static const char* flint_core_math_init(void) {
    const char* no_fma = getenv("FLINT_NO_FMA");
    flint_use_fma = flint_cpu_has_fma() && !(no_fma && no_fma[0] == '1');
    return flint_use_fma ? "core-math, fma" : "core-math";
}

#endif
