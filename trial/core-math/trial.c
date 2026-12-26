/* Trial of CORE-MATH for flint: accuracy, the same bits on every platform, speed

   1. cases.txt: results compared bit for bit with correctly rounded ones.
   2. A checksum over 2 million results per function. It must be the same for
      every compiler, option and platform.
   3. Time per flint for arrays of flints, system library against CORE-MATH. */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include "../../src/flint/flint.h"

double cr_pow(double, double);
double cr_sin(double);
double cr_cos(double);
double cr_cbrt(double);

typedef void loop(int, const flint*, const flint*, flint*);
loop system_pow, system_sin, system_cos, system_cbrt;
loop vendored_pow, vendored_sin, vendored_cos, vendored_cbrt;

/* The checksums from Linux, x86-64, gcc 13 */
static const struct { const char* name; loop *system, *vendored;
                      uint64_t checksum; } functions[] = {
    {"pow", system_pow, vendored_pow, 
     0x54303fffa74201dfull},
    {"sin", system_sin, vendored_sin, 
     0xacabc1e495fb83e9ull},
    {"cos", system_cos, vendored_cos, 
     0xbd00f3eb2a14a242ull},
    {"cbrt", system_cbrt, vendored_cbrt, 
     0x2d113e89ff5318cbull},
};
enum { COUNT = 4, N = 20000 };

static double call(int k, int vendored, double x, double y) {
    switch (k) {
    case 0: return vendored ? cr_pow(x, y) : pow(x, y);
    case 1: return vendored ? cr_sin(x) : sin(x);
    case 2: return vendored ? cr_cos(x) : cos(x);
    default: return vendored ? cr_cbrt(x) : cbrt(x);
    }
}

static uint64_t to_bits(double x) {
    uint64_t u;
    if (isnan(x)) return 0x7ff8000000000000ull;
    memcpy(&u, &x, sizeof u);
    return u;
}

static double from_bits(uint64_t u) {
    double x;
    memcpy(&x, &u, sizeof x);
    return x;
}

/* Doubles between two values, as a count: 1 is the neighbouring double */
static uint64_t steps(double x, double y) {
    int64_t a = (int64_t) to_bits(x), b = (int64_t) to_bits(y);
    if (a < 0) a = INT64_MIN - a;
    if (b < 0) b = INT64_MIN - b;
    return a > b ? (uint64_t) a - (uint64_t) b : (uint64_t) b - (uint64_t) a;
}

static uint64_t state;
static uint64_t random_bits(void) {       /* splitmix64 */
    uint64_t z = (state += 0x9e3779b97f4a7c15ull);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ull;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebull;
    return z ^ (z >> 31);
}
static double uniform(double a, double b) {
    double u = (double) (random_bits() >> 11) * 0x1p-53;
    double width = (b - a) * u;
    return a + width;
}

static int check_cases(const char* path) {
    char name[8];
    unsigned long long x, y, r;
    int total[COUNT] = {0}, wrong[2][COUNT] = {{0}}, failed = 0;
    uint64_t worst[2][COUNT] = {{0}};
    FILE* file = fopen(path, "r");
    if (!file) { printf("can't open %s\n", path); return 1; }
    while (fscanf(file, "%7s %llx %llx %llx", name, &x, &y, &r) == 4) {
        int k = 0;
        while (k < COUNT && strcmp(functions[k].name, name)) k++;
        if (k == COUNT) { printf("unknown function %s\n", name); return 1; }
        total[k]++;
        for (int v = 0; v < 2; v++) {
            double z = call(k, v, from_bits(x), from_bits(y));
            uint64_t off = steps(z, from_bits(r));
            wrong[v][k] += off != 0;
            if (off > worst[v][k]) worst[v][k] = off;
        }
    }
    fclose(file);
    printf("1. Not correctly rounded (and the largest distance, in doubles)\n");
    printf("   %-6s %6s  %18s  %18s\n", "", "cases", "system", "CORE-MATH");
    for (int k = 0; k < COUNT; k++) {
        printf("   %-6s %6d  %9d (%6llu)  %9d (%6llu)\n", functions[k].name,
               total[k], wrong[0][k], (unsigned long long) worst[0][k],
               wrong[1][k], (unsigned long long) worst[1][k]);
        failed |= wrong[1][k] != 0 || total[k] == 0;
    }
    return failed;
}

static int check_sums(void) {
    int failed = 0;
    printf("2. Checksums of 2 million CORE-MATH results\n");
    for (int k = 0; k < COUNT; k++) {
        uint64_t sum = 0;
        state = 1;
        for (int i = 0; i < 2000000; i++) {
            double x, y = 0;
            if (i % 4 == 0) {             /* any double at all */
                x = from_bits(random_bits());
                y = from_bits(random_bits());
            } else {
                x = k ? uniform(-100, 100) : uniform(0, 100);
                y = uniform(-50, 50);
            }
            sum = sum * 0x100000001b3ull ^ to_bits(call(k, 1, x, y));
        }
        printf("   %-6s %016llx %s\n", functions[k].name,
               (unsigned long long) sum,
               sum == functions[k].checksum ? "ok" : "DIFFERENT");
        failed |= sum != functions[k].checksum;
    }
    return failed;
}

static double now(void) {
    struct timespec t;
    timespec_get(&t, TIME_UTC);
    return (double) t.tv_sec * 1e9 + (double) t.tv_nsec;
}

static double time_loop(loop* f, const flint* x, const flint* y) {
    static flint out[N];
    double best = 1e99;
    for (int r = 0; r < 30; r++) {
        double t = now();
        f(N, x, y, out);
        t = now() - t;
        if (t < best) best = t;
    }
    return best / N;
}

static void check_speed(void) {
    static flint x[N], y[N];
    printf("3. Nanoseconds per flint in an array\n");
    printf("   %-6s %8s %10s %7s\n", "", "system", "CORE-MATH", "ratio");
    for (int k = 0; k < COUNT; k++) {
        double s, v;
        state = 2;
        for (int i = 0; i < N; i++) {
            x[i] = double_to_flint(k ? uniform(-10, 10) : uniform(0.1, 10));
            y[i] = double_to_flint(uniform(-5, 5));
        }
        s = time_loop(functions[k].system, x, y);
        v = time_loop(functions[k].vendored, x, y);
        printf("   %-6s %8.1f %10.1f %6.2fx\n", functions[k].name, s, v, v / s);
    }
}

int main(int argc, char** argv) {
    int failed = check_cases(argc > 1 ? argv[1] : "cases.txt");
    failed |= check_sums();
    check_speed();
    printf("%s\n", failed ? "FAILED" : "PASSED (accuracy)");
    return failed;
}
