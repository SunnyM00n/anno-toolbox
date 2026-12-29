/* Host test of the pause arbiter's table (pauseclaim_logic.c): a claim survives the other modules' clears, the bit is
   wanted while any claim holds, and the table is bounded and prunable. */
#include "pauseclaim_logic.h"
#include <stdlib.h>
#include "hosttest.h"

static PcTable t;

static int gone_odd(long long oid) { return oid & 1; }
static struct {
    long long oid;
    int bit, mask;
} s_seen[8];
static int s_n;
static void rec(long long oid, int bit, int mask, void *ctx) {
    (void)ctx;
    s_seen[s_n].oid = oid, s_seen[s_n].bit = bit, s_seen[s_n].mask = mask, s_n++;
}
/* an object id as the engine builds it: the area id in bits 32..47 over the running number */
#define OID(area, n) (((long long)(area) << 32) | (n))
#define S1A OID(0x2041, 5) /* slot 1, one island */
#define S1B OID(0x2081, 6) /* slot 1, another island */
#define S2A OID(0x2042, 5) /* slot 2 */
static int gone_slot_one(long long oid) { return PC_SLOT(oid) == 1; }

int main(void) {
    t.n = 0;
    /* energy and trees on one sawmill: the energy pass ending its claim leaves the trees' */
    CHECK(pc_claim(&t, 7, 11, PC_TREES, 1) == PC_CHANGED);
    CHECK(pc_claim(&t, 7, 11, PC_ENERGY, 1) == PC_CHANGED && pc_mask(&t, 7, 11) == (PC_TREES | PC_ENERGY));
    CHECK(pc_claim(&t, 7, 11, PC_ENERGY, 0) == PC_CHANGED && pc_mask(&t, 7, 11) == PC_TREES);
    CHECK(pc_claim(&t, 7, 11, PC_TREES, 1) == PC_UNCHANGED && pc_mask(&t, 7, 11) == PC_TREES); /* asserting again changes nothing */
    /* trees ending theirs while the influence holds: the bit stays wanted */
    CHECK(pc_claim(&t, 7, 11, PC_INFLUENCE, 1) == PC_CHANGED);
    CHECK(pc_claim(&t, 7, 11, PC_TREES, 0) == PC_CHANGED && pc_mask(&t, 7, 11) == PC_INFLUENCE);
    CHECK(pc_claim(&t, 7, 11, PC_INFLUENCE, 0) == PC_CHANGED && pc_mask(&t, 7, 11) == 0 && t.n == 0); /* none left: the bit may go */
    /* a drop without a claim is nothing; another building or bit is its own */
    CHECK(pc_claim(&t, 7, 11, PC_ENERGY, 0) == PC_UNCHANGED && t.n == 0);
    pc_claim(&t, 1, 11, PC_ENERGY, 1);
    pc_claim(&t, 1, 3, PC_TREES, 1);
    pc_claim(&t, 2, 11, PC_TREES, 1);
    CHECK(pc_mask(&t, 1, 11) == PC_ENERGY && pc_mask(&t, 1, 3) == PC_TREES && pc_mask(&t, 2, 11) == PC_TREES && pc_mask(&t, 3, 11) == 0);
    /* the table is bounded: a new claim past the end is refused, an existing one still changes */
    t.n = 0;
    for (long long i = 0; i < PC_MAX; i++) CHECK(pc_claim(&t, i * 2 + 2, 11, PC_ENERGY, 1) == PC_CHANGED);
    CHECK(pc_claim(&t, 9999, 11, PC_TREES, 1) == PC_FULL && pc_mask(&t, 9999, 11) == 0);
    CHECK(pc_claim(&t, 2, 11, PC_TREES, 1) == PC_CHANGED);
    CHECK(pc_claim(&t, 9999, 11, PC_TREES, 0) == PC_UNCHANGED);
    /* pruning drops what the engine no longer has */
    t.n = 0;
    pc_claim(&t, 1, 11, PC_ENERGY, 1), pc_claim(&t, 2, 11, PC_ENERGY, 1), pc_claim(&t, 3, 11, PC_TREES, 1);
    CHECK(pc_prune(&t, gone_odd) == 2 && t.n == 1 && pc_mask(&t, 2, 11) == PC_ENERGY);
    /* a game's end or a load's start empties the table: an old claim never keeps a reloaded building paused */
    t.n = 0;
    pc_claim(&t, S1A, 11, PC_INFLUENCE, 1), pc_claim(&t, S2A, 11, PC_ENERGY, 1);
    pc_reset(&t);
    CHECK(t.n == 0 && pc_mask(&t, S1A, 11) == 0 && pc_mask(&t, S2A, 11) == 0);
    /* an object id holds its area id in bits 32..47: the session slot is that area's low six bits, not the id's own */
    CHECK(PC_SLOT(S1A) == 1 && PC_SLOT(S1B) == 1 && PC_SLOT(S2A) == 2 && PC_SLOT(0x41LL) == 0 && PC_SLOT(0x81LL) == 0);
    /* a session's end drops only the ids of its slot (both islands of it) */
    pc_claim(&t, S1A, 11, PC_INFLUENCE, 1), pc_claim(&t, S1B, 11, PC_TREES, 1), pc_claim(&t, OID(0x2042, 7), 3, PC_ENERGY, 1);
    CHECK(pc_drop_slot(&t, 1) == 2 && t.n == 1 && pc_mask(&t, OID(0x2042, 7), 3) == PC_ENERGY && pc_mask(&t, S1A, 11) == 0);
    CHECK(pc_drop_slot(&t, 5) == 0 && t.n == 1);
    /* an id with the slot only in its low bits is another session's: slot 1 leaves it */
    pc_claim(&t, 0x41, 11, PC_TREES, 1);
    CHECK(pc_drop_slot(&t, 1) == 0 && pc_mask(&t, 0x41, 11) == PC_TREES);
    /* the ids repeat after a reload: the new session starts without the old one's claims */
    pc_claim(&t, S1A, 11, PC_INFLUENCE, 1);
    pc_drop_slot(&t, 1);
    CHECK(pc_claim(&t, S1A, 11, PC_ENERGY, 0) == PC_UNCHANGED && pc_mask(&t, S1A, 11) == 0);
    /* a module that stops or faults gives up its claims; another's stay and are told back for the engine's bit */
    {
        t.n = 0;
        s_n = 0;
        pc_claim(&t, 1, 11, PC_ENERGY, 1), pc_claim(&t, 1, 11, PC_INFLUENCE, 1), pc_claim(&t, 2, 11, PC_ENERGY, 1);
        pc_claim(&t, 3, 11, PC_TREES, 1);
        CHECK(pc_release_owner(&t, PC_ENERGY, rec, NULL) == 2 && s_n == 2 && t.n == 2);
        CHECK(pc_mask(&t, 1, 11) == PC_INFLUENCE && pc_mask(&t, 2, 11) == 0 && pc_mask(&t, 3, 11) == PC_TREES);
        for (int i = 0; i < s_n; i++) CHECK(s_seen[i].mask == (s_seen[i].oid == 1 ? PC_INFLUENCE : 0));
        CHECK(pc_release_owner(&t, PC_ENERGY, rec, NULL) == 0 && s_n == 2); /* nothing left of it */
    }
    /* a load with a saved pause bit: the table is empty, the energy pass does not adopt the bit, the influence claims it
       again, and the energy pass's later clear leaves the influence's pause */
    t.n = 0;
    {
        long long since = 0;
        int w = pc_orphan_wait_ms(1000); /* the wait: 2 s at the default period */
        CHECK(w == 2000 && pc_orphan_wait_ms(200) == 2000 && pc_orphan_wait_ms(0) == 2000 && pc_orphan_wait_ms(5000) == 10000);
        /* a bit nobody claims: marked at the first sight, kept for the wait, released at its end */
        CHECK(pc_view_action(&since, 10000, w, 1, 0, PC_ENERGY, 1, 0) == PC_VIEW_NONE && since == 10000);
        CHECK(pc_view_action(&since, 11000, w, 1, 0, PC_ENERGY, 0, 0) == PC_VIEW_NONE && since == 10000);
        CHECK(pc_view_action(&since, 11999, w, 1, 0, PC_ENERGY, 0, 0) == PC_VIEW_NONE);
        CHECK(pc_view_action(&since, 12000, w, 1, 0, PC_ENERGY, 0, 0) == PC_VIEW_RELEASE && since == 0);
        /* a low balance_period_ms must not shorten it: many passes inside the wait release nothing */
        since = 0;
        pc_view_action(&since, 50000, pc_orphan_wait_ms(200), 1, 0, PC_ENERGY, 1, 0);
        for (long long t2 = 50200; t2 < 52000; t2 += 200)
            CHECK(pc_view_action(&since, t2, pc_orphan_wait_ms(200), 1, 0, PC_ENERGY, 0, 0) == PC_VIEW_NONE);
        CHECK(pc_view_action(&since, 52000, pc_orphan_wait_ms(200), 1, 0, PC_ENERGY, 0, 0) == PC_VIEW_RELEASE);
        /* the influence claims it again in between: nothing is released, the mark ends */
        since = 0;
        pc_view_action(&since, 10000, w, 1, 0, PC_ENERGY, 1, 0);
        CHECK(pc_view_action(&since, 11000, w, 1, PC_INFLUENCE, PC_ENERGY, 0, 0) == PC_VIEW_NONE && since == 0);
        CHECK(pc_view_action(&since, 99000, w, 1, 0, PC_ENERGY, 0, 0) == PC_VIEW_NONE && since == 0); /* not fresh, not marked: not adopted */
        CHECK(pc_view_action(&since, 99000, w, 0, 0, PC_ENERGY, 1, 0) == PC_VIEW_NONE && since == 0); /* a clear bit */
        CHECK(pc_view_action(&since, 99000, w, 1, 0, PC_ENERGY, 1, 1) == PC_VIEW_REASSERT);         /* its own saved pause: claimed again */
        CHECK(pc_view_action(&since, 99000, w, 1, PC_ENERGY, PC_ENERGY, 0, 1) == PC_VIEW_NONE);
    }
    pc_claim(&t, 9, 11, PC_INFLUENCE, 1); /* influence asserts its saved hold */
    CHECK(pc_claim(&t, 9, 11, PC_ENERGY, 0) == PC_UNCHANGED && pc_mask(&t, 9, 11) == PC_INFLUENCE);
    /* the full table refuses a new claim, records nothing and writes nothing: never the old direct set of the bit */
    t.n = 0;
    for (long long i = 0; i < PC_MAX; i++) pc_claim(&t, i + 1, 11, PC_ENERGY, 1);
    CHECK(pc_claim(&t, 99999, 11, PC_TREES, 1) == PC_FULL && t.n == PC_MAX && pc_mask(&t, 99999, 11) == 0);
    CHECK(pc_write_for(PC_FULL, 0) == PC_WRITE_NONE && pc_write_for(PC_FULL, PC_ENERGY) == PC_WRITE_NONE);
    CHECK(pc_write_for(PC_CHANGED, PC_TREES) == PC_WRITE_ON && pc_write_for(PC_UNCHANGED, PC_TREES) == PC_WRITE_ON);
    CHECK(pc_write_for(PC_CHANGED, 0) == PC_WRITE_OFF && pc_write_for(PC_UNCHANGED, 0) == PC_WRITE_OFF);
    /* a claim is judged only in the session the thread works in (the prune's predicate on the engine side) */
    CHECK(pc_judged_here(S1A, 1) && pc_judged_here(S1B, 1) && !pc_judged_here(S2A, 1) && !pc_judged_here(S1A, -1));
    CHECK(!pc_judged_here(0x41LL, 1) && pc_judged_here(0x41LL, 0)); /* the low bits are no slot */
    /* the prune of one session leaves another's live claims */
    t.n = 0;
    pc_claim(&t, S1A, 11, PC_ENERGY, 1), pc_claim(&t, S2A, 11, PC_ENERGY, 1);
    CHECK(pc_prune(&t, gone_slot_one) == 1 && pc_mask(&t, S2A, 11) == PC_ENERGY);
    /* a stopped owner's bits are written on the simulation thread: pairs once, the area of each session to enter */
    {
        static PcPending p;
        int area_of[64];
        p.n = 0;
        CHECK(pc_pending_add(&p, S1A, 11) == 1 && pc_pending_add(&p, S1A, 11) == 0 && pc_pending_add(&p, S2A, 11) == 1);
        CHECK(pc_pending_add(&p, S1A, 3) == 1 && p.n == 3);
        pc_pending_areas(&p, area_of);
        CHECK(area_of[1] == 0x2041 && area_of[2] == 0x2042 && area_of[0] == 0 && area_of[3] == 0);
        p.n = PC_MAX;
        CHECK(pc_pending_add(&p, S2A, 5) == 0); /* full: refused, not overwritten */
        /* a session's end takes its waiting writes with it: a reloaded session's ids repeat */
        p.n = 0;
        pc_pending_add(&p, S1A, 11), pc_pending_add(&p, S2A, 11), pc_pending_add(&p, S1B, 3);
        CHECK(pc_pending_drop_slot(&p, 1) == 2 && p.n == 1 && p.oid[0] == S2A);
        CHECK(pc_pending_drop_slot(&p, 1) == 0 && p.n == 1);
    }
    /* the energy pause bit out of the ini: 0..11 as given, anything else the engine's 11 */
    CHECK(pc_energy_bit(0) == 0 && pc_energy_bit(7) == 7 && pc_energy_bit(11) == 11);
    CHECK(pc_energy_bit(-1) == 11 && pc_energy_bit(12) == 11 && pc_energy_bit(1000) == 11);
    HOSTTEST_END("pauseclaim_test");
}
