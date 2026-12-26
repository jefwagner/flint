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
FLINT_CORE_MATH_1(sin)
FLINT_CORE_MATH_1(cos)
FLINT_CORE_MATH_1(cbrt)

#define FLINT_POW flint_cr_pow
#define FLINT_SIN flint_cr_sin
#define FLINT_COS flint_cr_cos
#define FLINT_CBRT flint_cr_cbrt

/* Whether the CPU has FMA, and the operating system saves the AVX registers
   that it needs */
static int flint_cpu_has_fma(void) {
#if defined(FLINT_X86_64) && defined(_MSC_VER)
    const int needed = (1 << 12) | (1 << 27) | (1 << 28); /* FMA, OSXSAVE, AVX */
    int info[4];
    __cpuid(info, 1);
    return (info[2] & needed) == needed && (_xgetbv(0) & 6) == 6;
#elif defined(FLINT_X86_64)
    __builtin_cpu_init();
    return __builtin_cpu_supports("fma") != 0;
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
