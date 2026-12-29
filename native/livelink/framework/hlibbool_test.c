/* Host test of HlibBool (targets.h): an engine function that returns a C++ bool sets al only, so a pointer type that
   reads more than one byte sees the leftover bytes of rax. */
#include <stdint.h>
#include "targets.h"
#include "hosttest.h"

static uint64_t fake_false(void *p) { (void)p; return 0x00007FF612340000ull; } /* al = 0, a pointer above it */
static uint64_t fake_true(void *p) { (void)p; return 0x00007FF612340001ull; }

static int as_int(uint64_t (*f)(void *)) { return ((int (*)(void *))f)(0); }
static int as_bool(uint64_t (*f)(void *)) { return ((HlibBool (*)(void *))f)(0) != 0; }

int main(void) {
    CHECK(sizeof(HlibBool) == 1);
    CHECK(as_bool(fake_false) == 0 && as_bool(fake_true) == 1);
    CHECK(as_int(fake_false) != 0); /* what the int declaration read: a false that looks true */
    HOSTTEST_END("hlibbool_test");
}