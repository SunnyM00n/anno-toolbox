/* Host test of the name reader of textscan.c (hlib_json_name): a name is whole, or it is refused. Run by
   `build.cmd test`. */
#include "hosttest.h"
#include "util.h"

static int name_of(const char *json, size_t len, char *out, int cap) {
    return hlib_json_name(json, json + len, "name", out, cap);
}

int main(void) {
    char out[32];
    static const char ok[] = "{\"name\": \"Alpha_1\"}";
    CHECK(name_of(ok, sizeof(ok) - 1, out, 32) == 1 && !strcmp(out, "Alpha_1"));
    CHECK(name_of(ok, sizeof(ok) - 1, out, 7) == 0 && !out[0]); /* does not fit: refused, never cut */
    CHECK(name_of(ok, sizeof(ok) - 1, out, 8) == 1);
    static const char odd[] = "{\"name\": \"a b\"}";
    CHECK(name_of(odd, sizeof(odd) - 1, out, 32) == 0); /* a space is no name character */
    static const char empty[] = "{\"name\": \"\"}";
    CHECK(name_of(empty, sizeof(empty) - 1, out, 32) == 0);
    CHECK(name_of("{\"x\": 1}", 8, out, 32) == 0 && name_of("{\"name\": 5}", 11, out, 32) == 0);
    /* the text ends before the closing quote: the part read is not the name */
    static const char cut[] = "{\"name\": \"Alpha";
    CHECK(name_of(cut, sizeof(cut) - 1, out, 32) == 0 && !out[0]);
    /* a name longer than any other reader's buffer is refused whole, not shortened to another name */
    char longer[200];
    memset(longer, 'a', sizeof(longer));
    memcpy(longer, "{\"name\": \"", 10);
    memset(longer + 10, 'a', 150);
    memcpy(longer + 160, "\"}", 3);
    char big[256];
    CHECK(name_of(longer, 162, big, 256) == 1 && strlen(big) == 150);
    CHECK(name_of(longer, 162, big, 100) == 0);
    /* an array cut by a stray `}`: the walk ends there, it does not spin on it (every uncounted loop in the modules) */
    static const char stray[] = "{\"keys\": [\"a\", \"b\"} ]}";
    const char *p = hlib_json_value(stray, stray + sizeof(stray) - 1, "keys"), *v;
    int walked = 0;
    while (walked < 50 && (p = hlib_json_elem(p, stray + sizeof(stray) - 1, &v)) != NULL) walked++;
    CHECK(walked == 2 && p == NULL);
    HOSTTEST_END("textscan_test");
}