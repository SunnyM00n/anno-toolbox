/* Host test of the enum shim (shim.c): the lookups over a table a game registers, here a table of invented names. Run by
   `build.cmd test`. */
#include "hosttest.h"
#include "util.h"

static void test_factions(void) {
    static const HlibFactionRow rows[] = {{"Alpha", "Al"}, {"Betas", "Beta"}, {"Gammas", "Gam"}};
    /* nothing is known before a game registers its table */
    CHECK(hlib_faction_count() == 0 && hlib_faction_by_key("Alpha", 5) == -1 && !hlib_faction_key(0));
    hlib_shim_register_factions(rows, 3);
    CHECK(hlib_faction_count() == 3 && !strcmp(hlib_faction_key(0), "Alpha") && !strcmp(hlib_faction_key(2), "Gammas"));
    hlib_shim_register_factions(rows, -1); /* a negative count registers none */
    CHECK(hlib_faction_count() == 0);
    hlib_shim_register_factions(rows, 3);
    CHECK(!strcmp(hlib_faction_label(1), "Betas") && !strcmp(hlib_faction_label(-1), "?") && !strcmp(hlib_faction_label(3), "?"));
    CHECK(!hlib_faction_key(-1) && !hlib_faction_key(3) && !hlib_faction_tag(3) && !strcmp(hlib_faction_tag(1), "Beta"));
    CHECK(hlib_faction_by_key("Betas", 5) == 1 && hlib_faction_by_key("Beta", 4) == -1 && hlib_faction_by_key("Alphax", 6) == -1);
    CHECK(hlib_faction_by_tag("Beta Giver", 10) == 1 && hlib_faction_by_tag("Al", 2) == 0 && hlib_faction_by_tag("G", 1) == -1);
    CHECK(hlib_faction_by_tag_exact("Gam", 3) == 2 && hlib_faction_by_tag_exact("Gammas", 6) == -1);
    const char *names = "Alpha Gammas x Betas Gammas";
    CHECK(hlib_faction_mask(names, names + strlen(names)) == 7 && hlib_faction_mask(names, names + 5) == 1);
    CHECK(hlib_faction_mask(names, names) == 0);
    CHECK(!strcmp(hlib_faction_of_level("Alpha2"), "Alpha") && !strcmp(hlib_faction_of_level("Gammas"), "Gammas"));
    CHECK(!hlib_faction_of_level("AlphaRuin") && !hlib_faction_of_level("Beta3") && !hlib_faction_of_level(NULL));
}

static void test_sessions(void) {
    CHECK(!hlib_session_kind_key(0) && !hlib_session_region_asset(HLIB_SESSION_SURFACE, 1, 7) && !hlib_session_is_region(300u, 7));
    hlib_shim_register_session_kind(HLIB_SESSION_SURFACE, "surface", 300u);
    hlib_shim_register_session_kind(-1, "none", 1u); /* out of range: ignored */
    CHECK(!strcmp(hlib_session_kind_key(HLIB_SESSION_SURFACE), "surface") && !hlib_session_kind_key(HLIB_SESSION_KINDS));
    CHECK(hlib_session_region_asset(HLIB_SESSION_SURFACE, 1, 900u) == 300u); /* the game's own asset */
    CHECK(hlib_session_region_asset(HLIB_SESSION_SURFACE, 0, 900u) == 900u && !hlib_session_region_asset(5, 0, 7));
    CHECK(hlib_session_is_region(300u, 900u) && hlib_session_is_region(900u, 900u) && !hlib_session_is_region(0, 0));
    CHECK(!hlib_session_is_region(301u, 900u));
}

static void test_check(void) {
    static const char same[] = "{\"x\": 1, \"enum_shim\": {\"factions\": {\"keys\": [\"Alpha\", \"Betas\", \"Gammas\"]}}}";
    static const char swapped[] = "{\"enum_shim\": {\"factions\": {\"keys\": [\"Alpha\", \"Gammas\", \"Betas\"]}}}";
    static const char more[] = "{\"enum_shim\": {\"factions\": {\"keys\": [\"Alpha\", \"Betas\", \"Gammas\", \"Delta\"]}}}";
    CHECK(hlib_shim_check(same, sizeof(same) - 1) == 1 && hlib_shim_check(swapped, sizeof(swapped) - 1) == 0);
    CHECK(hlib_shim_check(more, sizeof(more) - 1) == 0 && hlib_shim_check("{}", 2) == -1);
    CHECK(hlib_shim_check("{\"enum_shim\": {\"other\": {}}}", 28) == -1);
}

int main(void) {
    test_factions();
    test_sessions();
    test_check();
    HOSTTEST_END("shim_test");
}
