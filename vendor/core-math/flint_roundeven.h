/* flint: round to the nearest integer, ties to even, for finite x. Used for
   CORE-MATH's roundeven_finite: __builtin_roundeven can become a call to
   roundeven, which not every C library has. */
#if defined(FLINT_FMA)
static inline double roundeven_finite (double x)
{
  double r;
  __asm__ ("vroundsd $0x8,%1,%1,%0" : "=x" (r) : "x" (x));
  return r;
}
#elif defined(__aarch64__)
static inline double roundeven_finite (double x)
{
  double r;
  __asm__ ("frintn %d0, %d1" : "=w" (r) : "w" (x));
  return r;
}
#else
/* Needs the rounding mode to be to nearest, as flint does everywhere */
static inline double roundeven_finite (double x)
{
  const double big = 0x1p52;
  double a = __builtin_fabs (x);
  if (!(a < big))
    return x;
  return __builtin_copysign ((a + big) - big, x);
}
#endif
