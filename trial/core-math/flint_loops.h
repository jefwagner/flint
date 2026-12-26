/* The real flint functions over an array, as numpy's loop calls them. Compiled
   twice: with the system's math functions and with CORE-MATH's. */
#include "../../src/flint/flint.h"

void LOOP(sin)(int n, const flint* x, const flint* y, flint* out) {
    for (int i = 0; i < n; i++) out[i] = flint_sin(x[i]);
}
void LOOP(cos)(int n, const flint* x, const flint* y, flint* out) {
    for (int i = 0; i < n; i++) out[i] = flint_cos(x[i]);
}
void LOOP(cbrt)(int n, const flint* x, const flint* y, flint* out) {
    for (int i = 0; i < n; i++) out[i] = flint_cbrt(x[i]);
}
void LOOP(pow)(int n, const flint* x, const flint* y, flint* out) {
    for (int i = 0; i < n; i++) out[i] = flint_power(x[i], y[i]);
}
