/* The module lifecycle's engine side: one state per registered module, moved by the core's bring-up, the run-time
   switch and a fault, and the per-call gate the locks, the unowned registrations' callers and the script calls ask.
   With the framework switch `lifecycle` off (its default) the states are kept but never asked and nothing is logged:
   every gate answers open (lifecycle_test.c). Also here: the entry that takes a branch's data from its record; the
   bring-up's order from the records' needs and uses and the steps of a record that has its own (attach, load,
   start), over the pure steps of lifecycle_logic.c; and telling the script binding (luaapi.c) of each module that
   came up, so a state made before it gets its table. */
#include "core_int.h"
#include "config_logic.h"
#include "framework.h"
#include "lifecycle_logic.h"
#include "mods_logic.h"
#include "script_api.h"

C_ASSERT(MLC_MAX >= MAX_MODULES); /* the pure steps' tables on the stack hold MLC_MAX: a bigger registry is refused */

static volatile LONG s_state[MAX_MODULES]; /* MLC_*; zero is MLC_REGISTERED */
static volatile LONG s_enabled;
static MlcNode s_nodes[MAX_MODULES];          /* the records' keys, needs and uses, in registration order */
static int s_order[MAX_MODULES];              /* the bring-up's order: the registration order with the switch off */
static unsigned char s_refused[MAX_MODULES];  /* MLC_REFUSED_*: left off by the order */
static int s_ordered;                         /* the order was made (core_lc_order) */

void core_lc_begin(void) {
    InterlockedExchange(&s_enabled, hlib_feature_on("lifecycle"));
    if (s_enabled)
        hlib_log("lifecycle: on (each module's state logged and asked by its lock, its engine events, "
                 "island and scene-reload listeners, the brush and its script calls; the bring-up in the order of the "
                 "modules' needs and uses; no module is stopped yet)");
}

int hlib_lifecycle_enabled(void) { return s_enabled != 0; }

static int state_of(int module) { return module >= 0 && module < MAX_MODULES ? (int)s_state[module] : MLC_REGISTERED; }

int hlib_module_open(int module) { return mlc_gate_open(s_enabled, module, s_module_count, state_of(module)); }

int hlib_running(const HlibLock *k) { return k && k->ready && !k->dead && hlib_module_open(k->module); }
int hlib_running_in_branch(const HlibLock *k, int force) { return hlib_running(k) && (force || hlib_branch_on()); }

int hlib_branch_on(void) {
    const HlibStartMode *m = hlib_edition()->mode;
    return !m || !m->active || m->active();
}

const char *hlib_branch_retires(const char *key) {
    const HlibStartMode *m = hlib_edition()->mode;
    return m && m->retired && hlib_branch_on() ? m->retired(key) : NULL;
}

void hlib_step_none(void) {}

int core_lc_lock_open(const HlibLock *k) {
    return k->ready && !k->dead && mlc_lock_open(s_enabled, k->module, s_module_count, state_of(k->module));
}

/* A claimant's pauses end with it: the arbiter's owner of the module is released when it stops or faults, and lets
   the owner claim again only once no module that shares it is stopped or faulted (the energy and eco parts share one). */
static void pause_owner_follow(int module, int to) {
    int owner = s_modules[module]->pause_owner, owners[MAX_MODULES], states[MAX_MODULES], act;
    if (!owner) return;
    for (int j = 0; j < s_module_count && j < MAX_MODULES; j++) owners[j] = s_modules[j]->pause_owner, states[j] = (int)s_state[j];
    act = mlc_owner_follow(owner, to, owners, states, s_module_count < MAX_MODULES ? s_module_count : MAX_MODULES);
    if (act == MLC_OWNER_RELEASE) hlib_pause_release_owner(owner);
    else if (act == MLC_OWNER_UP) hlib_pause_owner_up(owner);
}

int core_lc_set(int module, int to) {
    if (module < 0 || module >= s_module_count) return 0;
    for (;;) {
        LONG from = s_state[module];
        if (!mlc_transition_ok((int)from, to)) {
            if (s_enabled && from != to)
                hlib_logf("module %s: %s -> %s refused (lifecycle)", s_modules[module]->name, mlc_state_name((int)from),
                          mlc_state_name(to));
            return 0;
        }
        if (InterlockedCompareExchange(&s_state[module], to, from) == from) {
            pause_owner_follow(module, to);
            return 1;
        }
    }
}

void core_lc_fault(int module, const char *site) {
    if (core_lc_set(module, MLC_FAULTED) && s_enabled)
        hlib_logf("module %s: faulted (lifecycle; in %s): off for the process", s_modules[module]->name, site);
}

static const HlibLifecycle *record_of(int module) { return s_modules[module]->lifecycle; }

/* "needs a; uses b, c; " for the module's state line ("" when it names neither) */
static int deps_text(int module, char *out, int cap) {
    const HlibLifecycle *l = record_of(module);
    int len = 0;
    out[0] = 0;
    for (int list = 0; l && list < 2; list++) {
        const char *const *keys = list ? l->uses : l->needs;
        for (int k = 0; keys[k] && len < cap - 40; k++)
            len += hlib_format(out + len, cap - len, "%s%s", k ? ", " : list ? "uses " : "needs ", keys[k]);
        if (keys[0]) len += hlib_format(out + len, cap - len, "; ");
    }
    return len;
}

void core_lc_settled(int module) {
    char owned[200], deps[300];
    int counts[MLC_OWN_COUNT] = {0};
    if (!s_enabled || module < 0 || module >= s_module_count) return;
    counts[MLC_OWN_SUBSCRIPTIONS] = hlib_dispatch_owned(module);
    counts[MLC_OWN_EVENTS] = hlib_bus_owned(module);
    counts[MLC_OWN_SCENES] = hlib_scenes_owned(module);
    counts[MLC_OWN_BRUSH] = hlib_brush_owner() == module;
    hlib_persist_owned(module, &counts[MLC_OWN_CHUNKS], &counts[MLC_OWN_ISLANDS]);
    mlc_owned_text(counts, owned, sizeof(owned));
    deps_text(module, deps, sizeof(deps));
    hlib_logf("module %s: %s (lifecycle; %s%sowns %s)", s_modules[module]->name, mlc_state_name(state_of(module)), deps,
              core_lc_has_steps(module) ? "steps of its own; " : "", owned);
    if (state_of(module) == MLC_ACTIVE) hlib_script_module_started(module); /* after its install: its functions bound */
}

/* the start's totals, and what the framework registered for itself (no module: never gated) */
void core_lc_report(void) {
    int by[MLC_STATE_COUNT] = {0}, chunks = 0, islands = 0, steps = 0, declared = 0;
    if (!s_enabled) return;
    for (int i = 0; i < s_module_count; i++) {
        by[state_of(i)]++;
        steps += core_lc_has_steps(i);
        declared += record_of(i) != NULL;
    }
    hlib_persist_owned(-1, &chunks, &islands);
    hlib_logf("lifecycle: %d module(s): %d active, %d registered, %d configured, %d suspended, %d stopped, %d faulted; "
              "the framework's own (no owner, never gated): %d subscription(s), %d engine event(s), %d scene-reload "
              "listener(s), %d save chunk(s), %d island listener(s)%s",
              s_module_count, by[MLC_ACTIVE], by[MLC_REGISTERED], by[MLC_CONFIGURED], by[MLC_SUSPENDED], by[MLC_STOPPED],
              by[MLC_FAULTED], hlib_dispatch_owned(-1), hlib_bus_owned(-1), hlib_scenes_owned(-1), chunks, islands,
              hlib_brush_owner() < 0 ? "" : "; the brush has its module");
    hlib_logf("lifecycle: records: %d of %d name their needs and uses; %d with steps of their own (attach, load, start, "
              "stop, drop), %d on their install (attach, read and start in one: active for the process)",
              declared, s_module_count, steps, s_module_count - steps);
}

/* The bring-up's order */

int core_lc_has_steps(int module) {
    const HlibLifecycle *l = module >= 0 && module < s_module_count ? record_of(module) : NULL;
    return l && (l->load || l->start || l->stop || l->drop);
}

/* "ark (after metaprovider), ..." : the modules placed after a module they name that registers later */
static void log_moved(void) {
    char line[900];
    int len = 0, moved = 0, cut = 0;
    for (int k = 0; k < s_module_count; k++) {
        int i = s_order[k], later = -1;
        for (int list = 0; record_of(i) && list < 2; list++)
            for (const char *const *key = list ? record_of(i)->uses : record_of(i)->needs; *key; key++) {
                int j = hlib_module_index(*key);
                if (j > i && (later < 0 || j > later) && !s_refused[j]) later = j;
            }
        if (later < 0 || s_refused[i]) continue;
        if (len < (int)sizeof(line) - 80)
            len += hlib_format(line + len, (int)sizeof(line) - len, "%s%s (after %s)", moved ? ", " : "",
                               s_modules[i]->name, s_modules[later]->name);
        else if (!cut++)
            len += hlib_format(line + len, (int)sizeof(line) - len, ", ...");
        moved++;
    }
    hlib_logf("lifecycle: bring-up order from the records' needs and uses: %d module(s), %d placed after a module "
              "registered later%s%s",
              s_module_count, moved, moved ? ": " : "", moved ? line : "");
}

static void log_order(int placed) {
    MlcEdge cuts[8];
    int n = mlc_order_cuts(s_nodes, s_module_count, s_order, placed, cuts, 8);
    log_moved();
    for (int c = 0; c < n && c < 8; c++)
        hlib_logf("lifecycle: a circle of uses cut: %s starts before %s, which it uses (its calls answer \"off\" until "
                  "then)", s_modules[cuts[c].user]->name, s_modules[cuts[c].used]->name);
    if (n > 8) hlib_logf("lifecycle: %d more circle cut(s) not listed", n - 8);
    for (int i = 0; i < s_module_count; i++)
        if (s_refused[i])
            hlib_logf("module %s: refused (lifecycle): %s", s_modules[i]->name,
                      s_refused[i] == MLC_REFUSED_UNKNOWN ? "it needs a module that is not registered"
                                                          : "its needs form a circle, or it needs a refused module");
}

void core_lc_order(void) {
    static const char *const none[1] = {0};
    s_ordered = 1;
    for (int i = 0; i < s_module_count; i++) {
        s_order[i] = i; /* kept when the order cannot be made (more modules than it holds) */
        const HlibLifecycle *l = record_of(i);
        s_nodes[i].name = s_modules[i]->name;
        s_nodes[i].needs = l ? l->needs : none;
        s_nodes[i].uses = l ? l->uses : none;
        if (!l && s_enabled) hlib_logf("module %s: registered without its lifecycle record: no needs or uses", s_nodes[i].name);
    }
    int placed = mlc_bring_up_order(s_enabled, s_nodes, s_module_count, s_order, s_refused);
    /* the modules that join the game's UI states install first: a slow install before them (logistics read the archives
       the engine is loading, 15-30 s) let the UI start pass, and their states were refused (round i3-0h) */
    unsigned char first[MLC_MAX] = {0};
    for (int i = 0; i < s_module_count && i < MLC_MAX; i++) first[i] = record_of(i) && record_of(i)->early;
    if (s_enabled) mlc_hoist(s_nodes, s_module_count, s_order, placed, first);
    if (s_enabled) log_order(placed);
}

int core_lc_at(int position) { return s_ordered && position >= 0 && position < s_module_count ? s_order[position] : position; }

int core_lc_needs_wait(int module) {
    const HlibLifecycle *l = record_of(module);
    if (!s_enabled) return 0; /* the bring-up as before */
    if (s_refused[module]) return -1;
    for (int k = 0; l && l->needs[k]; k++) {
        int j = hlib_module_index(l->needs[k]);
        if (j < 0 || !s_module_settled[j]) return 1; /* settles earlier in the order: its targets are still polled */
        if (state_of(j) != MLC_ACTIVE) {
            hlib_logf("module %s: off (lifecycle; it needs %s, which is not active)", s_modules[module]->name,
                      s_modules[j]->name);
            return -1;
        }
    }
    return 0;
}

/* A record's own steps, guarded: a fault in one is that module's (the steps make it faulted). */
typedef struct {
    const HlibLifecycle *l;
    const HlibBranch *b;
    int r;
} StepCall;

static void load_run(void *p) {
    StepCall *c = (StepCall *)p;
    c->r = c->l->load(c->b) ? MLC_DONE : MLC_NOTHING;
}
static void start_run(void *p) { ((StepCall *)p)->l->start(); }
static void stop_run(void *p) { ((StepCall *)p)->l->stop(); }
static void drop_run(void *p) { ((StepCall *)p)->l->drop(); }

/* the step runs as its module's install does: what it registers (a module that places its layers at its first start)
   keeps the module as its owner */
static int step_guarded(int m, const char *what, HlibThunk fn, StepCall *c) {
    char site[64];
    int was = hlib_installing_module(), ok;
    hlib_format(site, sizeof(site), "%s %s", s_modules[m]->name, what);
    hlib_dispatch_module(m);
    ok = hlib_guarded(site, fn, c);
    hlib_dispatch_module(was);
    return ok ? MLC_DONE : MLC_FAULT;
}

/* the core's side of the steps (MlcOps); ctx is unused, the registry is the core's */
static int op_state(void *ctx, int m) {
    (void)ctx;
    return state_of(m);
}
static int op_set(void *ctx, int m, int to) {
    (void)ctx;
    if (!core_lc_set(m, to)) return 0;
    s_module_active[m] = to == MLC_ACTIVE; /* hlib_module_active and the script tables follow the state */
    return 1;
}
static int op_steps(void *ctx, int m) {
    (void)ctx;
    return core_lc_has_steps(m);
}
static int op_attach(void *ctx, int m) {
    (void)ctx;
    return core_install(m) ? MLC_DONE : MLC_FAULT;
}

/* the branch of this start: the start mode's (the descriptor's), "anno117" for a start without one */
static char s_start_branch[40]; /* a pick in the hub's start: the picked branch's id, "" none */

void hlib_start_branch_set(const char *id) {
    if (id && *id && strlen(id) < sizeof s_start_branch) {
        memcpy(s_start_branch, id, strlen(id) + 1);
        hlib_logf("lifecycle: the start's branch is now %s", s_start_branch);
    }
}

const char *core_lc_start_branch(void) {
    const HlibStartMode *mode = hlib_edition()->mode;
    if (s_start_branch[0]) return s_start_branch;
    return mode && mode->branch ? mode->branch : "anno117";
}

/* the branch the load reads, its main document from the data place */
static int op_load(void *ctx, int m) {
    static MdsPlace place;
    HlibBranch b;
    StepCall c = {record_of(m), &b, MLC_DONE};
    (void)ctx;
    if (!c.l || !c.l->load) return MLC_DONE;
    hlib_mods_place(&place);
    b.id = core_lc_start_branch();
    b.main_document = place.main_document;
    if (step_guarded(m, "load", load_run, &c) != MLC_DONE) return MLC_FAULT;
    /* off, a load that found nothing keeps its module active and idle, as its install did before (digest the same) */
    return s_enabled ? c.r : MLC_DONE;
}

/* which: 0 start, 1 stop, 2 drop; a record without that step has done it */
static int op_step(int m, int which) {
    static const char *const what[3] = {"start", "stop", "drop"};
    static const HlibThunk run[3] = {start_run, stop_run, drop_run};
    StepCall c = {record_of(m), NULL, 0};
    int has = c.l && (which == 0 ? c.l->start != 0 : which == 1 ? c.l->stop != 0 : c.l->drop != 0);
    return has ? step_guarded(m, what[which], run[which], &c) : MLC_DONE;
}
/* the script binding is told once the module's own start returned: a module with its own steps binds its table there */
static int op_start(void *ctx, int m) {
    (void)ctx;
    int r = op_step(m, 0);
    if (r != MLC_FAULT) hlib_script_module_started(m);
    return r;
}
static int op_stop(void *ctx, int m) {
    (void)ctx;
    return op_step(m, 1);
}
static int op_drop(void *ctx, int m) {
    (void)ctx;
    return op_step(m, 2);
}
static int op_subscribed(void *ctx, int m, int on) {
    (void)ctx;
    hlib_dispatch_withdraw(m, !on);
    return hlib_slot_layers_withdraw(m, !on);
}

static const MlcOps k_ops = {0, op_state, op_set, op_steps, op_attach, op_load, op_start, op_stop, op_drop, op_subscribed};

const char *core_lc_bring_up(int module) {
    const char *why = mlc_attach(&k_ops, module);
    if (!why) why = mlc_load(&k_ops, module);
    /* off: the needs are not asked, as before (a module that needs one registered later came up all the same) */
    if (!why) why = mlc_start(&k_ops, s_enabled ? s_nodes : NULL, s_module_count, module);
    if (why) s_module_active[module] = state_of(module) == MLC_ACTIVE;
    return why;
}

/* a cycle's step that did not finish: its line */
static void cycle_note(void *ctx, const MlcStep *step, const char *why) {
    static const char *const kind[] = {"", "stop", "drop", "attach", "load", "start", "skip"};
    (void)ctx;
    hlib_logf("lifecycle: the cycle's %s of %s did not finish: %s", step->kind >= 1 && step->kind <= 6 ? kind[step->kind] : "?",
              s_modules[step->module]->name, why);
}

int hlib_modules_cycle(const char *name, const char **why) {
    MlcStep steps[MAX_MODULES * 4];
    unsigned char active[MAX_MODULES];
    int root = -1;
    *why = 0;
    if (!s_enabled) return *why = "the switch lifecycle is off", -1;
    if (hlib_sessions_live()) return *why = "a session runs", -1;
    for (int m = 0; m < s_module_count; m++) {
        active[m] = state_of(m) == MLC_ACTIVE;
        if (name && 0 == strcmp(s_modules[m]->name, name)) root = m;
    }
    int n = mlc_cycle_plan(s_nodes, s_module_count, root, active, steps, MAX_MODULES * 4, why);
    if (n <= 0) return *why = *why ? *why : "the module is unknown or not active", -1;
    int failed = mlc_run_plan(&k_ops, s_nodes, s_module_count, steps, n, cycle_note);
    hlib_logf("lifecycle: %s cycled with the modules that need it (%d step(s), %d did not finish)", name, n, failed);
    return n / 4;
}

/* the branch's names: its script tables' prefix and its save blocks' */
static void take_names(const char *record, size_t len, const char *branch) {
    const HlibEdition *ed = hlib_edition();
    MdsNames names;
    const char *why;
    if (mds_names_from_record(record, len, ed->table_prefix, ed->save_prefix, &names, &why) < 0)
        hlib_logf("lifecycle: branch %s: %s; its tables and saves keep the edition's names", branch, why);
    hlib_script_prefix(ed->table_prefix, names.table_prefix[0] ? names.table_prefix : NULL);
    hlib_persist_prefix(names.save_prefix);
    hlib_logf("lifecycle: branch %s's names: script tables %s..., save blocks %s...", branch, names.table_prefix,
              names.save_prefix);
}

/* A branch's data from its record: the place its documents lie, then its settings over the ini. A malformed place
   keeps the default; the switch's later steps build the index again and run the loads. */
int hlib_lifecycle_branch_data(const char *record, size_t len, const char *branch) {
    MdsPlace place;
    HlibIniPair pairs[CFO_MAX];
    CfoCounts c;
    char where[MDS_FOLDERS * MDS_FOLDER_CAP + MDS_NAME_CAP + 32];
    const char *why, *settings_end = NULL, *settings;
    if (!hlib_feature_on("lifecycle")) return 0;
    if (hlib_sessions_live()) {
        hlib_logf("lifecycle: the data of branch %s is not taken while a session runs", branch);
        return 0;
    }
    if (mds_place_from_record(record, len, hlib_edition()->main_document, &place, &why) < 0)
        hlib_logf("lifecycle: branch %s: %s; its documents are read from the default place", branch, why);
    int moved = hlib_mods_place_set(&place);
    settings = record ? mds_library_member(record, len, "settings", &settings_end) : NULL;
    int n = cfo_overlay_parse(settings, settings_end, pairs, CFO_MAX, &c);
    mds_place_text(&place, where, sizeof(where));
    hlib_logf("lifecycle: branch %s's data: documents from %s%s; %d setting(s) of its own", branch, where,
              moved == 2 ? " (another place than before)" : "", n);
    if (c.refused)
        hlib_logf("lifecycle: branch %s's settings: %d key(s) left out that the player alone decides (%s first)", branch,
                  c.refused, c.first_refused);
    if (c.bad || c.cut)
        hlib_logf("lifecycle: branch %s's settings: %d value(s) that are no number, text or true/false, %d over the %d "
                  "the library holds",
                  branch, c.bad, c.cut, CFO_MAX);
    hlib_config_overlay_set(pairs, n, branch);
    take_names(record, len, branch);
    return 1;
}
