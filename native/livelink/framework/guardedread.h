/* A read of memory that may not be there: a wrong address gives 0, never a fault. */
#ifndef HLIB_GUARDEDREAD_H
#define HLIB_GUARDEDREAD_H

#include <stddef.h>

/* n bytes from src: 1 copied, 0 when any of them is not committed, readable memory (a guard page stays one) */
int hlib_read_guarded(void *dst, const void *src, size_t n);

#endif
