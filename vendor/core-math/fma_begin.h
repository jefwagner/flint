/* flint: compile the functions that follow for x86-64 CPUs with FMA, under
   other names (cr_sin_fma). This is done here and not with -mfma, because one
   build can have several targets (macOS). The system headers come first, so
   that only CORE-MATH's own functions are affected. */
#include <assert.h>
#include <errno.h>
#include <fenv.h>
#include <inttypes.h>
#include <math.h>
#include <stdint.h>
#include <string.h>
#include <x86intrin.h>

#define FLINT_FMA
#define cr_acos cr_acos_fma
#define cr_acosh cr_acosh_fma
#define cr_asin cr_asin_fma
#define cr_asinh cr_asinh_fma
#define cr_atan cr_atan_fma
#define cr_atan2 cr_atan2_fma
#define cr_atanh cr_atanh_fma
#define cr_cbrt cr_cbrt_fma
#define cr_cos cr_cos_fma
#define cr_cosh cr_cosh_fma
#define cr_exp cr_exp_fma
#define cr_exp2 cr_exp2_fma
#define cr_expm1 cr_expm1_fma
#define cr_hypot cr_hypot_fma
#define cr_log cr_log_fma
#define cr_log10 cr_log10_fma
#define cr_log1p cr_log1p_fma
#define cr_log2 cr_log2_fma
#define cr_pow cr_pow_fma
#define cr_sin cr_sin_fma
#define cr_sinh cr_sinh_fma
#define cr_tan cr_tan_fma
#define cr_tanh cr_tanh_fma

#if defined(__clang__)
#pragma clang attribute push (__attribute__((target("fma"))), apply_to = function)
#else
#pragma GCC push_options
#pragma GCC target("fma")
#endif
