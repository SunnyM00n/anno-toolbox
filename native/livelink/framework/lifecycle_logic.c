/* The module lifecycle's pure parts: the transitions, the start order, the switch plan and the late script tables
   (lifecycle_logic.h). */
#include "lifecycle_logic.h"
#include <string.h>

const char *mlc_state_name(int state) {
    static const char *const names[MLC_STATE_COUNT] = {"registered", "configured", "active",
                                                      "suspended",  "stopped",    "faulted"};
    return state >= 0 && state < MLC_STATE_COUNT ? names[state] : "?";
}

/* the allowed transitions: configured once, active and stopped per branch, suspended in a game, faulted from
   anywhere and for good */
int mlc_transition_ok(int from, int to) {
    if (from < 0 || from >= MLC_STATE_COUNT || to < 0 || to >= MLC_STATE_COUNT || from == to) return 0;
    if (from == MLC_FAULTED) return 0;
    if (to == MLC_FAULTED) return 1;
    switch (from) {
    case MLC_REGISTERED: return to == MLC_CONFIGURED;
    case MLC_CONFIGURED: return to == MLC_ACTIVE || to == MLC_STOPPED;
    case MLC_ACTIVE: return to == MLC_SUSPENDED || to == MLC_STOPPED;
    case MLC_SUSPENDED: return to == MLC_ACTIVE || to == MLC_STOPPED;
    case MLC_STOPPED: return to == MLC_ACTIVE;
    default: return 0;
    }
}

int mlc_branch_allows(const char *module_branch, const char *start_branch) {
    if (!module_branch || !module_branch[0] || 0 == strcmp(module_branch, "anno2070")) return 1;
    return start_branch && 0 == strcmp(module_branch, start_branch);
}

int mlc_gate_open(int enabled, int module, int count, int state) {
    if (!enabled || module < 0 || module >= count) return 1;
    return state == MLC_ACTIVE;
}

int mlc_owner_follow(int owner, int to, const int *owners, const int *states, int count) {
    if (!owner) return MLC_OWNER_NONE;
    if (to == MLC_STOPPED || to == MLC_FAULTED) return MLC_OWNER_RELEASE;
    if (to != MLC_ACTIVE) return MLC_OWNER_NONE;
    for (int j = 0; j < count; j++)
        if ((owners[j] & owner) && (states[j] == MLC_STOPPED || states[j] == MLC_FAULTED)) return MLC_OWNER_NONE;
    return MLC_OWNER_UP;
}

int mlc_lock_open(int enabled, int module, int count, int state) {
    return mlc_gate_open(enabled, module, count, state) || state == MLC_FAULTED;
}

static int append(char *out, int cap, int len, const char *text) {
    while (*text && len < cap - 1) out[len++] = *text++;
    out[len] = 0;
    return len;
}

int mlc_owned_text(const int *counts, char *out, int cap) {
    static const char *const one[MLC_OWN_COUNT] = {"subscription", "engine event", "island listener",
                                                   "scene-reload listener", "brush", "save chunk"};
    int len = 0;
    if (cap < 1) return 0;
    out[0] = 0;
    for (int k = 0; k < MLC_OWN_COUNT; k++) {
        char number[12];
        int c = counts[k], d = 0;
        if (c <= 0) continue;
        if (len) len = append(out, cap, len, ", ");
        if (k == MLC_OWN_BRUSH) { /* one owner: the brush has no count */
            len = append(out, cap, len, "the brush");
            continue;
        }
        for (int v = c; v && d < 11; v /= 10) d++;
        number[d] = 0;
        for (int v = c, i = d - 1; i >= 0; v /= 10, i--) number[i] = (char)('0' + v % 10);
        len = append(out, cap, len, number);
        len = append(out, cap, len, " ");
        len = append(out, cap, len, one[k]);
        if (c > 1) len = append(out, cap, len, "s");
    }
    return len ? len : append(out, cap, 0, "nothing");
}

static int index_of(const MlcNode *nodes, int n, const char *name) {
    for (int i = 0; name && i < n; i++)
        if (nodes[i].name && 0 == strcmp(nodes[i].name, name)) return i;
    return -1;
}

/* 1 when every key of the list names a placed node; a soft list (soft 1) passes keys of no node or of a skipped one */
static int all_placed(const MlcNode *nodes, int n, const char *const *list, const unsigned char *placed,
                      const unsigned char *skip, int soft) {
    for (int k = 0; list && list[k]; k++) {
        int j = index_of(nodes, n, list[k]);
        if (j < 0 || skip[j] ? !soft : !placed[j]) return 0;
    }
    return 1;
}

/* The order over the nodes not skipped: the first ready one (every needs placed) whose uses are placed, else the
   first ready one (every ready node waits on a soft edge: the circle of uses is cut here). Nodes left over hang in a
   needs circle or need a skipped one; the count placed. */
static int place(const MlcNode *nodes, int n, const unsigned char *skip, int *out) {
    unsigned char placed[MLC_MAX] = {0};
    int count = 0;
    for (;;) {
        int pick = -1, first = -1;
        for (int i = 0; i < n && pick < 0; i++) {
            if (placed[i] || skip[i] || !all_placed(nodes, n, nodes[i].needs, placed, skip, 0)) continue;
            if (first < 0) first = i;
            if (all_placed(nodes, n, nodes[i].uses, placed, skip, 1)) pick = i;
        }
        if (pick < 0) pick = first;
        if (pick < 0) return count;
        placed[pick] = 1;
        out[count++] = pick;
    }
}

static int nodes_ok(int n) { return n >= 0 && n <= MLC_MAX; } /* the tables on the stack hold MLC_MAX */

int mlc_start_order(const MlcNode *nodes, int n, int *out, int *bad) {
    unsigned char skip[MLC_MAX] = {0};
    *bad = -1;
    if (!nodes_ok(n)) return MLC_ORDER_TOO_MANY;
    for (int i = 0; i < n; i++)
        for (int k = 0; nodes[i].needs && nodes[i].needs[k]; k++)
            if (index_of(nodes, n, nodes[i].needs[k]) < 0) return *bad = i, MLC_ORDER_UNKNOWN;
    int count = place(nodes, n, skip, out);
    if (count == n) return count;
    unsigned char in[MLC_MAX] = {0};
    for (int s = 0; s < count; s++) in[out[s]] = 1;
    for (int i = 0; i < n && *bad < 0; i++)
        if (!in[i]) *bad = i;
    return MLC_ORDER_CIRCLE;
}

int mlc_bring_up_order(int enabled, const MlcNode *nodes, int n, int *out, unsigned char *refused) {
    unsigned char in[MLC_MAX] = {0};
    if (!nodes_ok(n)) return 0;
    for (int i = 0; i < n; i++) refused[i] = MLC_REFUSED_NONE, out[i] = i;
    if (!enabled) return n; /* the registration order: the bring-up as before */
    for (int i = 0; i < n; i++)
        for (int k = 0; nodes[i].needs && nodes[i].needs[k]; k++)
            if (index_of(nodes, n, nodes[i].needs[k]) < 0) refused[i] = MLC_REFUSED_UNKNOWN;
    int count = place(nodes, n, refused, out), at = count;
    for (int s = 0; s < count; s++) in[out[s]] = 1;
    for (int i = 0; i < n; i++) {
        if (in[i]) continue;
        if (!refused[i]) refused[i] = MLC_REFUSED_CIRCLE;
        out[at++] = i;
    }
    return count;
}

/* mark the prerequisites (needs and uses) of the marked nodes that come before them in the order, until none is new */
static void mark_prerequisites(const MlcNode *nodes, int n, const int *order, int count, unsigned char *marked) {
    int at[MLC_MAX];
    for (int i = 0; i < n; i++) at[i] = -1;
    for (int s = 0; s < count; s++) at[order[s]] = s;
    for (int again = 1; again;) {
        again = 0;
        for (int s = 0; s < count; s++) {
            int i = order[s];
            for (int list = 0; marked[i] && list < 2; list++) {
                const char *const *keys = list ? nodes[i].uses : nodes[i].needs;
                for (int k = 0; keys && keys[k]; k++) {
                    int j = index_of(nodes, n, keys[k]);
                    if (j >= 0 && at[j] >= 0 && at[j] < s && !marked[j]) marked[j] = 1, again = 1;
                }
            }
        }
    }
}

int mlc_hoist(const MlcNode *nodes, int n, int *order, int count, const unsigned char *first) {
    unsigned char marked[MLC_MAX] = {0};
    int moved = 0, out[MLC_MAX], at = 0;
    if (!nodes_ok(n) || count < 0 || count > n || !first) return 0;
    for (int i = 0; i < n; i++) marked[i] = first[i] != 0;
    mark_prerequisites(nodes, n, order, count, marked);
    for (int s = 0; s < count; s++)
        if (marked[order[s]]) out[at++] = order[s], moved += s != at - 1;
    for (int s = 0; s < count; s++)
        if (!marked[order[s]]) out[at++] = order[s];
    for (int s = 0; s < count; s++) order[s] = out[s];
    return moved;
}

int mlc_order_cuts(const MlcNode *nodes, int n, const int *order, int count, MlcEdge *out, int cap) {
    int at[MLC_MAX], cuts = 0;
    if (!nodes_ok(n)) return 0;
    for (int i = 0; i < n; i++) at[i] = -1;
    for (int s = 0; s < count && s < n; s++) at[order[s]] = s;
    for (int s = 0; s < count && s < n; s++) {
        const char *const *uses = nodes[order[s]].uses;
        for (int k = 0; uses && uses[k]; k++) {
            int j = index_of(nodes, n, uses[k]);
            if (j < 0 || at[j] < s) continue; /* no such node, or placed before its user */
            if (cuts < cap) out[cuts].user = order[s], out[cuts].used = j;
            cuts++;
        }
    }
    return cuts;
}

typedef struct {
    MlcStep *out;
    int cap, n;
} Plan;

static int add(Plan *p, int kind, int module) {
    if (p->n >= p->cap) return 0;
    p->out[p->n].kind = kind, p->out[p->n].module = module;
    p->n++;
    return 1;
}

/* 1 when the module may start: wanted, not faulted, every needs wanted and not skipped */
static int startable(const MlcNode *nodes, int n, int i, const MlcSwitchFacts *f, const unsigned char *skipped) {
    if (!f->wanted[i] || f->faulted[i]) return 0;
    for (int k = 0; nodes[i].needs && nodes[i].needs[k]; k++) {
        int j = index_of(nodes, n, nodes[i].needs[k]);
        if (j < 0 || !f->wanted[j] || f->faulted[j] || skipped[j]) return 0;
    }
    return 1;
}

int mlc_switch_plan(const MlcNode *nodes, int n, const MlcSwitchFacts *f, MlcStep *out, int cap, const char **why) {
    int order[MLC_MAX], bad;
    unsigned char skipped[MLC_MAX] = {0};
    Plan p = {out, cap, 0};
    *why = 0;
    int count = mlc_start_order(nodes, n, order, &bad);
    if (count < 0) {
        *why = count == MLC_ORDER_CIRCLE    ? "the modules' needs form a circle"
               : count == MLC_ORDER_UNKNOWN ? "a module needs one that is not registered"
                                           : "more modules than the plan holds";
        return -1;
    }
    /* a faulted module is neither stopped nor dropped: faulted allows no transition, and its data is kept */
    for (int kind = MLC_STEP_STOP; kind <= MLC_STEP_DROP; kind++)
        for (int s = count - 1; s >= 0; s--)
            if (f->active[order[s]] && !f->faulted[order[s]] && !add(&p, kind, order[s]))
                return *why = "the plan is longer than its table", -1;
    for (int s = 0; s < count; s++) {
        int i = order[s], ok = 1;
        if (!f->wanted[i]) continue;
        if (!startable(nodes, n, i, f, skipped)) {
            skipped[i] = 1;
            ok = add(&p, MLC_STEP_SKIP, i);
        } else if (!f->attached[i] && !f->late_attach) {
            *why = "a module of the target branch is not attached in this start: the restart";
            return -1;
        } else {
            ok = (f->attached[i] || add(&p, MLC_STEP_ATTACH, i)) && add(&p, MLC_STEP_LOAD, i) && add(&p, MLC_STEP_START, i);
        }
        if (!ok) return *why = "the plan is longer than its table", -1;
    }
    return p.n;
}

/* 1 when one of node i's needs is in set (the set grows until no active node joins) */
static int needs_one_of(const MlcNode *nodes, int n, int i, const unsigned char *set) {
    for (int k = 0; nodes[i].needs && nodes[i].needs[k]; k++) {
        int j = index_of(nodes, n, nodes[i].needs[k]);
        if (j >= 0 && set[j]) return 1;
    }
    return 0;
}

int mlc_cycle_plan(const MlcNode *nodes, int n, int root, const unsigned char *active, MlcStep *out, int cap,
                   const char **why) {
    int order[MLC_MAX], bad, grew = 1;
    unsigned char set[MLC_MAX] = {0};
    Plan p = {out, cap, 0};
    *why = 0;
    if (!nodes_ok(n) || root < 0 || root >= n || !active[root]) return 0;
    int count = mlc_start_order(nodes, n, order, &bad);
    if (count < 0) return *why = "the modules' order cannot be made", -1;
    set[root] = 1;
    while (grew) {
        grew = 0;
        for (int i = 0; i < n; i++)
            if (!set[i] && active[i] && needs_one_of(nodes, n, i, set)) set[i] = 1, grew = 1;
    }
    for (int kind = MLC_STEP_STOP; kind <= MLC_STEP_DROP; kind++)
        for (int s = count - 1; s >= 0; s--)
            if (set[order[s]] && !add(&p, kind, order[s])) return *why = "the plan is longer than its table", -1;
    for (int s = 0; s < count; s++)
        if (set[order[s]] && !(add(&p, MLC_STEP_LOAD, order[s]) && add(&p, MLC_STEP_START, order[s])))
            return *why = "the plan is longer than its table", -1;
    return p.n;
}

/* a step that faulted: the module off for the process, its state possibly half-written */
static const char *faulted(const MlcOps *o, int m, const char *why) {
    o->set(o->ctx, m, MLC_FAULTED);
    return why;
}

static int attached_and_stopped(const MlcOps *o, int m) {
    int s = o->state(o->ctx, m);
    return s == MLC_CONFIGURED || s == MLC_STOPPED;
}

const char *mlc_attach(const MlcOps *o, int m) {
    if (o->state(o->ctx, m) != MLC_REGISTERED || !o->set(o->ctx, m, MLC_CONFIGURED))
        return "it is attached already (once per process)";
    if (o->attach(o->ctx, m) == MLC_FAULT) return faulted(o, m, "its install faulted");
    o->subscribed(o->ctx, m, 0); /* in place, not called until its start */
    return 0;
}

const char *mlc_load(const MlcOps *o, int m) {
    int r;
    if (!attached_and_stopped(o, m)) return "it is not attached and stopped";
    r = o->load(o->ctx, m);
    if (r == MLC_FAULT) return faulted(o, m, "its load faulted");
    if (r == MLC_DONE) return 0;
    if (o->drop(o->ctx, m) == MLC_FAULT) return faulted(o, m, "its drop faulted");
    if (o->state(o->ctx, m) == MLC_CONFIGURED) o->set(o->ctx, m, MLC_STOPPED);
    return "its load found nothing to run on";
}

const char *mlc_start(const MlcOps *o, const MlcNode *nodes, int n, int m) {
    if (!attached_and_stopped(o, m)) return "it is not attached and stopped";
    for (int k = 0; nodes && nodes[m].needs && nodes[m].needs[k]; k++) {
        int j = index_of(nodes, n, nodes[m].needs[k]);
        if (j < 0 || o->state(o->ctx, j) != MLC_ACTIVE) return "a module it needs is not active";
    }
    o->subscribed(o->ctx, m, 1);
    o->set(o->ctx, m, MLC_ACTIVE); /* before its own start, which may take the module's lock */
    if (o->start(o->ctx, m) != MLC_FAULT) return 0;
    o->subscribed(o->ctx, m, 0);
    return faulted(o, m, "its start faulted");
}

const char *mlc_stop(const MlcOps *o, int m) {
    int s = o->state(o->ctx, m);
    if (s != MLC_ACTIVE && s != MLC_SUSPENDED) return "it is not active";
    if (!o->steps(o->ctx, m)) return "it keeps its install (no lifecycle steps yet): active for the process";
    if (o->subscribed(o->ctx, m, 0)) {
        if (s == MLC_ACTIVE) o->subscribed(o->ctx, m, 1); /* back as it was */
        return "another hook took one of its table slots: it stays on";
    }
    if (o->stop(o->ctx, m) == MLC_FAULT) return faulted(o, m, "its stop faulted"); /* its gate still open */
    o->set(o->ctx, m, MLC_STOPPED);
    return 0;
}

const char *mlc_drop(const MlcOps *o, int m) {
    if (o->state(o->ctx, m) != MLC_STOPPED) return "it is not stopped";
    return o->drop(o->ctx, m) == MLC_FAULT ? faulted(o, m, "its drop faulted") : 0;
}

static const char *run_step(const MlcOps *o, const MlcNode *nodes, int n, const MlcStep *st) {
    switch (st->kind) {
    case MLC_STEP_STOP: return mlc_stop(o, st->module);
    case MLC_STEP_DROP: return mlc_drop(o, st->module);
    case MLC_STEP_ATTACH: return mlc_attach(o, st->module);
    case MLC_STEP_LOAD: return mlc_load(o, st->module);
    case MLC_STEP_START: return mlc_start(o, nodes, n, st->module);
    case MLC_STEP_SKIP: return "skipped: it, or a module it needs, cannot start";
    default: return "an unknown step";
    }
}

int mlc_run_plan(const MlcOps *o, const MlcNode *nodes, int n, const MlcStep *steps, int count, MlcNote note) {
    unsigned char left_out[MLC_MAX] = {0};
    int failed = 0;
    for (int s = 0; s < count; s++) {
        int m = steps[s].module;
        const char *why = !nodes_ok(n) || m < 0 || m >= n ? "no such module"
                          : left_out[m]                  ? "left out: an earlier step of it did not finish"
                                                         : run_step(o, nodes, n, &steps[s]);
        if (!why) continue;
        if (m >= 0 && m < n && nodes_ok(n)) left_out[m] = 1;
        failed++;
        if (note) note(o->ctx, &steps[s], why);
    }
    return failed;
}

int mlc_late_tables(const MlcLateFacts *f, const MlcScriptTable *tables, int n, unsigned char *add, int *count,
                    const char **why) {
    int missing = 0;
    *count = 0, *why = 0;
    for (int i = 0; i < n; i++) {
        add[i] = f->enabled && f->has_state && tables[i].announced && tables[i].active && !tables[i].present;
        missing += add[i];
    }
    if (!missing) return MLC_LATE_NONE;
    *count = missing;
    if (!f->lock || f->session) {
        for (int i = 0; i < n; i++) add[i] = 0;
        *why = !f->lock ? "the engine's script lock or its state is not resolved: never added without them"
                        : "a session runs: added at the title";
        return MLC_LATE_WAIT;
    }
    return MLC_LATE_ADD;
}

int mlc_takeover(int have_state, int engine_has_state, int claimed) {
    return !have_state && engine_has_state && !claimed;
}

int mlc_takeover_run(const MlcTakeEnv *e, int *tries) {
    int r = MLC_TAKE_IDLE;
    if (e->have_state()) return MLC_TAKE_IDLE;
    if (e->poisoned()) return MLC_TAKE_POISONED;
    if (!e->locks_ok) return MLC_TAKE_NOLOCK;
    e->lock();
    void *L = e->state();
    if (mlc_takeover(e->have_state(), L != NULL, 0) && e->try_claim()) {
        if (e->register_state(L)) r = MLC_TAKE_DONE;
        else if (++*tries >= MLC_TAKE_TRIES) r = MLC_TAKE_GAVE_UP;
        else {
            if (!e->have_state()) e->release_claim();
            r = MLC_TAKE_FAULT;
        }
    }
    e->unlock();
    return r;
}

int mlc_creation_takes(int enabled, int core_table, const MlcScriptTable *table) {
    return core_table || (table->active && (!enabled || table->announced));
}
