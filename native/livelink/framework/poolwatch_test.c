/* Host test of poolwatch_logic.c: an area is empty only when both its pools were seen empty in one step. */
#include "poolwatch_logic.h"
#include "hosttest.h"

static PoolWatch w;

int main(void) {
    int area_a, area_b, p1, p2, p3;
    pw_reset(&w);
    pw_report(&w, &area_a, &p1, 900, 1); /* nobody has asked yet: nothing is kept */
    CHECK(pw_known(&w, &area_a) == 0);
    pw_want(&w);
    CHECK(pw_empty(&w, &area_a, 1000) == -1 && pw_known(&w, &area_a) == 0); /* never reported */
    pw_report(&w, &area_a, &p1, 1000, 1);
    CHECK(pw_known(&w, &area_a) == 1);
    CHECK(pw_empty(&w, &area_a, 1000) == -1); /* only one of the two pools seen */
    pw_report(&w, &area_a, &p2, 1000, 1);
    CHECK(pw_empty(&w, &area_a, 1000) == 1 && pw_known(&w, &area_a) == 2); /* both empty in the same step */
    pw_report(&w, &area_a, &p1, 1100, 1);
    CHECK(pw_empty(&w, &area_a, 1100) == -1); /* the second pool's report is of the step before: not the same step */
    pw_report(&w, &area_a, &p2, 1100, 1);
    CHECK(pw_empty(&w, &area_a, 1100) == 1);
    pw_report(&w, &area_a, &p2, 1200, 0); /* a building appears in one pool */
    CHECK(pw_empty(&w, &area_a, 1200) == 0);
    pw_report(&w, &area_a, &p1, 1200, 1);
    CHECK(pw_empty(&w, &area_a, 1200) == 0); /* the other pool being empty does not make the area so */
    CHECK(pw_empty(&w, &area_b, 1200) == -1); /* another area knows nothing of it */
    /* stale and foreign time */
    pw_report(&w, &area_a, &p2, 2000, 1);
    pw_report(&w, &area_a, &p1, 2000, 1);
    CHECK(pw_empty(&w, &area_a, 2000 + PW_FRESH_MS) == 1);
    CHECK(pw_empty(&w, &area_a, 2000 + PW_FRESH_MS + 1) == -1); /* too old to say */
    CHECK(pw_empty(&w, &area_a, 1500) == -1);                   /* reported at a later game time: another game */
    /* a rebuilt pool: a third pointer takes the slot of the pool reported longest ago */
    pw_report(&w, &area_a, &p3, 2100, 1);
    pw_report(&w, &area_a, &p3, 2100, 1);
    CHECK(pw_empty(&w, &area_a, 2100) == -1); /* p3 and one old pool: different steps */
    /* a full table drops the area reported longest ago, keeps the newest */
    static int areas[PW_AREAS + 1];
    pw_reset(&w);
    pw_want(&w);
    for (int i = 0; i < PW_AREAS; i++) {
        pw_report(&w, &areas[i], &p1, 100 + i, 1);
        pw_report(&w, &areas[i], &p2, 100 + i, 1);
    }
    pw_report(&w, &areas[PW_AREAS], &p1, 5000, 1);
    pw_report(&w, &areas[PW_AREAS], &p2, 5000, 1);
    CHECK(pw_empty(&w, &areas[PW_AREAS], 5000) == 1);
    CHECK(pw_empty(&w, &areas[0], 5000) == -1);
    HOSTTEST_END("poolwatch_test");
}
