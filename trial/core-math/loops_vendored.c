#include <math.h>
double cr_pow(double, double);
double cr_sin(double);
double cr_cos(double);
double cr_cbrt(double);
/* Pasted as is by LOOP and FLINT_MONOTONIC, so the flint_ names don't change */
#define LOOP(name) vendored_##name
#define pow cr_pow
#define sin cr_sin
#define cos cr_cos
#define cbrt cr_cbrt
#include "flint_loops.h"
