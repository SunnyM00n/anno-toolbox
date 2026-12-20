/* Host test of the account core (account_logic.c) with a second account kind that is no energy or eco balance: a heat
   account kept per session, its furnaces and radiators in the registry, a transfer between two sessions on a pair
   scope. It uses nothing but the core, which is the proof that another game's accounts plug in. build.cmd test. */
#include "account_logic.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "hosttest.h"

/* heat: a furnace gives, a radiator draws; each session has its own record (AC_SCOPE_SESSION) */
typedef struct {
    AcObj base;
    float give, draw;
} HeatObj;

typedef struct {
    AcScope scope;
    AcBook book;
    void *obj; /* HeatObj records: a void* so the slab's void** is the array's own type */
    int nobj, cap;
} HeatRec;

static const AcShortage HEAT_SHORT = {90, 20, 10, 80};

static AcSlab slab_of(HeatRec *h) { return (AcSlab){(void **)&h->obj, &h->nobj, &h->cap, sizeof(HeatObj)}; }

static HeatObj *put(HeatRec *h, long long oid, uint32_t owner, float give, float draw) {
    AcSlab s = slab_of(h);
    HeatObj *o = (HeatObj *)ac_obj(&s, oid, 1);
    o->base.owner = owner;
    o->base.seen = 1;
    o->give = give;
    o->draw = draw;
    return o;
}

static void sums(HeatRec *h) {
    ac_book_zero_sums(&h->book);
    for (int i = 0; i < h->nobj; i++) {
        HeatObj *o = &((HeatObj *)h->obj)[i];
        AcAccount *c = ac_account(&h->book, o->base.owner, 1);
        if (!c || !ac_obj_active(&o->base)) continue;
        c->produced += o->give;
        c->consumed += o->draw;
    }
}

static int keep_drawing(const void *rec) { return ((const HeatObj *)rec)->draw > 0 || ((const HeatObj *)rec)->give > 0; }

static void test_scope_and_registry(void) {
    CHECK(ac_scope_eq(ac_scope(AC_SCOPE_SESSION, 7, 0), ac_scope(AC_SCOPE_SESSION, 7, 0)));
    CHECK(!ac_scope_eq(ac_scope(AC_SCOPE_SESSION, 7, 0), ac_scope(AC_SCOPE_AREA, 7, 0)));
    CHECK(!ac_scope_eq(ac_scope(AC_SCOPE_PAIR, 1, 2), ac_scope(AC_SCOPE_PAIR, 2, 1)));
    HeatRec h;
    memset(&h, 0, sizeof(h));
    h.scope = ac_scope(AC_SCOPE_SESSION, 1, 0);
    HeatObj *f = put(&h, 10, 5, 30, 0);
    CHECK(f->base.fresh && f->base.productivity == -1 && f->base.oid == 10 && h.nobj == 1);
    CHECK(ac_obj(&(AcSlab){(void **)&h.obj, &h.nobj, &h.cap, sizeof(HeatObj)}, 10, 0) == f);
    CHECK(ac_obj(&(AcSlab){(void **)&h.obj, &h.nobj, &h.cap, sizeof(HeatObj)}, 11, 0) == NULL);
    for (int i = 0; i < 200; i++) put(&h, 100 + i, 5, 1, 1); /* growth past the first capacity */
    CHECK(h.nobj == 201 && h.cap >= 201);
    CHECK(ac_obj(&(AcSlab){(void **)&h.obj, &h.nobj, &h.cap, sizeof(HeatObj)}, 299, 0) != NULL);
    AcSlab s = slab_of(&h);
    ac_obj_begin(&s);
    CHECK(!((HeatObj *)h.obj)[0].base.seen);
    put(&h, 10, 5, 30, 0);
    put(&h, 100, 5, 0, 0); /* seen, but the rule refuses it */
    put(&h, 101, 5, 1, 1);
    CHECK(ac_obj_prune(&s, keep_drawing) == 1 && h.nobj == 2 && ac_obj(&s, 10, 0) && ac_obj(&s, 101, 0) && !ac_obj(&s, 100, 0));
    CHECK(!ac_obj_prune(&s, NULL)); /* both were seen: nothing goes */
    ac_obj_begin(&s);
    CHECK(ac_obj_prune(&s, NULL) == 1 && h.nobj == 0); /* nothing seen again: both go */
    /* a stride below the AcObj head would overrun every record: refused, nothing written or moved */
    AcSlab small = {(void **)&h.obj, &h.nobj, &h.cap, sizeof(AcObj) - 1};
    int before = h.nobj;
    CHECK(ac_obj(&small, 5, 1) == NULL && h.nobj == before && ac_obj_prune(&small, NULL) == 0);
    ac_obj_begin(&small);
    free(h.obj);
}

static void test_balance_supply(void) {
    CHECK(ac_shortage_factor(10, 0, &HEAT_SHORT) == 100 && ac_shortage_factor(90, 100, &HEAT_SHORT) == 100);
    CHECK(ac_shortage_factor(20, 100, &HEAT_SHORT) == 10 && ac_shortage_factor(0, 100, &HEAT_SHORT) == 10);
    CHECK(ac_shortage_factor(55, 100, &HEAT_SHORT) == 10 + 70 * 50 / 100);
    CHECK(ac_supply_pct(30, 60) == 50 && ac_supply_pct(5, 0) == 100);
    static const int edges[3] = {50, 100, 125};
    CHECK(ac_band(0, edges, 3) == 0 && ac_band(50, edges, 3) == 1 && ac_band(124.9, edges, 3) == 2 && ac_band(900, edges, 3) == 3);
    HeatRec h;
    memset(&h, 0, sizeof(h));
    h.scope = ac_scope(AC_SCOPE_SESSION, 1, 0);
    for (int i = 0; i < 4; i++) put(&h, 1 + i, 5, 0, 20);   /* four radiators of one owner draw 80 */
    HeatObj *f = put(&h, 9, 5, 40, 0);                      /* one furnace gives 40: 50 % */
    put(&h, 20, 6, 10, 0);                                  /* another owner's account is its own */
    sums(&h);
    AcAccount *c = ac_account(&h.book, 5, 0), *d = ac_account(&h.book, 6, 0);
    CHECK(c && d && c->produced == 40 && c->consumed == 80 && h.book.nacc == 2 && d->consumed == 0);
    CHECK(ac_warned(c, 110) && !ac_warned(d, 110) && ac_net(c) == 40);
    CHECK(ac_fill(80, 20) == 75 && ac_fill(40, 80) == 0 && ac_fill(0, 0) == 0 && ac_fill(50, 0) == 100); /* (net - draw) / net */
    int f1 = ac_shortage_factor(ac_net(c), c->consumed, &HEAT_SHORT); /* 50 %: t = 42, 10 + 70 * 42 / 100 */
    CHECK(f1 == 39);
    /* a cooldown: the drop shows only after 3 s of shortage, and ends with the shortage */
    CHECK(!ac_account_turn(c, f1, 1000, 3000) && c->factor == 100 && c->short_since == 1000);
    CHECK(!ac_account_turn(c, f1, 3999, 3000) && c->factor == 100);
    CHECK(ac_account_turn(c, f1, 4000, 3000) && c->factor == 39);
    f->base.off_by_us = 1; /* the furnace is shut: nothing is given */
    sums(&h);
    CHECK(c->produced == 0 && !ac_obj_active(&f->base));
    f->base.off_by_us = 0;
    sums(&h);
    CHECK(c->produced == 40 && ac_account_turn(c, 100, 5000, 3000) && c->factor == 100 && c->short_since == -1);
    CHECK(ac_account(&h.book, 99, 0) == NULL);
    for (uint32_t o = 100; o < 100 + AC_MAX_OWNERS; o++) ac_account(&h.book, o, 1);
    CHECK(h.book.nacc == AC_MAX_OWNERS && ac_account(&h.book, 5000, 1) == NULL);
    free(h.obj);
}

/* the transfer between two sessions: a link on the pair's record, never netted with production */
static void test_transfer(void) {
    HeatRec a, b;
    memset(&a, 0, sizeof(a));
    memset(&b, 0, sizeof(b));
    a.scope = ac_scope(AC_SCOPE_SESSION, 1, 0);
    b.scope = ac_scope(AC_SCOPE_SESSION, 2, 0);
    put(&a, 1, 5, 100, 20); /* a surplus of 80 */
    put(&b, 2, 5, 0, 30);
    sums(&a);
    sums(&b);
    CHECK(ac_link_set(&a.book, 5, 2, 50) && a.book.nlink == 1);
    ac_link_receive(&b.book, 2, &a.book); /* nothing carried yet */
    ac_link_step(&a.book, 0, &b.book);
    AcAccount *ca = ac_account(&a.book, 5, 0), *cb = ac_account(&b.book, 5, 0);
    CHECK(ca->sent == 40 && cb->received == 40 && ac_net(ca) == 60 && ac_net(cb) == 40 && cb->produced == 0);
    sums(&b); /* the target's own turn: its sums start again and the link's last amount comes back */
    CHECK(cb->received == 0);
    ac_link_receive(&b.book, 2, &a.book);
    CHECK(cb->received == 40);
    ac_link_receive(&a.book, 1, &a.book); /* a record never receives from itself */
    CHECK(ca->received == 0);
    ac_link_set(&a.book, 5, 2, 100); /* the source's turn alone changes the target by the difference */
    sums(&a);
    ac_link_step(&a.book, 0, &b.book);
    CHECK(ca->sent == 80 && cb->received == 80 && a.book.moved[0] == 80);
    CHECK(ac_link_set(&a.book, 5, 2, 0) && a.book.nlink == 0 && !ac_link_set(&a.book, 5, 2, 0));
    /* a link of no account sends nothing */
    ac_link_set(&b.book, 77, 1, 100);
    ac_link_step(&b.book, 0, &a.book);
    CHECK(b.book.moved[0] == 0);
    /* the pair scope names the two parties; (a, b) is not (b, a) */
    CHECK(!ac_scope_eq(ac_scope(AC_SCOPE_PAIR, 1, 2), ac_scope(AC_SCOPE_PAIR, 2, 1)));
    free(a.obj);
    free(b.obj);
}

static void test_range_and_sum(void) {
    static const int ranges[3][2] = {{100, 999}, {-100, 99}, {-999, -101}};
    CHECK(ac_range_index(5000, ranges, 3) == 0 && ac_range_index(100, ranges, 3) == 0 && ac_range_index(0, ranges, 3) == 1);
    CHECK(ac_range_index(-999, ranges, 3) == 2 && ac_range_index(-5000, ranges, 3) == 2);
    static const int gap[3][2] = {{50, 99}, {-10, 10}, {-99, -50}};
    CHECK(ac_range_index(30, gap, 3) == 1); /* between ranges: the middle state */
    CHECK(ac_range_index(5, ranges, 0) == 0 && ac_range_index(5, ranges, -1) == 0 && ac_range_index(5, NULL, 3) == 0); /* no states */
    CHECK(ac_range_has(200, 200, 999) && ac_range_has(999, 200, 999) && !ac_range_has(199, 200, 999) && !ac_range_has(5, 10, 3));
    CHECK(ac_normalized(0, -999, 999) == 0 && ac_normalized(-5000, -999, 999) == -100 && ac_normalized(5000, -999, 999) == 100);
    CHECK(ac_normalized(3, 4, 4) == 0);
    /* a session's value from two scopes: the sum against twice the span at a factor of 0.9 */
    double lo = -999 * 2 * 0.9, hi = 999 * 2 * 0.9;
    CHECK(fabs(ac_aggregate(-50, 2, -999, 999, 0.9, 999) - ((-50 - lo) * 200 / (hi - lo) - 100)) < 1e-9);
    CHECK(ac_aggregate(5000, 2, -999, 999, 0.9, 999) == ac_aggregate(999, 2, -999, 999, 0.9, 999));
    CHECK(ac_aggregate(-5000, 3, -999, 999, 1.0, 999) == ac_aggregate(-999, 3, -999, 999, 1.0, 999));
    CHECK(ac_aggregate(5, 0, -999, 999, 0.9, 999) == 0 && ac_aggregate(5, 2, 4, 4, 0.9, 999) == 0);
    const double buckets[3] = {-120.5, 100, 0};
    CHECK(ac_sum(buckets, 3) == -20.5 && ac_floor_clamp(-20.5, -999, 999) == -21 && ac_floor_clamp(5000, -999, 999) == 999);
    CHECK(ac_floor_clamp(-5000, -999, 999) == -999);
}

static void test_mods(void) {
    AcMods l;
    memset(&l, 0, sizeof(l));
    double bucket[4] = {0, 0, 100, 0};
    ac_mod_apply(&l, bucket, 4, 0);
    CHECK(bucket[2] == 100);
    CHECK(ac_mod_post(&l, 1, 2, -500, 0, 100) && ac_mod_post(&l, 2, 2, 0, 10, 0) && ac_mod_post(&l, 3, 3, 50, 0, 0));
    ac_mod_apply(&l, bucket, 4, 50); /* flat first, then the percent on that bucket's sum */
    CHECK(bucket[2] == -440 && bucket[3] == 50 && bucket[0] == 0);
    double again[4] = {0, 0, 100, 0};
    ac_mod_apply(&l, again, 4, 100); /* the timed one ended at 100 */
    CHECK(again[2] == 110 && ac_mod_expire(&l, 100) == 1 && l.n == 2);
    CHECK(ac_mod_withdraw(&l, 2) == 1 && ac_mod_withdraw(&l, 2) == 0 && l.n == 1);
    for (int i = 1; i < AC_MAX_MODS; i++) ac_mod_post(&l, 9, 0, 1, 0, 0);
    CHECK(l.n == AC_MAX_MODS && !ac_mod_post(&l, 9, 0, 1, 0, 0));
}

static void test_curves_and_composer(void) {
    const AcPoint c[3] = {{-100, 25}, {0, 100}, {100, 175}};
    CHECK(ac_curve(c, 3, -500) == 25 && ac_curve(c, 3, 500) == 175 && ac_curve(c, 3, 50) == 137.5 && ac_curve(NULL, 0, 3) == 100);
    CHECK(ac_approach(0, 10, 3) == 3 && ac_approach(9, 10, 3) == 10 && ac_approach(5, 0, 2) == 3 && ac_approach(1, 0, 2) == 0);
    float r10[1] = {10}, d0[1] = {0};
    CHECK(ac_overlap(10, NULL, NULL, 0, 35) == 100 && ac_overlap(10, r10, d0, 1, 35) == 35 && ac_overlap(0, r10, d0, 1, 35) == 100);
    /* the composer: the base as it stands, the others a percent of it; the step the buff list is keyed by */
    AcCompose k;
    ac_compose_init(&k);
    CHECK(k.pct == 100 && ac_step(k.pct, 5, -95, 75) == 0);
    ac_compose_base(&k, 56);
    ac_compose_mul(&k, 125);
    CHECK(k.pct == 70 && k.inputs == 2 && ac_step(k.pct, 5, -95, 75) == -30);
    ac_compose_init(&k);
    ac_compose_mul(&k, 137.5);
    CHECK(k.pct == 137.5 && ac_step(k.pct, 5, -95, 75) == 40);
    CHECK(ac_step(62, 5, -95, 75) == -40 && ac_step(5, 5, -95, 75) == -95 && ac_step(300, 5, -95, 75) == 75);
    CHECK(ac_step(1e300, 5, -95, 75) == 75 && ac_step(-1e300, 5, -95, 75) == -95);
    volatile double zero = 0;
    CHECK(ac_step(zero / zero, 5, -95, 75) == 0); /* not a number: no step */
    CHECK(ac_step(62, 0, -95, 75) == 0 && ac_step(300, -5, -95, 75) == 0); /* no unit: no step, no division by it */
    CHECK(ac_step(62, 10, -90, 70) == -40 && ac_step(300, 10, -90, 70) == 70);
}

int main(void) {
    test_scope_and_registry();
    test_balance_supply();
    test_transfer();
    test_range_and_sum();
    test_mods();
    test_curves_and_composer();
    HOSTTEST_END("account_test");
}
