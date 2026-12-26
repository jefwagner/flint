/* flint: atan2.c for x86-64 CPUs with FMA, empty elsewhere */
#ifdef __x86_64__
#include "../fma_begin.h"
#include "atan2.c"
#include "../fma_end.h"
#else
typedef int flint_not_empty;
#endif
