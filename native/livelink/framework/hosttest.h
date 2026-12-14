/* The host tests' shared checks, one test program each: CHECK counts a failed condition and says where, and
   HOSTTEST_END(name) closes main with the summary line and the exit code. */
#ifndef HLIB_HOSTTEST_H
#define HLIB_HOSTTEST_H

#include <stdio.h>
#include <string.h>

static int fails; /* failed checks so far */

#define CHECK(c)                                                \
    do {                                                        \
        if (!(c)) {                                             \
            printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #c); \
            fails++;                                            \
        }                                                       \
    } while (0)

/* an asset text without its ModOps (a pre-merged document): every <ModOp ...> and </ModOp> overwritten with blanks,
   in place */
static inline void hosttest_blank_modops(char *text) {
    for (char *p = text; (p = strstr(p, "<ModOp")) != NULL;) {
        char *close = strchr(p, '>');
        memset(p, ' ', close ? (size_t)(close - p) + 1 : strlen(p)); /* an unterminated tag: to the end */
    }
    for (char *p = text; (p = strstr(p, "</ModOp>")) != NULL;) memset(p, ' ', 8);
}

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
