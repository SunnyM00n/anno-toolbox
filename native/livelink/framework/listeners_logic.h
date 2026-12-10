/* A fixed list of listeners behind one layer of a shared engine point (hookpoints.c), pure. They run
   last-registered first: the order in which stacked after-layers ran their own part, which these lists replaced.
   hookpoints_test.c covers it. Start at hlib_listeners_add. */
#ifndef HLIB_LISTENERS_LOGIC_H
#define HLIB_LISTENERS_LOGIC_H

#include <windows.h>

#define HLIB_LISTENERS_MAX 16 /* [I] twice the most any point has today (ten on the units' step) */

typedef struct {
    void *fn[HLIB_LISTENERS_MAX];
    volatile LONG n; /* written after fn[], so a runner never sees an empty place */
} HlibListeners;

/* 1 added; 0 the list is full. One adder at a time (a module's install). */
static __inline int hlib_listeners_add(HlibListeners *l, void *fn) {
    LONG n = l->n;
    if (!fn || n >= HLIB_LISTENERS_MAX) return 0;
    l->fn[n] = fn;
    InterlockedExchange(&l->n, n + 1);
    return 1;
}

#endif
