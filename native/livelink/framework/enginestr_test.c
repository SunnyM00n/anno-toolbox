/* Host test of the checked engine string reader (enginestr_logic.c) on strings laid out by hand. build.cmd test. */
#include "enginestr_logic.h"
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "hosttest.h"

/* the test's own layout: the buffer or pointer first, then size and capacity */
typedef struct {
    union {
        char narrow[16];
        uint16_t wide[8];
        const void *pointer;
    } u;
    uint64_t size, capacity;
} Str;

static const HlibEStrLayout k_narrow = {offsetof(Str, size), offsetof(Str, capacity), 15};
static const HlibEStrLayout k_wide = {offsetof(Str, size), offsetof(Str, capacity), 7};

static Str inline_str(const char *text) {
    Str s;
    memset(&s, 0, sizeof(s));
    strcpy_s(s.u.narrow, sizeof(s.u.narrow), text);
    s.size = strlen(text);
    s.capacity = 15;
    return s;
}

static Str pointer_str(const void *text, uint64_t size, uint64_t capacity) {
    Str s;
    memset(&s, 0, sizeof(s));
    s.u.pointer = text;
    s.size = size;
    s.capacity = capacity;
    return s;
}

static void inline_and_pointer_forms(void) {
    static const char long_text[] = "data/base/config/export/properties.xml";
    static const uint16_t wide_text[] = {'a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'i', 0};
    Str s = inline_str("island_07"), p = pointer_str(long_text, 38, 40), w = pointer_str(wide_text, 9, 9);
    size_t len = 99;
    CHECK(hlib_estr_data(&s, &k_narrow, 250, &len) == (const void *)&s && len == 9);
    CHECK(hlib_estr_data(&p, &k_narrow, 250, &len) == (const void *)long_text && len == 38);
    CHECK(hlib_estr_data(&w, &k_wide, 250, &len) == (const void *)wide_text && len == 9);
}

static void refusals(void) {
    static const char text[] = "abcdefghijklmnopqrstuvwxyz";
    Str over_capacity = pointer_str(text, 41, 40), huge = pointer_str(text, 20, HLIB_ESTR_MAX + 1ull),
        no_pointer = pointer_str(NULL, 20, 40), over_max = pointer_str(text, 20, 40);
    size_t len = 99;
    CHECK(!hlib_estr_data(NULL, &k_narrow, 250, &len) && len == 0);
    CHECK(!hlib_estr_data(&over_capacity, &k_narrow, 250, &len) && len == 0);
    CHECK(!hlib_estr_data(&huge, &k_narrow, 250, &len));
    CHECK(!hlib_estr_data(&no_pointer, &k_narrow, 250, &len));
    CHECK(!hlib_estr_data(&over_max, &k_narrow, 19, &len));
    CHECK(hlib_estr_data(&over_max, &k_narrow, 20, &len) != NULL && len == 20);
}

static void copies(void) {
    static const char text[] = "abcdefghijklmnopqrstuvwxyz";
    Str s = pointer_str(text, 26, 31), bad = pointer_str(text, 32, 31), empty = inline_str("");
    char out[8];
    CHECK(hlib_estr_copy(&s, &k_narrow, out, (int)sizeof(out)) == 7 && !strcmp(out, "abcdefg"));
    strcpy_s(out, sizeof(out), "stale");
    CHECK(hlib_estr_copy(&bad, &k_narrow, out, (int)sizeof(out)) == 0 && !out[0]);
    CHECK(hlib_estr_copy(&empty, &k_narrow, out, (int)sizeof(out)) == 0 && !out[0]);
    CHECK(hlib_estr_copy(&s, &k_narrow, out, 0) == 0);
}

int main(void) {
    inline_and_pointer_forms();
    refusals();
    copies();
    HOSTTEST_END("enginestr_test");
}
