/* The host tests' shared checks, one test program each: CHECK counts a failed condition and says where, and
   HOSTTEST_END(name) closes main with the summary line and the exit code. */
#ifndef HLIB_HOSTTEST_H
#define HLIB_HOSTTEST_H

#include <stdio.h>

static int fails; /* failed checks so far */

#define CHECK(c)                                                \
    do {                                                        \
        if (!(c)) {                                             \
            printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #c); \
            fails++;                                            \
        }                                                       \
    } while (0)

#define HOSTTEST_END(name)                                    \
    do {                                                      \
        if (fails) {                                          \
            printf("%s: %d check(s) failed\n", name, fails);  \
            return 1;                                         \
        }                                                     \
        printf("%s: all passed\n", name);                     \
        return 0;                                             \
    } while (0)

#endif
