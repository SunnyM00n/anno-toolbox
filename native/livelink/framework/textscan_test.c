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
    static const char flags[] = "{\"on\": true, \"off\": false, \"n\": 7, \"s\": \"x\"}";
    const char *fe = flags + sizeof(flags) - 1;
    CHECK(hlib_json_num(flags, fe, "on", 9) == 1 && hlib_json_num(flags, fe, "off", 9) == 0); /* a boolean is read, not defaulted */
    CHECK(hlib_json_num(flags, fe, "n", 9) == 7 && hlib_json_num(flags, fe, "s", 9) == 9 && hlib_json_num(flags, fe, "none", 9) == 9);
    static const char xml[] = "<A><N>12.5</N><W>word</W><L>0123456789012345678901234567890123456789012</L><X>abc</X></A>";
    const char *xe = xml + sizeof(xml) - 1;
    double d = -1;
    char t[6];
    CHECK(hlib_xml_double(xml, xe, "N", &d) && d == 12.5);
    CHECK(!hlib_xml_double(xml, xe, "None", &d) && d == 12.5); /* absent: the value stays */
    CHECK(!hlib_xml_double(xml, xe, "L", &d) && !hlib_xml_double(xml, xe, "X", &d) && d == 12.5); /* too long, no number */
    CHECK(hlib_xml_text(xml, xe, "W", t, sizeof t) && !strcmp(t, "word"));
    CHECK(!hlib_xml_text(xml, xe, "L", t, sizeof t) && !hlib_xml_text(xml, xe, "None", t, sizeof t)); /* a cut text is refused */
    CHECK(!hlib_xml_text(xml, xe, "W", t, 4) && hlib_xml_text(xml, xe, "W", t, 5)); /* the end fits cap or it is a cut */
    HOSTTEST_END("textscan_test");
}