/* Host test of the settings overlay's pure parts (config_logic.c): the keys a branch may not set, the player's ini
   line winning over the branch's with the old spelling of a key, and the overlay read from a branch record's
   settings object. build.cmd test. */
#include "config_logic.h"
#include <stdio.h>
#include <string.h>
#include "hosttest.h"

static void test_allowed(void) {
    CHECK(cfo_key_allowed("trees") && cfo_key_allowed("lifecycle_x") && cfo_key_allowed("safe"));
    CHECK(!cfo_key_allowed("safe_mode") && !cfo_key_allowed("Lifecycle") && !cfo_key_allowed("SAFE_MODE"));
}

static void test_pick(void) {
    HlibIniPair ini[3], ovl[3];
    int from = -1, n;
    n = hlib_ini_parse("trees=0\nLicences_cap=40\nfleet=1\n", ini, 3, NULL);
    CHECK(n == 3);
    CHECK(3 == hlib_ini_parse("trees=1\nlogistics=1\nmoney_licenses_cap=99\n", ovl, 3, NULL));
    /* the player's line wins, whatever the overlay says */
    CHECK(cfo_pick(ini, 3, ovl, 3, "trees", NULL, &from) == 0 && from == CFO_FROM_INI);
    /* a key only the branch sets */
    CHECK(cfo_pick(ini, 3, ovl, 3, "LOGISTICS", NULL, &from) == 1 && from == CFO_FROM_OVERLAY);
    /* the player's old spelling still wins over the branch's new one */
    CHECK(cfo_pick(ini, 3, ovl, 3, "money_licenses_cap", "licences_cap", &from) == 1 && from == CFO_FROM_INI);
    CHECK(cfo_pick(ini, 2, ovl, 3, "money_licenses_cap", NULL, &from) == 2 && from == CFO_FROM_OVERLAY);
    CHECK(cfo_pick(ini, 3, ovl, 3, "nothing", "nothing_old", &from) == -1);
    /* no overlay: the ini alone, as before */
    CHECK(cfo_pick(ini, 3, NULL, 0, "fleet", NULL, &from) == 2 && from == CFO_FROM_INI);
    CHECK(cfo_pick(ini, 3, NULL, 0, "logistics", NULL, &from) == -1);
    CHECK(cfo_pick(NULL, 0, NULL, 0, "trees", NULL, &from) == -1);
}

static int overlay_of(const char *obj, HlibIniPair *out, int max, CfoCounts *c) {
    return cfo_overlay_parse(obj, obj + strlen(obj), out, max, c);
}

static void test_parse(void) {
    HlibIniPair o[8];
    CfoCounts c;
    int n = overlay_of("{\"trees\": 1, \"fleet\": \"on\", \"logistics\": true, \"farm_growth\": false,\n"
                       "  \"perf_log\": -30, \"scale\": 1.5}",
                       o, 8, &c);
    CHECK(n == 6 && c.taken == 6 && !c.refused && !c.bad && !c.cut);
    CHECK(0 == strcmp(o[0].key, "trees") && 0 == strcmp(o[0].value, "1"));
    CHECK(0 == strcmp(o[1].value, "on") && 0 == strcmp(o[2].value, "1") && 0 == strcmp(o[3].value, "0"));
    CHECK(0 == strcmp(o[4].value, "-30") && 0 == strcmp(o[5].value, "1.5"));
    CHECK(!o[0].used && !o[0].warned);
    /* the player's keys left out, values that are no plain value counted, a key twice takes its last value */
    n = overlay_of("{\"safe_mode\": 1, \"lifecycle\": 1, \"a\": null, \"b\": [1], \"c\": {\"d\": 1}, \"e\": \"x\\\"y\", "
                   "\"trees\": 0, \"trees\": 1}",
                   o, 8, &c);
    CHECK(n == 1 && c.refused == 2 && 0 == strcmp(c.first_refused, "safe_mode") && c.bad == 4);
    CHECK(0 == strcmp(o[0].key, "trees") && 0 == strcmp(o[0].value, "1"));
    /* a key or a value too long for the ini's pair */
    n = overlay_of("{\"a_key_that_is_far_too_long_for_the_ini_pair_of_the_library\": 1, \"v\": \"0123456789012345678901"
                   "234567890123456789012345678901234567890123456789012345678901234567890123456789\"}",
                   o, 8, &c);
    CHECK(n == 0 && c.bad == 2);
    /* more than max */
    n = overlay_of("{\"a\": 1, \"b\": 2, \"c\": 3}", o, 2, &c);
    CHECK(n == 2 && c.cut == 1);
    /* not an object, empty, absent, truncated */
    CHECK(overlay_of("[1]", o, 8, &c) == 0 && overlay_of("{}", o, 8, &c) == 0 && overlay_of("", o, 8, &c) == 0);
    CHECK(cfo_overlay_parse(NULL, NULL, o, 8, &c) == 0 && c.taken == 0);
    const char *cut = "{\"trees\": 1, \"fleet\": \"o";
    n = cfo_overlay_parse(cut, cut + strlen(cut), o, 8, &c);
    CHECK(n == 1 && c.bad == 1 && 0 == strcmp(o[0].key, "trees"));
}

int main(void) {
    /* safe mode as the redirect and the core both decide it: the attach's Shift sample stands */
    CHECK(cfo_safe_mode(0, 1, 0) && !cfo_safe_mode(0, 0, 1) && cfo_safe_mode(0, -1, 1) && !cfo_safe_mode(0, -1, 0));
    CHECK(cfo_safe_mode(1, 0, 0));
    test_allowed();
    test_pick();
    test_parse();
    HOSTTEST_END("config_test");
}
