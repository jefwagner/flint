/* flint: compile the functions that follow for x86-64 CPUs with FMA, under
   other names (cr_sin_fma). This is done here and not with -mfma, because one
   build can have several targets (macOS). The system headers come first, so
   that only CORE-MATH's own functions are affected. */
#include <assert.h>
#include <fenv.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <x86intrin.h>

#define cr_pow cr_pow_fma
#define cr_sin cr_sin_fma
#define cr_cos cr_cos_fma
#define cr_cbrt cr_cbrt_fma

#if defined(__clang__)
#pragma clang attribute push (__attribute__((target("fma"))), apply_to = function)
#else
#pragma GCC push_options
#pragma GCC target("fma")
#endif
