/* Host test of the per-area slot table (areaslots_logic.c): claiming, the combine order, the two payloads and the game
   second they were written in, a lapsed slot, a session's end, a full table and the areas of an upkeep call. build.cmd test. */
#include "areaslots_logic.h"
#include <stdio.h>
#include <string.h>
#include "hosttest.h"

static void write_at(ASlots *t, int at, long long second) {
    asl_end(t, at, asl_begin(t, at), second);
}

static void order_is_the_areas_not_the_arrival(void) {
    ASlots a, b;
    int oa[ASL_MAX], ob[ASL_MAX];
    const int areas[4] = {0x303, 0x101, 0x404, 0x202};
    memset(&a, 0, sizeof(a));
    memset(&b, 0, sizeof(b));
    for (int i = 0; i < 4; i++) asl_slot(&a, areas[i], NULL);
    for (int i = 3; i >= 0; i--) asl_slot(&b, areas[i], NULL);
    CHECK(asl_order(&a, oa, ASL_MAX) == 4 && asl_order(&b, ob, ASL_MAX) == 4);
    for (int i = 0; i < 4; i++) CHECK(a.s[oa[i]].area == b.s[ob[i]].area && a.s[oa[i]].area == 0x101 * (i + 1));
    CHECK(asl_slot(&a, 0x303, NULL) == asl_slot(&a, 0x303, NULL)); /* one slot per area */
}

static void a_slot_is_written_once_a_game_second(void) {
    ASlots t;
    memset(&t, 0, sizeof(t));
    int at = asl_slot(&t, 5, NULL);
    CHECK(asl_due(&t, at, 1000) == 1);
    write_at(&t, at, asl_second(1000));
    CHECK(asl_due(&t, at, 1999) == 0 && asl_due(&t, at, 2000) == 1);
    CHECK(asl_due(&t, at, -1) == 0 && asl_second(-1) == -1); /* the clock is not readable */
    write_at(&t, at, 2);
    CHECK(asl_due(&t, at, 1000) == 0); /* the earlier second still holds a payload */
}

static void a_combine_reads_only_finished_seconds_whatever_the_order(void) {
    ASlots t;
    int out[ASL_MAX];
    memset(&t, 0, sizeof(t));
    int at = asl_slot(&t, 7, NULL);
    CHECK(asl_readable(&t, 5, out, ASL_MAX) == 0); /* nothing written yet */
    write_at(&t, at, 4);
    CHECK(asl_readable(&t, 4, out, ASL_MAX) == 0); /* a write of the combine's own second never counts */
    CHECK(asl_readable(&t, 5, out, ASL_MAX) == 1 && out[0] == asl_payload(at, 0));
    /* the job writes second 5 beside the combine of second 5: before or after it, the combine reads second 4's payload */
    int first_read, second_read;
    first_read = asl_readable(&t, 5, out, ASL_MAX), first_read = first_read ? out[0] : -1;
    write_at(&t, at, 5);
    second_read = asl_readable(&t, 5, out, ASL_MAX), second_read = second_read ? out[0] : -1;
    CHECK(first_read == second_read && first_read == asl_payload(at, 0));
    CHECK(asl_readable(&t, 6, out, ASL_MAX) == 1 && out[0] == asl_payload(at, 1)); /* the next second sees the new one */
    /* the second written is not overwritten while a combine still needs it: the older payload is the one refilled */
    write_at(&t, at, 6);
    CHECK(asl_readable(&t, 6, out, ASL_MAX) == 1 && out[0] == asl_payload(at, 1) && t.s[at].sec[0] == 6);
}

static void a_payload_older_than_two_seconds_is_left_out(void) {
    ASlots t;
    int out[ASL_MAX];
    memset(&t, 0, sizeof(t));
    int at = asl_slot(&t, 7, NULL);
    write_at(&t, at, 10);
    CHECK(asl_readable(&t, 11, out, ASL_MAX) == 1 && asl_readable(&t, 12, out, ASL_MAX) == 1);
    CHECK(asl_readable(&t, 13, out, ASL_MAX) == 0); /* its buildings may be gone: it no longer counts, the slot lapses later */
    CHECK(asl_slot(&t, 7, NULL) == at);
}

static void readable_payloads_come_in_area_order(void) {
    ASlots t;
    int out[ASL_MAX];
    memset(&t, 0, sizeof(t));
    int hi = asl_slot(&t, 0x202, NULL), lo = asl_slot(&t, 0x101, NULL);
    write_at(&t, hi, 1);
    write_at(&t, lo, 1);
    CHECK(asl_readable(&t, 2, out, ASL_MAX) == 2 && out[0] == asl_payload(lo, 0) && out[1] == asl_payload(hi, 0));
}

static void a_slot_lapses_unless_written_and_goes_with_its_session(void) {
    ASlots t;
    int sa, sb;
    memset(&t, 0, sizeof(t));
    asl_slot(&t, 1, &sa);
    asl_slot(&t, 2, &sb);
    int gone = 0;
    for (int i = 0; i < ASL_STALE + 1; i++) {
        asl_slot(&t, 1, &sa); /* area 1 keeps writing */
        gone += asl_step(&t);
    }
    int order[ASL_MAX];
    CHECK(gone == 1 && asl_order(&t, order, ASL_MAX) == 1 && t.s[order[0]].area == 1);
    asl_slot(&t, 2, &sb);
    CHECK(asl_drop_key(&t, &sb) == 1 && asl_order(&t, order, ASL_MAX) == 1);
    CHECK(asl_drop_key(&t, &sb) == 0);
    asl_clear(&t);
    CHECK(asl_order(&t, order, ASL_MAX) == 0);
}

static void a_full_table_keeps_the_lowest_areas_whatever_came_first(void) {
    ASlots up, down;
    int oa[ASL_MAX], ob[ASL_MAX];
    memset(&up, 0, sizeof(up));
    memset(&down, 0, sizeof(down));
    for (int i = 0; i < ASL_MAX + 5; i++) asl_slot(&up, 100 + i, NULL); /* the low ones first */
    for (int i = ASL_MAX + 4; i >= 0; i--) asl_slot(&down, 100 + i, NULL); /* the high ones first */
    CHECK(asl_order(&up, oa, ASL_MAX) == ASL_MAX && asl_order(&down, ob, ASL_MAX) == ASL_MAX);
    for (int i = 0; i < ASL_MAX; i++) CHECK(up.s[oa[i]].area == 100 + i && down.s[ob[i]].area == 100 + i); /* the same lowest N */
    CHECK(asl_slot(&up, 999, NULL) == -1);
    CHECK(asl_slot(&up, 100, NULL) >= 0); /* a known area still finds its slot */
    int at = asl_slot(&up, 50, NULL); /* a lower newcomer takes the highest slot, whose payloads are cleared */
    CHECK(at >= 0 && up.s[at].sec[0] == -1 && up.s[at].sec[1] == -1);
}

static int area_of(const void *ctx, int i) { return ((const int *)ctx)[i]; }

static void the_areas_of_a_call_are_distinct_and_a_cut_off_is_reported(void) {
    const int comps[] = {5, 5, -1, 7, 5, 9, 7, 11, 13};
    int out[8], cut;
    CHECK(asl_areas_of(9, area_of, comps, out, 8, &cut) == 5 && !cut && out[0] == 5 && out[1] == 7 && out[2] == 9 && out[4] == 13);
    CHECK(asl_areas_of(9, area_of, comps, out, 3, &cut) == 3 && cut); /* the rest are left out and the call says so */
    CHECK(asl_areas_of(0, area_of, comps, out, 3, &cut) == 0 && !cut);
}

static void an_area_belongs_to_a_session_by_its_low_bits(void) {
    CHECK(asl_in_session(0x41, 1) && asl_in_session(0x81, 1) && !asl_in_session(0x42, 1));
    CHECK(!asl_in_session(0, 0) && !asl_in_session(-1, 0x3f) && !asl_in_session(-0x41, 1)); /* none or no object: never */
}

int main(void) {
    an_area_belongs_to_a_session_by_its_low_bits();
    order_is_the_areas_not_the_arrival();
    a_slot_is_written_once_a_game_second();
    a_combine_reads_only_finished_seconds_whatever_the_order();
    a_payload_older_than_two_seconds_is_left_out();
    readable_payloads_come_in_area_order();
    a_slot_lapses_unless_written_and_goes_with_its_session();
    a_full_table_keeps_the_lowest_areas_whatever_came_first();
    the_areas_of_a_call_are_distinct_and_a_cut_off_is_reported();
    HOSTTEST_END("areaslots_test");
}
