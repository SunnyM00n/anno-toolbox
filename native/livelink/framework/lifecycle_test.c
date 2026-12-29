/* Host test of the module lifecycle's pure parts (lifecycle_logic.c): the transitions, the gate (open for everything
   with the switch off), the owned registrations' line, the start order with hard and soft dependencies, and the
   switch plan between two branches' module sets, and the script tables a state gets late. build.cmd test.
   Start at main. */
#include "lifecycle_logic.h"
#include <stdio.h>
#include <string.h>
#include "hosttest.h"

static void test_transitions(void) {
    CHECK(mlc_transition_ok(MLC_REGISTERED, MLC_CONFIGURED));
    CHECK(!mlc_transition_ok(MLC_REGISTERED, MLC_ACTIVE)); /* attached first */
    CHECK(mlc_transition_ok(MLC_CONFIGURED, MLC_ACTIVE));
    CHECK(mlc_transition_ok(MLC_CONFIGURED, MLC_STOPPED)); /* a load that failed */
    CHECK(mlc_transition_ok(MLC_ACTIVE, MLC_SUSPENDED));
    CHECK(mlc_transition_ok(MLC_SUSPENDED, MLC_ACTIVE));
    CHECK(mlc_transition_ok(MLC_ACTIVE, MLC_STOPPED));
    CHECK(mlc_transition_ok(MLC_STOPPED, MLC_ACTIVE));
    CHECK(!mlc_transition_ok(MLC_STOPPED, MLC_CONFIGURED)); /* attached once per process */
    CHECK(!mlc_transition_ok(MLC_STOPPED, MLC_SUSPENDED));
    CHECK(mlc_transition_ok(MLC_ACTIVE, MLC_FAULTED));
    CHECK(mlc_transition_ok(MLC_REGISTERED, MLC_FAULTED));
    CHECK(!mlc_transition_ok(MLC_FAULTED, MLC_ACTIVE)); /* faulted for the process */
    CHECK(!mlc_transition_ok(MLC_ACTIVE, MLC_ACTIVE));
    CHECK(!mlc_transition_ok(-1, MLC_ACTIVE));
    CHECK(!mlc_transition_ok(MLC_ACTIVE, MLC_STATE_COUNT));
    CHECK(0 == strcmp(mlc_state_name(MLC_ACTIVE), "active"));
    CHECK(0 == strcmp(mlc_state_name(MLC_FAULTED), "faulted"));
    CHECK(0 == strcmp(mlc_state_name(99), "?"));
}

/* with the switch off every call passes whatever the state, as before; on, only an active module's */
static void test_branch(void) {
    static const char *const starts[] = {"anno2070", "anno117", "anno1800", "anno2205", "", NULL};
    for (int s = 0; s < 5; s++) { /* a module of no branch, or of the base branch, installs in every start, as before the field */
        CHECK(mlc_branch_allows(NULL, starts[s]) && mlc_branch_allows("", starts[s]) && mlc_branch_allows("anno2070", starts[s]));
    }
    CHECK(mlc_branch_allows(NULL, NULL) && mlc_branch_allows("anno2070", NULL));
    CHECK(mlc_branch_allows("anno1800", "anno1800") && mlc_branch_allows("anno2205", "anno2205"));
    CHECK(!mlc_branch_allows("anno1800", "anno2070") && !mlc_branch_allows("anno1800", "anno117"));
    CHECK(!mlc_branch_allows("anno1800", "anno2205") && !mlc_branch_allows("anno2205", "anno1800"));
    CHECK(!mlc_branch_allows("anno1800", NULL) && !mlc_branch_allows("anno1800", "") && !mlc_branch_allows("anno1800", "Anno1800"));
}

static void test_gate(void) {
    for (int s = -1; s <= MLC_STATE_COUNT; s++)
        for (int m = -2; m <= 4; m++) CHECK(mlc_gate_open(0, m, 3, s));
    CHECK(mlc_gate_open(1, 0, 3, MLC_ACTIVE));
    for (int s = 0; s < MLC_STATE_COUNT; s++)
        if (s != MLC_ACTIVE) CHECK(!mlc_gate_open(1, 2, 3, s));
    CHECK(mlc_gate_open(1, -1, 3, MLC_STOPPED)); /* the framework's own registrations have no module */
    CHECK(mlc_gate_open(1, 3, 3, MLC_STOPPED));  /* an index past the registry: as unowned */
    /* the lock's gate: off open; on, a stopped or suspended module's locks close, a faulted one's stay to its dead flag */
    for (int s = -1; s <= MLC_STATE_COUNT; s++) CHECK(mlc_lock_open(0, 1, 3, s));
    CHECK(mlc_lock_open(1, 1, 3, MLC_ACTIVE) && mlc_lock_open(1, 1, 3, MLC_FAULTED));
    CHECK(!mlc_lock_open(1, 1, 3, MLC_SUSPENDED) && !mlc_lock_open(1, 1, 3, MLC_STOPPED));
    CHECK(!mlc_lock_open(1, 1, 3, MLC_REGISTERED) && !mlc_lock_open(1, 1, 3, MLC_CONFIGURED));
    CHECK(mlc_lock_open(1, -1, 3, MLC_STOPPED));
    CHECK(!mlc_gate_open(1, 1, 3, MLC_FAULTED)); /* the registrations' callers skip a faulted module */
}

/* the pause arbiter's owner follows its modules: released at a stop or a fault, claiming again only once no module that
   names it is stopped or faulted; a module with no owner touches nothing */
static void pause_owner(void) {
    const int owners[3] = {1, 1, 0}, none[3] = {0, 0, 0}; /* two modules share owner 1 (energy and eco), one has none */
    int st[3] = {MLC_ACTIVE, MLC_ACTIVE, MLC_ACTIVE};
    CHECK(mlc_owner_follow(1, MLC_STOPPED, owners, st, 3) == MLC_OWNER_RELEASE);
    CHECK(mlc_owner_follow(1, MLC_FAULTED, owners, st, 3) == MLC_OWNER_RELEASE);
    CHECK(mlc_owner_follow(1, MLC_ACTIVE, owners, st, 3) == MLC_OWNER_UP);
    CHECK(mlc_owner_follow(1, MLC_SUSPENDED, owners, st, 3) == MLC_OWNER_NONE);
    CHECK(mlc_owner_follow(1, MLC_CONFIGURED, owners, st, 3) == MLC_OWNER_NONE);
    st[1] = MLC_FAULTED; /* the sharing part is dead: the other one's start does not give the owner back */
    CHECK(mlc_owner_follow(1, MLC_ACTIVE, owners, st, 3) == MLC_OWNER_NONE);
    st[1] = MLC_STOPPED;
    CHECK(mlc_owner_follow(1, MLC_ACTIVE, owners, st, 3) == MLC_OWNER_NONE);
    st[1] = MLC_ACTIVE; /* it is up again: the owner may claim */
    CHECK(mlc_owner_follow(1, MLC_ACTIVE, owners, st, 3) == MLC_OWNER_UP);
    st[2] = MLC_FAULTED; /* a module that names no owner does not hold it back */
    CHECK(mlc_owner_follow(1, MLC_ACTIVE, owners, st, 3) == MLC_OWNER_UP);
    CHECK(mlc_owner_follow(0, MLC_FAULTED, none, st, 3) == MLC_OWNER_NONE && mlc_owner_follow(0, MLC_ACTIVE, none, st, 3) == MLC_OWNER_NONE);
    CHECK(mlc_owner_follow(2, MLC_STOPPED, owners, st, 3) == MLC_OWNER_RELEASE && mlc_owner_follow(2, MLC_ACTIVE, owners, st, 3) == MLC_OWNER_UP);
}

static void test_owned(void) {
    char out[96];
    int none[MLC_OWN_COUNT] = {0}, trees[MLC_OWN_COUNT] = {6, 0, 1, 0, 1, 1}, bus[MLC_OWN_COUNT] = {0, 2, 0, 1, 0, 12};
    CHECK(mlc_owned_text(none, out, sizeof(out)) == 7 && 0 == strcmp(out, "nothing"));
    mlc_owned_text(trees, out, sizeof(out));
    CHECK(0 == strcmp(out, "6 subscriptions, 1 island listener, the brush, 1 save chunk"));
    mlc_owned_text(bus, out, sizeof(out));
    CHECK(0 == strcmp(out, "2 engine events, 1 scene-reload listener, 12 save chunks"));
    char small[8];
    CHECK(mlc_owned_text(trees, small, sizeof(small)) == 7 && 0 == strcmp(small, "6 subsc")); /* cut, ended */
    CHECK(mlc_owned_text(trees, small, 0) == 0);
}

/* a set shaped like today's: the meta provider and its world parts (hard), the Ark and diplomacy (a soft circle) */
static const char *const k_meta[] = {"metaprovider", 0};
static const char *const k_ark_uses[] = {"diplomacy", 0};
static const char *const k_dip_uses[] = {"ark", 0};
static const char *const k_balance[] = {"balance", 0};
static const char *const k_unknown[] = {"nosuchmodule", 0};
static const char *const k_uses_unknown[] = {"nosuchmodule", "balance", 0};

static const MlcNode k_nodes[] = {
    {"worldevents", k_meta, 0},     /* 0: registered before its provider */
    {"ark", k_meta, k_ark_uses},    /* 1 */
    {"diplomacy", 0, k_dip_uses},   /* 2 */
    {"metaprovider", 0, 0},         /* 3 */
    {"energy", k_balance, 0},  /* 4 */
    {"balance", 0, 0},              /* 5 */
    {"trees", 0, k_uses_unknown},   /* 6: an unknown soft key is ignored */
};
#define N_NODES ((int)(sizeof(k_nodes) / sizeof(k_nodes[0])))

static int position(const int *order, int n, int node) {
    for (int i = 0; i < n; i++)
        if (order[i] == node) return i;
    return -1;
}

static void test_order(void) {
    int order[MLC_MAX], bad;
    int n = mlc_start_order(k_nodes, N_NODES, order, &bad);
    CHECK(n == N_NODES);
    CHECK(position(order, n, 3) < position(order, n, 0)); /* the provider before its world part */
    CHECK(position(order, n, 3) < position(order, n, 1));
    CHECK(position(order, n, 5) < position(order, n, 4)); /* the balance core before its kind */
    CHECK(position(order, n, 5) < position(order, n, 6)); /* a soft edge honoured where it can be */
    CHECK(position(order, n, 1) >= 0 && position(order, n, 2) >= 0); /* the soft circle is cut, both placed */
    CHECK(order[0] == 3); /* the first ready node whose soft edges are met (diplomacy, before it, waits on the Ark) */
    CHECK(order[n - 2] == 1 && order[n - 1] == 2); /* the soft circle is cut at the first of the two, the Ark */

    int again[MLC_MAX];
    CHECK(mlc_start_order(k_nodes, N_NODES, again, &bad) == n);
    for (int i = 0; i < n; i++) CHECK(again[i] == order[i]); /* the same on every call: every peer computes it alike */

    static const char *const k_a[] = {"b", 0};
    static const char *const k_b[] = {"a", 0};
    const MlcNode circle[] = {{"a", k_a, 0}, {"b", k_b, 0}, {"c", 0, 0}};
    CHECK(mlc_start_order(circle, 3, order, &bad) == MLC_ORDER_CIRCLE);
    CHECK(bad == 0 || bad == 1);

    const MlcNode unknown[] = {{"x", 0, 0}, {"y", k_unknown, 0}};
    CHECK(mlc_start_order(unknown, 2, order, &bad) == MLC_ORDER_UNKNOWN);
    CHECK(bad == 1);
    CHECK(mlc_start_order(k_nodes, MLC_MAX + 1, order, &bad) == MLC_ORDER_TOO_MANY);
    CHECK(mlc_start_order(k_nodes, 0, order, &bad) == 0);
}

static int count_kind(const MlcStep *s, int n, int kind) {
    int c = 0;
    for (int i = 0; i < n; i++) c += s[i].kind == kind;
    return c;
}

static int step_at(const MlcStep *s, int n, int kind, int module) {
    for (int i = 0; i < n; i++)
        if (s[i].kind == kind && s[i].module == module) return i;
    return -1;
}

static void test_switch(void) {
    MlcStep steps[64];
    const char *why;
    /* from one branch (all active) to a branch with the balance core and its kind only */
    unsigned char active[N_NODES] = {1, 1, 1, 1, 1, 1, 1}, wanted[N_NODES] = {0, 0, 0, 0, 1, 1, 0};
    unsigned char attached[N_NODES] = {1, 1, 1, 1, 1, 1, 1}, faulted[N_NODES] = {0};
    MlcSwitchFacts f = {active, wanted, attached, faulted, 0};
    int n = mlc_switch_plan(k_nodes, N_NODES, &f, steps, 64, &why);
    CHECK(n == N_NODES * 2 + 4 && !why); /* every module stopped and dropped, two loaded and started */
    CHECK(count_kind(steps, n, MLC_STEP_STOP) == N_NODES);
    CHECK(step_at(steps, n, MLC_STEP_STOP, 4) < step_at(steps, n, MLC_STEP_STOP, 5)); /* the kind stops before its core */
    CHECK(step_at(steps, n, MLC_STEP_STOP, 0) < step_at(steps, n, MLC_STEP_STOP, 3));
    CHECK(step_at(steps, n, MLC_STEP_DROP, 0) > step_at(steps, n, MLC_STEP_STOP, 5)); /* every stop before any drop */
    CHECK(step_at(steps, n, MLC_STEP_START, 5) < step_at(steps, n, MLC_STEP_LOAD, 4)); /* the core up before its kind */
    CHECK(step_at(steps, n, MLC_STEP_LOAD, 5) < step_at(steps, n, MLC_STEP_START, 5));
    CHECK(count_kind(steps, n, MLC_STEP_ATTACH) == 0);

    /* a wanted kind whose core is not wanted is skipped, and so is a module whose core faulted */
    unsigned char none[N_NODES] = {0}, kind_only[N_NODES] = {0, 0, 0, 0, 1, 0, 0};
    MlcSwitchFacts g = {none, kind_only, attached, faulted, 0};
    n = mlc_switch_plan(k_nodes, N_NODES, &g, steps, 64, &why);
    CHECK(n == 1 && steps[0].kind == MLC_STEP_SKIP && steps[0].module == 4);
    unsigned char all[N_NODES] = {1, 1, 1, 1, 1, 1, 1}, provider_dead[N_NODES] = {0, 0, 0, 1, 0, 0, 0};
    MlcSwitchFacts h = {none, all, attached, provider_dead, 0};
    n = mlc_switch_plan(k_nodes, N_NODES, &h, steps, 64, &why);
    CHECK(step_at(steps, n, MLC_STEP_SKIP, 3) >= 0);
    CHECK(step_at(steps, n, MLC_STEP_SKIP, 0) >= 0 && step_at(steps, n, MLC_STEP_SKIP, 1) >= 0);
    CHECK(step_at(steps, n, MLC_STEP_START, 2) >= 0); /* diplomacy only uses the Ark: it starts */
    /* leaving a branch in which the provider faulted: the others stop and drop, the faulted one keeps its state */
    MlcSwitchFacts left = {all, none, attached, provider_dead, 0};
    n = mlc_switch_plan(k_nodes, N_NODES, &left, steps, 64, &why);
    CHECK(n == 2 * (N_NODES - 1) && step_at(steps, n, MLC_STEP_STOP, 3) < 0 && step_at(steps, n, MLC_STEP_DROP, 3) < 0);

    /* a module not attached in this start: refused without late attach (D1 (c)), attached first with it (D1 (b)) */
    unsigned char half[N_NODES] = {1, 1, 1, 1, 0, 1, 1};
    MlcSwitchFacts late = {none, wanted, half, faulted, 0};
    CHECK(mlc_switch_plan(k_nodes, N_NODES, &late, steps, 64, &why) == -1 && why);
    late.late_attach = 1;
    n = mlc_switch_plan(k_nodes, N_NODES, &late, steps, 64, &why);
    CHECK(n == 5 && step_at(steps, n, MLC_STEP_ATTACH, 4) < step_at(steps, n, MLC_STEP_LOAD, 4));

    /* a table too small, and a circle, give the restart */
    CHECK(mlc_switch_plan(k_nodes, N_NODES, &f, steps, 3, &why) == -1 && why);
    static const char *const k_a[] = {"b", 0};
    static const char *const k_b[] = {"a", 0};
    const MlcNode circle[] = {{"a", k_a, 0}, {"b", k_b, 0}};
    unsigned char two[2] = {1, 1}, zero[2] = {0, 0};
    MlcSwitchFacts c = {two, two, two, zero, 0};
    CHECK(mlc_switch_plan(circle, 2, &c, steps, 64, &why) == -1 && why);
}

/* the bring-up: with the switch off the registration order whatever the graph, on the start order */
static void test_bring_up_order(void) {
    int order[MLC_MAX], start[MLC_MAX], bad;
    unsigned char refused[MLC_MAX];
    CHECK(mlc_bring_up_order(0, k_nodes, N_NODES, order, refused) == N_NODES);
    for (int i = 0; i < N_NODES; i++) CHECK(order[i] == i && refused[i] == MLC_REFUSED_NONE);
    CHECK(mlc_bring_up_order(1, k_nodes, N_NODES, order, refused) == N_NODES);
    CHECK(mlc_start_order(k_nodes, N_NODES, start, &bad) == N_NODES);
    for (int i = 0; i < N_NODES; i++) CHECK(order[i] == start[i] && refused[i] == MLC_REFUSED_NONE);

    /* a needs circle (a, b), one that needs a node of it (c), an unknown key (d): placed first the rest, then those */
    static const char *const k_a[] = {"b", 0};
    static const char *const k_b[] = {"a", 0};
    static const char *const k_c[] = {"a", 0};
    const MlcNode graph[] = {{"a", k_a, 0}, {"b", k_b, 0}, {"x", 0, 0}, {"c", k_c, 0}, {"d", k_unknown, 0}, {"y", 0, 0}};
    CHECK(mlc_bring_up_order(0, graph, 6, order, refused) == 6 && order[3] == 3); /* off: nothing refused */
    CHECK(mlc_bring_up_order(1, graph, 6, order, refused) == 2);
    CHECK(order[0] == 2 && order[1] == 5 && order[2] == 0 && order[3] == 1 && order[4] == 3 && order[5] == 4);
    CHECK(refused[0] == MLC_REFUSED_CIRCLE && refused[1] == MLC_REFUSED_CIRCLE && refused[3] == MLC_REFUSED_CIRCLE);
    CHECK(refused[4] == MLC_REFUSED_UNKNOWN && refused[2] == MLC_REFUSED_NONE && refused[5] == MLC_REFUSED_NONE);
    CHECK(mlc_bring_up_order(1, graph, MLC_MAX + 1, order, refused) == 0);
}

/* the UI-start modules go first with what they need or use; the rest keeps its order */
static void test_hoist(void) {
    static const char *const k_uses_s[] = {"s", 0};
    static const char *const k_needs_s[] = {"s", 0};
    static const unsigned char k_names[6] = {0, 0, 0, 1, 0, 0}; /* "ui" */
    const MlcNode g[] = {{"slow", 0, 0}, {"s", 0, 0}, {"mid", 0, 0}, {"ui", 0, k_uses_s}, {"user", k_needs_s, 0}, {"late", 0, 0}};
    int order[MLC_MAX] = {0, 1, 2, 3, 4, 5};
    CHECK(mlc_hoist(g, 6, order, 6, k_names) == 2); /* ui and its used s moved before slow and mid */
    CHECK(order[0] == 1 && order[1] == 3 && order[2] == 0 && order[3] == 2 && order[4] == 4 && order[5] == 5);
    CHECK(mlc_hoist(g, 6, order, 6, k_names) == 0); /* already first: nothing moves */
    int part[MLC_MAX] = {0, 1, 2, 3, 4, 5}; /* only the first count entries are placed; the rest stays */
    CHECK(mlc_hoist(g, 6, part, 4, k_names) == 2 && part[0] == 1 && part[1] == 3 && part[4] == 4 && part[5] == 5);
    CHECK(mlc_hoist(g, MLC_MAX + 1, order, 6, k_names) == 0 && mlc_hoist(g, 6, order, 6, NULL) == 0);
    static const unsigned char none[6] = {0};
    CHECK(mlc_hoist(g, 6, order, 6, none) == 0); /* nothing flagged: nothing moves */
}

/* the soft edge the start order cuts: the Ark starts before diplomacy, which it uses */
static void test_cuts(void) {
    int order[MLC_MAX], bad;
    MlcEdge cuts[4];
    int n = mlc_start_order(k_nodes, N_NODES, order, &bad);
    CHECK(mlc_order_cuts(k_nodes, N_NODES, order, n, cuts, 4) == 1);
    CHECK(cuts[0].user == 1 && cuts[0].used == 2);
    CHECK(mlc_order_cuts(k_nodes, N_NODES, order, n, cuts, 0) == 1); /* counted beyond the table */
    static const char *const k_a[] = {"b", 0};
    const MlcNode chain[] = {{"b", 0, 0}, {"a", 0, k_a}};
    int straight[2] = {0, 1};
    CHECK(mlc_order_cuts(chain, 2, straight, 2, cuts, 4) == 0); /* a use started before its user: no cut */
}

/* A fake core for the steps: states as the core keeps them (transitions checked), each step's answer and calls. */
enum { F_ATTACH, F_LOAD, F_START, F_STOP, F_DROP, F_STEPS };
typedef struct {
    int state[4], steps[4], subscribed[4], taken[4]; /* taken: slots another hook holds */
    int answer[4][F_STEPS]; /* MLC_DONE unless a test sets another */
    int calls[4][F_STEPS];
    int notes;
} FakeCore;

static int f_state(void *c, int m) { return ((FakeCore *)c)->state[m]; }
static int f_set(void *c, int m, int to) {
    FakeCore *f = (FakeCore *)c;
    if (!mlc_transition_ok(f->state[m], to)) return 0;
    f->state[m] = to;
    return 1;
}
static int f_steps(void *c, int m) { return ((FakeCore *)c)->steps[m]; }
static int f_step(FakeCore *f, int m, int k) {
    f->calls[m][k]++;
    return f->answer[m][k];
}
static int f_attach(void *c, int m) { return f_step((FakeCore *)c, m, F_ATTACH); }
static int f_load(void *c, int m) { return f_step((FakeCore *)c, m, F_LOAD); }
static int f_start(void *c, int m) { return f_step((FakeCore *)c, m, F_START); }
static int f_stop(void *c, int m) { return f_step((FakeCore *)c, m, F_STOP); }
static int f_drop(void *c, int m) { return f_step((FakeCore *)c, m, F_DROP); }
static int f_subscribed(void *c, int m, int on) {
    FakeCore *f = (FakeCore *)c;
    f->subscribed[m] = on;
    return on ? 0 : f->taken[m];
}
static void f_note(void *c, const MlcStep *s, const char *why) {
    (void)s, (void)why;
    ((FakeCore *)c)->notes++;
}

static void fake_init(FakeCore *f, MlcOps *o) {
    memset(f, 0, sizeof(*f));
    for (int m = 0; m < 4; m++) {
        f->steps[m] = 1;
        for (int k = 0; k < F_STEPS; k++) f->answer[m][k] = MLC_DONE;
    }
    MlcOps ops = {f, f_state, f_set, f_steps, f_attach, f_load, f_start, f_stop, f_drop, f_subscribed};
    *o = ops;
}

/* 0: the provider; 1 needs it; 2 a module of today's install (no steps); 3 a spare */
static const char *const k_needs_provider[] = {"provider", 0};
static const MlcNode k_four[] = {{"provider", 0, 0}, {"kind", k_needs_provider, 0}, {"old", 0, 0}, {"spare", 0, 0}};

/* one module through every transition: attached once, loaded and started, stopped and dropped, loaded and started
   again; its subscriptions given back only while it is active */
static void test_steps_cycle(void) {
    FakeCore f;
    MlcOps o;
    fake_init(&f, &o);
    CHECK(!mlc_attach(&o, 0) && f.state[0] == MLC_CONFIGURED && f.calls[0][F_ATTACH] == 1 && !f.subscribed[0]);
    CHECK(mlc_attach(&o, 0) && f.calls[0][F_ATTACH] == 1); /* once per process */
    CHECK(mlc_stop(&o, 0) && mlc_drop(&o, 0));          /* nothing to stop or drop before its start */
    CHECK(!mlc_load(&o, 0) && f.state[0] == MLC_CONFIGURED && f.calls[0][F_LOAD] == 1);
    CHECK(!mlc_start(&o, k_four, 4, 0) && f.state[0] == MLC_ACTIVE && f.subscribed[0] && f.calls[0][F_START] == 1);
    CHECK(mlc_load(&o, 0) && mlc_start(&o, k_four, 4, 0)); /* active: neither again */
    CHECK(!mlc_stop(&o, 0) && f.state[0] == MLC_STOPPED && !f.subscribed[0] && f.calls[0][F_STOP] == 1);
    CHECK(!mlc_drop(&o, 0) && f.calls[0][F_DROP] == 1);
    CHECK(!mlc_load(&o, 0) && !mlc_start(&o, k_four, 4, 0) && f.state[0] == MLC_ACTIVE && f.subscribed[0]);
    CHECK(f.calls[0][F_LOAD] == 2 && f.calls[0][F_START] == 2 && f.calls[0][F_ATTACH] == 1);
    /* suspended (the run-time switch) can be stopped too */
    CHECK(f_set(&f, 0, MLC_SUSPENDED) && !mlc_stop(&o, 0) && f.state[0] == MLC_STOPPED);
}

static void test_steps_refusals(void) {
    FakeCore f;
    MlcOps o;
    fake_init(&f, &o);
    /* a module that needs another starts only once that one is active */
    CHECK(!mlc_attach(&o, 1) && !mlc_load(&o, 1));
    CHECK(mlc_start(&o, k_four, 4, 1) && f.state[1] == MLC_CONFIGURED && !f.subscribed[1]);
    CHECK(!mlc_attach(&o, 0) && !mlc_load(&o, 0) && !mlc_start(&o, k_four, 4, 0));
    CHECK(!mlc_start(&o, k_four, 4, 1) && f.state[1] == MLC_ACTIVE);
    /* with the switch off the bring-up asks no needs (no nodes): it starts before its provider, as before */
    FakeCore g;
    MlcOps p;
    fake_init(&g, &p);
    CHECK(!mlc_attach(&p, 1) && !mlc_load(&p, 1) && !mlc_start(&p, NULL, 4, 1) && g.state[1] == MLC_ACTIVE);
    CHECK(g.subscribed[1] && g.state[0] == MLC_REGISTERED);
    /* today's install: active for the process, never stopped */
    f.steps[2] = 0;
    CHECK(!mlc_attach(&o, 2) && !mlc_load(&o, 2) && !mlc_start(&o, k_four, 4, 2));
    CHECK(mlc_stop(&o, 2) && f.state[2] == MLC_ACTIVE && f.subscribed[2] && f.calls[2][F_STOP] == 0);
    /* a load with nothing to run on drops what it read and leaves the module stopped */
    f.answer[3][F_LOAD] = MLC_NOTHING;
    CHECK(!mlc_attach(&o, 3) && mlc_load(&o, 3) && f.state[3] == MLC_STOPPED && f.calls[3][F_DROP] == 1);
    CHECK(!f.subscribed[3]);
}

/* a table slot another hook holds cannot be withdrawn: the stop is refused and the module stays as it was */
static void test_stop_with_a_slot_taken(void) {
    FakeCore f;
    MlcOps o;
    fake_init(&f, &o);
    CHECK(!mlc_attach(&o, 0) && !mlc_load(&o, 0) && !mlc_start(&o, k_four, 4, 0));
    f.taken[0] = 1;
    CHECK(mlc_stop(&o, 0) && f.state[0] == MLC_ACTIVE && f.subscribed[0] && f.calls[0][F_STOP] == 0);
    f.taken[0] = 0;
    CHECK(!mlc_stop(&o, 0) && f.state[0] == MLC_STOPPED && !f.subscribed[0]);
}

/* a fault in any step makes the module faulted for the process: no later step runs it */
static void test_steps_faults(void) {
    static const int kinds[] = {F_ATTACH, F_LOAD, F_START, F_STOP, F_DROP};
    for (int t = 0; t < 5; t++) {
        FakeCore f;
        MlcOps o;
        fake_init(&f, &o);
        f.answer[0][kinds[t]] = MLC_FAULT;
        const char *why = mlc_attach(&o, 0);
        if (!why) why = mlc_load(&o, 0);
        if (!why) why = mlc_start(&o, k_four, 4, 0);
        if (!why) why = mlc_stop(&o, 0);
        if (!why) why = mlc_drop(&o, 0);
        CHECK(why && f.state[0] == MLC_FAULTED && !f.subscribed[0]);
        CHECK(mlc_load(&o, 0) && mlc_start(&o, k_four, 4, 0) && mlc_stop(&o, 0) && f.state[0] == MLC_FAULTED);
    }
}

/* a switch plan run: every module stopped and dropped, then loaded and started again; a failed load leaves its start
   out and the module stopped, the others come up */
static void test_run_plan(void) {
    FakeCore f;
    MlcOps o;
    MlcStep steps[32];
    const char *why;
    fake_init(&f, &o);
    for (int m = 0; m < 4; m++) CHECK(!mlc_attach(&o, m) && !mlc_load(&o, m));
    for (int m = 0; m < 4; m++) CHECK(!mlc_start(&o, k_four, 4, m));
    unsigned char all[4] = {1, 1, 1, 1}, zero[4] = {0, 0, 0, 0};
    MlcSwitchFacts facts = {all, all, all, zero, 0};
    int n = mlc_switch_plan(k_four, 4, &facts, steps, 32, &why);
    CHECK(n == 16 && !why);
    f.answer[3][F_LOAD] = MLC_NOTHING;
    CHECK(mlc_run_plan(&o, k_four, 4, steps, n, f_note) == 2 && f.notes == 2); /* the load, then its start left out */
    CHECK(f.state[0] == MLC_ACTIVE && f.state[1] == MLC_ACTIVE && f.state[2] == MLC_ACTIVE);
    CHECK(f.state[3] == MLC_STOPPED && f.calls[3][F_START] == 1 && f.calls[3][F_DROP] == 2);
    CHECK(f.calls[1][F_STOP] == 1 && f.calls[1][F_LOAD] == 2 && f.calls[1][F_START] == 2);
    /* a plan naming no module and one of today's install: refused steps, counted */
    MlcStep stray[2] = {{MLC_STEP_STOP, 9}, {MLC_STEP_SKIP, 0}};
    CHECK(mlc_run_plan(&o, k_four, 4, stray, 2, 0) == 2);
}

/* the late table add: only an announced, active table the state lacks; never with the switch off, without a state,
   in a session or without the script lock; a stopped module's table stays in the state and is not added again */
static void test_late_tables(void) {
    MlcScriptTable t[5] = {
        {1, 1, 0}, /* started after the state was made: added */
        {1, 1, 1}, /* started again after a stop: its table is still there */
        {1, 0, 0}, /* announced, then stopped before the add */
        {0, 1, 0}, /* active, not announced: its install may still be binding */
        {1, 1, 0}, /* a second late one */
    };
    MlcLateFacts on = {1, 1, 0, 1};
    unsigned char add[5];
    int count = -1;
    const char *why = "x";
    CHECK(mlc_late_tables(&on, t, 5, add, &count, &why) == MLC_LATE_ADD && count == 2 && !why);
    CHECK(add[0] && !add[1] && !add[2] && !add[3] && add[4]);
    MlcLateFacts off = on, none = on, session = on, unlocked = on;
    off.enabled = 0, none.has_state = 0, session.session = 1, unlocked.lock = 0;
    CHECK(mlc_late_tables(&off, t, 5, add, &count, &why) == MLC_LATE_NONE && count == 0 && !why && !add[0]);
    CHECK(mlc_late_tables(&none, t, 5, add, &count, &why) == MLC_LATE_NONE && count == 0 && !add[4]);
    CHECK(mlc_late_tables(&session, t, 5, add, &count, &why) == MLC_LATE_WAIT && count == 2 && why && !add[0]);
    CHECK(strstr(why, "title") != NULL);
    CHECK(mlc_late_tables(&unlocked, t, 5, add, &count, &why) == MLC_LATE_WAIT && count == 2 && !add[4]);
    CHECK(strstr(why, "lock") != NULL);
    t[0].present = t[4].present = 1; /* added: nothing waits any more, in a session neither */
    CHECK(mlc_late_tables(&session, t, 5, add, &count, &why) == MLC_LATE_NONE && count == 0 && !why);
    CHECK(mlc_late_tables(&on, t, 0, add, &count, &why) == MLC_LATE_NONE);
}

/* the creation: off, every active module's table as before; on, a module active but not yet announced (in its start,
   its functions not bound) waits for the late add, which then adds it whole */
/* the late hand-over by a UI frame: a state the engine made before the library is taken once, whatever the calls did */
static void test_takeover(void) {
    CHECK(mlc_takeover(0, 1, 0) == 1);                       /* up first, no call handed it over: the frame takes it */
    CHECK(mlc_takeover(0, 1, 1) == 0 && mlc_takeover(1, 1, 0) == 0); /* a call took it, or the tables are in */
    CHECK(mlc_takeover(0, 0, 0) == 0);                       /* no state yet: its creation adds the tables */
}

/* the frame's environment, faked: the lock counts, the state is a fixed pointer, the registration can fault */
static int f_poisoned, f_have, f_claimed, f_locks, f_unlocks, f_reg_ok, f_regs, f_has_state;
static int fk_poisoned(void) { return f_poisoned; }
static void fk_lock(void) { f_locks++; }
static void fk_unlock(void) { f_unlocks++; }
static void *fk_state(void) { return f_has_state ? (void *)&f_has_state : NULL; }
static int fk_have(void) { return f_have; }
static int fk_claim(void) { return f_claimed ? 0 : (f_claimed = 1); }
static void fk_release(void) { f_claimed = 0; }
static int fk_register(void *L) {
    (void)L;
    f_regs++;
    if (f_reg_ok) f_have = 1;
    return f_reg_ok;
}

static void fk_reset(void) { f_poisoned = f_have = f_claimed = f_locks = f_unlocks = f_regs = 0, f_reg_ok = f_has_state = 1; }

static void test_takeover_run(void) {
    MlcTakeEnv e = {fk_poisoned, 1, fk_lock, fk_unlock, fk_state, fk_have, fk_claim, fk_release, fk_register};
    int tries = 0;
    fk_reset(); /* the claim: registered once under the lock, the lock given back */
    CHECK(mlc_takeover_run(&e, &tries) == MLC_TAKE_DONE && f_regs == 1 && f_locks == 1 && f_unlocks == 1 && f_claimed);
    CHECK(mlc_takeover_run(&e, &tries) == MLC_TAKE_IDLE && f_regs == 1); /* the tables are in: nothing again */
    fk_reset(), f_poisoned = 1; /* a poisoned runner: no lock taken, nothing registered */
    CHECK(mlc_takeover_run(&e, &tries) == MLC_TAKE_POISONED && f_regs == 0 && f_locks == 0 && !f_claimed);
    fk_reset(), e.locks_ok = 0; /* unresolved lock targets: never registered without the lock */
    CHECK(mlc_takeover_run(&e, &tries) == MLC_TAKE_NOLOCK && f_regs == 0 && f_locks == 0);
    e.locks_ok = 1;
    fk_reset(), f_has_state = 0; /* no state under the lock: the claim is not taken */
    CHECK(mlc_takeover_run(&e, &tries) == MLC_TAKE_IDLE && f_regs == 0 && !f_claimed && f_locks == 1 && f_unlocks == 1);
    fk_reset(), f_reg_ok = 0, tries = 0; /* a fault gives the claim back: the next frame retries, three times in all */
    CHECK(mlc_takeover_run(&e, &tries) == MLC_TAKE_FAULT && !f_claimed && f_unlocks == 1);
    CHECK(mlc_takeover_run(&e, &tries) == MLC_TAKE_FAULT && f_regs == 2);
    CHECK(mlc_takeover_run(&e, &tries) == MLC_TAKE_GAVE_UP && f_regs == 3 && f_claimed);
    CHECK(mlc_takeover_run(&e, &tries) == MLC_TAKE_IDLE && f_regs == 3); /* the claim stays: no fourth try */
    f_reg_ok = 1;
    fk_reset(), tries = 0, f_claimed = 1; /* a call path took the claim first: the frame leaves it */
    CHECK(mlc_takeover_run(&e, &tries) == MLC_TAKE_IDLE && f_regs == 0 && f_unlocks == 1);
}

static void test_creation_tables(void) {
    MlcScriptTable starting = {0, 1, 0}, started = {1, 1, 0}, off = {1, 0, 0};
    CHECK(mlc_creation_takes(0, 0, &starting) && mlc_creation_takes(0, 0, &started) && !mlc_creation_takes(0, 0, &off));
    CHECK(!mlc_creation_takes(1, 0, &starting) && mlc_creation_takes(1, 0, &started) && !mlc_creation_takes(1, 0, &off));
    CHECK(mlc_creation_takes(1, 1, &off) && mlc_creation_takes(0, 1, &off)); /* HelperLibrary, HelperLink */
    MlcLateFacts title = {1, 1, 0, 1};
    unsigned char add[1];
    int count;
    const char *why;
    CHECK(mlc_late_tables(&title, &started, 1, add, &count, &why) == MLC_LATE_ADD && add[0]);
}

/* a profile switch's cycle of the meta provider: it and the world part and the Ark that need it, nothing else */
static void test_cycle_plan(void) {
    MlcStep steps[64];
    const char *why;
    unsigned char all[N_NODES] = {1, 1, 1, 1, 1, 1, 1}, no_ark[N_NODES] = {1, 0, 1, 1, 1, 1, 1}, none[N_NODES] = {0};
    int n = mlc_cycle_plan(k_nodes, N_NODES, 3, all, steps, 64, &why);
    CHECK(n == 12 && !why); /* three modules, four steps each */
    CHECK(step_at(steps, n, MLC_STEP_STOP, 2) < 0 && step_at(steps, n, MLC_STEP_STOP, 5) < 0); /* the others run on */
    CHECK(step_at(steps, n, MLC_STEP_STOP, 0) < step_at(steps, n, MLC_STEP_STOP, 3)); /* the world part before its provider */
    CHECK(step_at(steps, n, MLC_STEP_STOP, 1) < step_at(steps, n, MLC_STEP_STOP, 3));
    CHECK(step_at(steps, n, MLC_STEP_DROP, 3) > step_at(steps, n, MLC_STEP_STOP, 3));
    CHECK(step_at(steps, n, MLC_STEP_START, 3) < step_at(steps, n, MLC_STEP_LOAD, 0)); /* the provider up first */
    CHECK(step_at(steps, n, MLC_STEP_LOAD, 3) < step_at(steps, n, MLC_STEP_START, 3));
    n = mlc_cycle_plan(k_nodes, N_NODES, 3, no_ark, steps, 64, &why);
    CHECK(n == 8 && step_at(steps, n, MLC_STEP_STOP, 1) < 0); /* a stopped Ark is not started by the cycle */
    CHECK(mlc_cycle_plan(k_nodes, N_NODES, 3, none, steps, 64, &why) == 0 && !why); /* the root is not active */
    CHECK(mlc_cycle_plan(k_nodes, N_NODES, 9, all, steps, 64, &why) == 0);
    CHECK(mlc_cycle_plan(k_nodes, N_NODES, 3, all, steps, 5, &why) == -1 && why);
    CHECK(mlc_cycle_plan(k_nodes, N_NODES, 5, all, steps, 64, &why) == 8); /* the balance core and its kind */
}

int main(void) {
    test_cycle_plan();
    test_transitions();
    test_branch();
    test_gate();
    pause_owner();
    test_owned();
    test_order();
    test_switch();
    test_bring_up_order();
    test_hoist();
    test_cuts();
    test_steps_cycle();
    test_steps_refusals();
    test_stop_with_a_slot_taken();
    test_steps_faults();
    test_run_plan();
    test_late_tables();
    test_creation_tables();
    test_takeover();
    test_takeover_run();
    HOSTTEST_END("lifecycle_test");
}
