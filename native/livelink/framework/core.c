/* Core services: the running-build guard and target resolution, the SEH guard, the module/tick registries, and the
   watcher that brings a session's work up only on the build it was made for. The module locks are locks.c, the log
   and the user folder logging.c, the configuration config.c, the session lifecycle session.c. Start at
   hlib_register_module, then core_install. */
#include "core_int.h"
#include "faultfilter_logic.h"
#include "features_logic.h"
#include "framework.h"
#include "lifecycle_logic.h"
#include "targets.h"
#include "util.h"
#include <string.h>

/* a module's switch: its own key, else an older key it was switched by (a module split in two) */
static int module_on(const HlibModule *m) {
    if (m->also_key && !cfg_pair(m->name) && cfg_pair(m->also_key)) return hlib_feature_on(m->also_key);
    return hlib_feature_on(m->name);
}

const HlibModule *s_modules[MAX_MODULES];
int s_module_count;
int s_module_active[MAX_MODULES];
int s_module_settled[MAX_MODULES];
static int s_module_class[MAX_MODULES];
static int s_module_installed[MAX_MODULES]; /* its install ran clean, at start or at a run-time switch */
static volatile LONG s_module_restoring[MAX_MODULES]; /* switched off, its subscriptions run its restore pass */

/* running build guard and target resolution */
static unsigned char *s_base;
static int s_target_ok[T_COUNT];

unsigned char *hlib_image_base(void) { return s_base; }
int hlib_in_image(const void *p) {
    return (const unsigned char *)p >= s_base && (const unsigned char *)p < s_base + T_BUILD_SIZEOFIMAGE;
}
unsigned long long hlib_exe_addr(const void *p) {
    return hlib_in_image(p) ? 0x140000000ULL + (unsigned long long)((const unsigned char *)p - s_base) : (unsigned long long)(uintptr_t)p;
}
/* set while core_module_asks runs a resolve: which targets that thread asked for */
static __declspec(thread) unsigned char *t_asked;

static void note_asked(int id) {
    if (t_asked && id >= 0 && id < T_COUNT) t_asked[id] = 1;
}

int hlib_target_ok(int id) {
    note_asked(id);
    return id >= 0 && id < T_COUNT && s_target_ok[id];
}
int hlib_targets_ok(const int *ids, size_t n) {
    for (size_t i = 0; i < n; i++) note_asked(ids[i]); /* all of them: the test below stops at the first miss */
    for (size_t i = 0; i < n; i++)
        if (!hlib_target_ok(ids[i])) return 0;
    return 1;
}
void *hlib_target(int id) {
    if (!hlib_target_ok(id) || !g_targets[id].rva) return NULL;
    return s_base + g_targets[id].rva;
}

/* the running exe's file size; 0 with a log line when it cannot be read. The path is read wide: an install folder
   outside the code page must not read as a wrong build. */
static long long exe_file_size(void) {
    wchar_t exe[1024];
    DWORD len = GetModuleFileNameW(NULL, exe, (DWORD)(sizeof(exe) / sizeof(exe[0])));
    if (!len || len >= sizeof(exe) / sizeof(exe[0])) {
        hlib_logf("guard: the game's path could not be read (error %lu), library inert", GetLastError());
        return 0;
    }
    HANDLE h = CreateFileW(exe, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, NULL, OPEN_EXISTING, 0, NULL);
    LARGE_INTEGER sz = {0};
    if (h == INVALID_HANDLE_VALUE) {
        hlib_logf("guard: the game's file could not be opened (error %lu), library inert", GetLastError());
        return 0;
    }
    if (!GetFileSizeEx(h, &sz)) {
        hlib_logf("guard: the game's file size could not be read (error %lu), library inert", GetLastError());
        sz.QuadPart = 0;
    }
    CloseHandle(h);
    return sz.QuadPart;
}

static int build_matches(void) {
    LARGE_INTEGER sz;
    sz.QuadPart = exe_file_size();
    if (!sz.QuadPart) return 0;
    if ((unsigned long long)sz.QuadPart != T_BUILD_FILESIZE) {
        hlib_logf("guard: file size %lld != expected %llu (%s), library inert", (long long)sz.QuadPart,
                   (unsigned long long)T_BUILD_FILESIZE, G_ID);
        return 0;
    }
    unsigned char *nt = s_base + *(DWORD *)(s_base + 0x3c);
    if (*(DWORD *)nt != 0x00004550u) {
        hlib_log("guard: no PE header, library inert");
        return 0;
    }
    if (*(DWORD *)(nt + 8) != T_BUILD_TIMESTAMP || *(DWORD *)(nt + 0x50) != T_BUILD_SIZEOFIMAGE) {
        hlib_log("guard: build stamp mismatch, library inert");
        return 0;
    }
    return 1;
}

static int target_bytes_present(int id) {
    const HlibTarget *t = &g_targets[id];
    if (!t->rva || !t->verify_len) return t->rva != 0; /* no bytes to check: trust the pinned build */
    for (int i = 0; i < t->verify_len; i++)
        if (s_base[t->rva + i] != t->verify[i]) return 0;
    return 1;
}

/* A target is polled when it has bytes to check; one without an address never will match. */
static int target_pollable(int id) { return g_targets[id].rva && g_targets[id].verify_len; }

static void log_unresolved(int id) {
    const HlibTarget *t = &g_targets[id];
    if (!t->rva) {
        hlib_logf("target %s: unresolved, no address recorded for this build", g_target_names[id]);
        return;
    }
    char found[3 * 24 + 1], want[3 * 24 + 1];
    int n = t->verify_len < 24 ? t->verify_len : 24;
    for (int i = 0; i < n; i++) {
        hlib_format(found + 3 * i, 4, "%02x ", s_base[t->rva + i]);
        hlib_format(want + 3 * i, 4, "%02x ", t->verify[i]);
    }
    found[3 * n] = want[3 * n] = 0;
    hlib_logf("target %s: unresolved, rva 0x%X, found %s| expected %s", g_target_names[id], (unsigned)t->rva, found,
               want);
}

/* SEH guard */
int hlib_fault_filter(unsigned long code) { return hlib_fault_verdict(code); }

/* where a fault happened: the code address (in the game's image or this library) and, for an access violation,
   the access and its address, so the log names the bad read */
typedef struct {
    void *pc;
    ULONG_PTR access, addr;
    int av;
} FaultNote;

static int fault_note(EXCEPTION_POINTERS *ep, FaultNote *n) {
    int r = hlib_fault_filter(ep->ExceptionRecord->ExceptionCode);
    if (r == EXCEPTION_EXECUTE_HANDLER) {
        n->pc = ep->ExceptionRecord->ExceptionAddress;
        n->av = ep->ExceptionRecord->ExceptionCode == 0xC0000005u && ep->ExceptionRecord->NumberParameters >= 2;
        n->access = n->av ? ep->ExceptionRecord->ExceptionInformation[0] : 0;
        n->addr = n->av ? ep->ExceptionRecord->ExceptionInformation[1] : 0;
    }
    return r;
}

static void fault_where(const FaultNote *n, char *out, int cap) {
    HMODULE self = NULL;
    GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                       (LPCSTR)(void *)&fault_where, &self);
    HMODULE in = NULL;
    GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                       (LPCSTR)n->pc, &in);
    unsigned char *pc = (unsigned char *)n->pc;
    int at;
    if (hlib_in_image(pc)) /* as the file's own address */
        at = hlib_format(out, cap, " at exe 0x%llX", 0x140000000ULL + (unsigned long long)(pc - s_base));
    else if (in && in == self)
        at = hlib_format(out, cap, " at proxy+0x%llX", (unsigned long long)(pc - (unsigned char *)self));
    else
        at = hlib_format(out, cap, " at %p", n->pc);
    if (n->av)
        hlib_format(out + at, cap - at, ", %s 0x%llX", n->access == 1 ? "writing" : n->access == 8 ? "executing" : "reading",
                     (unsigned long long)n->addr);
}

/* one rate per fault site (hashed): a site that faults on every call logs once in a while, with the count held back */
#define FAULT_RATES 32
#define FAULT_LOG_MS 5000
static struct {
    volatile LONG hash;
    HlibLogRate rate;
} s_fault_rate[FAULT_RATES];

static HlibLogRate *fault_rate(const char *site) {
    LONG h = (LONG)(hlib_fnv1a_text(site) | 1);
    for (int j = 0; j < FAULT_RATES; j++) {
        int at = (int)(((unsigned)h + (unsigned)j) % FAULT_RATES);
        LONG cur = s_fault_rate[at].hash;
        if (cur == h || (cur == 0 && 0 == InterlockedCompareExchange(&s_fault_rate[at].hash, h, 0))) return &s_fault_rate[at].rate;
        if (s_fault_rate[at].hash == h) return &s_fault_rate[at].rate;
    }
    return &s_fault_rate[(unsigned)h % FAULT_RATES].rate;
}

int hlib_guarded(const char *site, HlibThunk fn, void *ctx) {
    HlibScope sc;
    FaultNote note = {0};
    int saved = hlib_scope_save(&sc);
    __try {
        __try {
            fn(ctx);
        } __finally {
            if (AbnormalTermination() && saved) hlib_scope_leave(&sc); /* a scope switched inside comes back */
        }
        return 1;
    } __except (fault_note(GetExceptionInformation(), &note)) {
        char where[96];
        fault_where(&note, where, sizeof(where));
        hlib_log_every(fault_rate(site), FAULT_LOG_MS, "fault in %s (exception 0x%08lX%s)", site, GetExceptionCode(), where);
        return 0;
    }
}

/* the compile time of this file stands for the build: every rebuild is another library for the digest; a build that
   must give the same bytes each time (the link helper, core/build.cmd) passes a fixed HLIB_BUILD_STAMP */
#ifndef HLIB_BUILD_STAMP
#define HLIB_BUILD_STAMP __DATE__ " " __TIME__
#endif
uint32_t hlib_library_build(void) {
    static uint32_t stamp;
    if (!stamp) stamp = hlib_fnv1a_text(HLIB_VERSION " " HLIB_BUILD_STAMP) | 1;
    return stamp;
}

/* Module registry (the bring-up below walks it); a module without a valid class is taken as EXPERIMENTAL (off) */
void hlib_register_module(const HlibModule *m, int feature_class) {
    if (s_module_count >= MAX_MODULES) {
        hlib_logf("module %s NOT registered: the registry holds %d (MAX_MODULES)", m->name, MAX_MODULES);
        return;
    }
    if (!fc_class_ok(feature_class)) {
        hlib_logf("module %s registered without a feature class: taken as experimental (off unless the ini turns it on)",
                   m->name);
        feature_class = HLIB_EXPERIMENTAL;
    }
    s_module_class[s_module_count] = feature_class;
    s_modules[s_module_count++] = m;
}

int core_feature_class(const char *name) {
    for (int i = 0; name && i < s_module_count; i++)
        if (0 == lstrcmpA(s_modules[i]->name, name)) return s_module_class[i];
    return 0;
}

int hlib_module_active(const char *name) {
    for (int i = 0; i < s_module_count; i++)
        if (s_module_active[i] && 0 == lstrcmpA(s_modules[i]->name, name)) return 1;
    return 0;
}

/* a module's resolve runs on the watcher thread: a fault in it is that module's, it stays off (0) */
typedef struct {
    int (*fn)(void);
    int r;
} ResolveCall;

static void resolve_run(void *p) {
    ResolveCall *c = (ResolveCall *)p;
    c->r = c->fn();
}

static int resolve_guarded(const HlibModule *m) {
    ResolveCall c = {m->resolve, 0};
    char site[64];
    hlib_format(site, sizeof(site), "%s resolve", m->name);
    return hlib_guarded(site, resolve_run, &c) && c.r;
}

int core_module_asks(int i, unsigned char *asked) {
    t_asked = asked;
    int ok = !s_modules[i]->resolve || resolve_guarded(s_modules[i]); /* guarded: the note is always taken off */
    t_asked = NULL;
    return ok;
}

const char *core_module_off(int i) {
    const char *name = s_modules[i]->name;
    if (s_safe_mode) return "off (safe mode)";
    if (!module_on(s_modules[i])) return cfg_pair(name) ? "off (the ini)" : "off (its default)";
    return hlib_branch_retires(name) ? "retired" : NULL;
}

int core_poll_target(int id) {
    if (!s_target_ok[id]) s_target_ok[id] = target_bytes_present(id);
    return s_target_ok[id];
}

/* a module's install, guarded, with the dispatch told whose subscriptions it makes; 1 ran clean */
int core_install(int i) {
    const HlibModule *m = s_modules[i];
    int ok = 1;
    hlib_dispatch_module(i);
    if (m->install) ok = hlib_guarded(m->name, (HlibThunk)(void *)m->install, NULL);
    hlib_dispatch_module(-1);
    s_module_installed[i] |= ok;
    return ok;
}

/* A module brought up: today's install, which attaches, reads and starts in one, or a record's own steps (its
   install as the attach, then its load and start). 0 active, else why it stays off. */
static const char *bring_up(int i) {
    if (core_lc_has_steps(i)) return core_lc_bring_up(i);
    s_module_active[i] = 1; /* set before the install: an install that asks for its own module sees it on */
    core_lc_set(i, MLC_CONFIGURED);
    core_lc_set(i, MLC_ACTIVE);
    if (core_install(i)) return 0;
    s_module_active[i] = 0;
    core_lc_fault(i, "its install");
    return "its install faulted";
}

int hlib_module_index(const char *name) {
    for (int i = 0; name && i < s_module_count; i++)
        if (0 == lstrcmpA(s_modules[i]->name, name)) return i;
    return -1;
}

static void human_count_of(void *p) { *(int *)p = hlib_human_count(); }

static FcToggle toggle_facts(int i) {
    FcToggle t = {0};
    int humans = 0;
    hlib_guarded("module switch", human_count_of, &humans);
    t.registered = i >= 0, t.humans = humans, t.safe_mode = s_safe_mode, t.dormant = hlib_dormant();
    if (hlib_edition()->link_only) t.dormant = 0; /* the link start is that build's whole start: ordinary rules */
    if (i >= 0) t.toggles = s_modules[i]->toggle != 0, t.lane = s_modules[i]->lane, t.active = s_module_active[i];
    return t;
}

int hlib_module_count(void) { return s_module_count; }

int hlib_module_state(int i, HlibModuleState *out) {
    int noop;
    if (i < 0 || i >= s_module_count) return 0;
    FcToggle t = toggle_facts(i);
    out->name = s_modules[i]->name;
    out->feature_class = s_module_class[i];
    out->on = s_module_active[i];
    out->lane = s_modules[i]->lane;
    out->why = fc_toggle_check(&t, !t.active, &noop);
    out->toggles = !out->why;
    if (!out->why) out->why = "";
    return 1;
}

typedef struct {
    int (*fn)(int);
    int on, r;
} ToggleCall;

static void toggle_run(void *p) {
    ToggleCall *c = (ToggleCall *)p;
    c->r = c->fn(c->on);
}

/* a module's subscriptions and table slots withdrawn (off 1) or given back (off 0); the slots left as they are */
static int withdraw(int i, int off) {
    hlib_dispatch_withdraw(i, off);
    return hlib_slot_layers_withdraw(i, off);
}

/* switched on: a module installed before gets its subscriptions back, one that was off at start resolves and installs
   now; then its own toggle puts its session state in place. Off: withdrawn first, then its toggle restores. */
static const char *switch_module(int i, int on) {
    const HlibModule *m = s_modules[i];
    HlibPoint missing;
    ToggleCall c = {m->toggle, on, 0};
    if (on && !s_module_installed[i]) {
        if (m->resolve && !resolve_guarded(m)) return "its targets do not match this build";
        const char *why = bring_up(i);
        if (why) return why;
        if (!hlib_dispatch_module_ready(i, &missing)) {
            withdraw(i, 1);
            s_module_active[i] = 0;
            core_lc_set(i, MLC_SUSPENDED);
            hlib_logf("module %s: the %s is not in place in this start", m->name, hlib_point_name(missing));
            return "a point it listens on is not in place in this start (no module used it at start): set it in the ini";
        }
    } else {
        if (withdraw(i, !on) && !on) { /* its function would still be reached through the other hook */
            withdraw(i, 0);
            return "another hook took one of its table slots: it stays on";
        }
        if (on) core_lc_set(i, MLC_ACTIVE); /* before its toggle: the toggle may take the module's lock */
    }
    if (!hlib_guarded(m->name, toggle_run, &c) || !c.r) {
        withdraw(i, on); /* back as it was */
        if (on) core_lc_set(i, MLC_SUSPENDED);
        return on ? "it could not put its state in place" : "it could not put back what it changed: it stays on";
    }
    InterlockedExchange(&s_module_restoring[i], !on && c.r == HLIB_TOGGLE_LATER);
    if (s_module_restoring[i]) { /* its restore is simulation work: its own steps run it, then it says so */
        withdraw(i, 0);
        hlib_logf("module %s: its restore runs on its next steps", m->name);
    } else if (!on) {
        core_lc_set(i, MLC_SUSPENDED); /* a restore on its steps stays active until it says so */
    }
    s_module_active[i] = on;
    core_lc_settled(i);
    return 0;
}

void hlib_module_restored(const char *name) {
    int i = hlib_module_index(name);
    if (i < 0 || !InterlockedExchange(&s_module_restoring[i], 0)) return;
    withdraw(i, 1);
    core_lc_set(i, MLC_SUSPENDED);
    hlib_logf("module %s: restored, its subscriptions withdrawn", name);
}

int hlib_module_set(const char *name, int on, const char **why) {
    int i = hlib_module_index(name), noop;
    FcToggle t = toggle_facts(i);
    *why = fc_toggle_check(&t, on, &noop);
    if (*why || noop) return !*why;
    *why = switch_module(i, on);
    hlib_logf("module %s: %s at run time%s%s", name, on ? "switched on" : "switched off", *why ? ", refused: " : "", *why ? *why : "");
    if (*why) return 0;
    log_digest("after a run-time switch");
    return 1;
}

/* Settle every module whose turn has come: off by switch, active once its targets resolved, and (on
   the final pass) off for good when they did not. A module goes up as soon as its own targets match,
   so a target that never matches delays nobody else. */
static void settle_modules(int final) {
    for (int k = 0; k < s_module_count; k++) {
        int i = core_lc_at(k), wait; /* the registration order, with the switch lifecycle on the records' */
        const HlibModule *m = s_modules[i];
        const char *by;
        if (s_module_settled[i]) continue;
        if (s_safe_mode || !module_on(m)) {
            hlib_logf("module %s: off (%s, class %s)", m->name, s_safe_mode ? "safe mode" : cfg_pair(m->name) ? "the ini" : "its default",
                       fc_class_name(s_module_class[i]));
            s_module_settled[i] = 1;
            core_lc_settled(i);
            continue;
        }
        if ((by = hlib_branch_retires(m->name)) != NULL) { /* the branch's drops cover its job */
            hlib_logf("module %s: off (retired by the data set in use: covered by %s; class %s)", m->name, by,
                      fc_class_name(s_module_class[i]));
            s_module_settled[i] = 1;
            core_lc_settled(i);
            continue;
        }
        if ((wait = core_lc_needs_wait(i)) != 0) { /* a module it needs is not settled yet, or not active */
            if (wait < 0) s_module_settled[i] = 1, core_lc_settled(i);
            continue;
        }
        if (m->resolve && !resolve_guarded(m)) {
            if (final) {
                hlib_logf("module %s: targets unresolved, staying off", m->name);
                s_module_settled[i] = 1;
                core_lc_settled(i);
            }
            continue;
        }
        s_module_settled[i] = 1;
        const char *why = bring_up(i);
        if (why) { /* off, as a module whose targets did not resolve */
            hlib_logf("module %s: %s, staying off", m->name, why);
            continue;
        }
        core_lc_settled(i);
        hlib_logf("module %s: active (class %s%s)", m->name, fc_class_name(s_module_class[i]),
                   m->toggle ? ", switchable at run time" : "");
        if (m->overrides) /* the audit's marker: 117's work this module takes over, and the layer planned instead */
            hlib_logf("module %s: %s 117's own work; planned: %s", m->name,
                       m->overrides == HLIB_SKIPS ? "skips part of" : "replaces part of", m->route ? m->route : "-");
    }
}

#define MAX_SHARED_INSTALLS 8
static void (*s_shared_installs[MAX_SHARED_INSTALLS])(void);
static int s_shared_install_count;

void hlib_on_shared_install(void (*fn)(void)) {
    for (int i = 0; i < s_shared_install_count; i++)
        if (s_shared_installs[i] == fn) return;
    if (s_shared_install_count < MAX_SHARED_INSTALLS) s_shared_installs[s_shared_install_count++] = fn;
    else hlib_logf("a shared install NOT registered: the core holds %d", MAX_SHARED_INSTALLS);
}

/* The shared hooks go in on the pass where their own targets match and a module listens; each installer is
   idempotent and logs a target that never matched on the final pass only. */
static void install_shared(int final) {
    hlib_persist_install(final); /* first: the game salt it registers needs the tick, the events and the lifecycle */
    hlib_tick_install(final);
    hlib_events_install(final);
    hlib_lifecycle_install(final);
    hlib_bus_install(final);
    for (int i = 0; i < s_shared_install_count; i++) s_shared_installs[i]();
    hlib_luaapi_late_install(final); /* the late script tables' frame (luaapi.c); nothing with the switch lifecycle off */
}

/* Resolve every target and bring the modules up. Every target with bytes to check is polled (the
   image can be finalized shortly after load, for call-only targets as much as for hook sites) for up
   to ~2 min; each is independent, so one that never matches disables only the modules that need it. */
static void resolve_and_bring_up(void) {
    int lua_done = s_safe_mode; /* the script observer goes in as soon as its own targets match */
    core_lc_begin();
    hlib_edition()->register_modules();
    core_lc_order();
    for (int pass = 0; pass < 60; pass++) {
        int pending = 0;
        for (int id = 0; id < T_COUNT; id++) {
            if (s_target_ok[id]) continue;
            if (target_bytes_present(id))
                s_target_ok[id] = 1;
            else if (target_pollable(id))
                pending++;
        }
        settle_modules(0);
        if (!lua_done) lua_done = hlib_luaapi_install(0);
        if (!s_safe_mode) install_shared(0);
        if (!pending) break;
        Sleep(2000);
    }
    int ok = 0, miss = 0, planned = 0;
    for (int id = 0; id < T_COUNT; id++) {
        if (hlib_target_is_open(id)) continue; /* a trimmed table: only the targets it carries are counted */
        if (s_target_ok[id]) {
            ok++;
        } else if (g_target_meta[id].stability == TS_PLANNED && !g_targets[id].rva) {
            planned++;
        } else {
            miss++;
            if (g_targets[id].rva || G_LOG_UNSET_TARGETS) log_unresolved(id);
        }
    }
    hlib_logf("targets: %d resolved, %d unresolved on this build, %d planned (named, no address yet)", ok, miss, planned);
    settle_modules(1);
    if (!lua_done) hlib_luaapi_install(1);
    if (!s_safe_mode) install_shared(1);
    hlib_targets_report();
    hlib_layers_report();
    hlib_dispatch_report();
    core_lc_report();
}

/* The targets by update stability (targets.h g_target_meta): what an update re-finds by itself and the rows the
   runbook's hand check needs (sites, patched bytes, stubs), named. */
void hlib_targets_report(void) {
    static const char *const kinds[] = {"?", "entry", "call", "vtable slot", "data", "site", "bytes", "stub"};
    int by_kind[8] = {0}, by_class[5] = {0}, len = 0;
    char hand[700];
    hand[0] = 0;
    for (int id = 0; id < T_COUNT; id++) {
        if (hlib_target_is_open(id)) continue;
        const HlibTargetMeta *m = &g_target_meta[id];
        by_kind[m->kind < 8 ? m->kind : 0]++;
        by_class[m->stability < 5 ? m->stability : 0]++;
        if ((m->kind == TK_SITE || m->kind == TK_BYTES || m->kind == TK_STUB) && len < (int)sizeof(hand) - 40)
            len += hlib_format(hand + len, (int)sizeof(hand) - len, "%s%s", len ? " " : "", g_target_names[id]);
    }
    char line[400];
    int n = hlib_format(line, (int)sizeof(line), "targets by kind:");
    for (int k = 1; k < 8; k++) n += hlib_format(line + n, (int)sizeof(line) - n, " %s %d", kinds[k], by_kind[k]);
    hlib_format(line + n, (int)sizeof(line) - n, "; by update stability: high %d, medium %d, low %d, planned %d",
                 by_class[TS_HIGH], by_class[TS_MEDIUM], by_class[TS_LOW], by_class[TS_PLANNED]);
    hlib_log(line);
    hlib_logf("targets for the hand check on an update (sites, bytes, stubs): %s", hand[0] ? hand : "none");
}

/* Called from the Lua-state capture observer (luaapi.c). */
void hlib_dispatch_lua(void *L) {
    for (int i = 0; i < s_module_count; i++)
        if (s_module_active[i] && s_modules[i]->on_lua && hlib_module_open(i)) /* the gate: open with lifecycle off */
            hlib_guarded(s_modules[i]->name, (HlibThunk)(void *)s_modules[i]->on_lua, L);
}

/* The dormant start's few targets: polled like the full start's (the image is finalised shortly after load); 1 when
   every one matched, else each one that did not is logged. */
int hlib_resolve_only(const int *ids, int n) { return hlib_resolve_within(ids, n, 2000, 120000); }

int hlib_resolve_within(const int *ids, int n, int every_ms, int total_ms) {
    int left = n, passes = every_ms > 0 ? total_ms / every_ms + 1 : 1;
    for (int pass = 0; pass < passes && left; pass++) {
        if (pass) Sleep((DWORD)every_ms);
        left = 0;
        for (int i = 0; i < n; i++)
            if (!s_target_ok[ids[i]] && !(s_target_ok[ids[i]] = target_bytes_present(ids[i]))) left++;
    }
    for (int i = 0; i < n; i++)
        if (!s_target_ok[ids[i]]) log_unresolved(ids[i]);
    return !left;
}

/* The tools (hlib.h HlibTool): what a dormant start and the link start bring up for any mod, in the order the
   edition registered them, each on its own targets */
#define MAX_TOOLS 8
static const HlibTool *s_tools[MAX_TOOLS];
static int s_tool_up[MAX_TOOLS];
static int s_tool_count;

void hlib_register_tool(const HlibTool *t) {
    if (s_tool_count < MAX_TOOLS) s_tools[s_tool_count++] = t;
    else hlib_logf("tool %s NOT registered: the core holds %d (MAX_TOOLS)", t->module, MAX_TOOLS);
}

static void tools_start(const char *who, int link_start) {
    for (int i = 0; i < s_tool_count; i++) s_tool_up[i] = s_tools[i]->start(who, link_start);
}

static int tool_up(const char *module) {
    for (int i = 0; i < s_tool_count; i++)
        if (0 == lstrcmpA(s_tools[i]->module, module)) return s_tool_up[i];
    return 0;
}

void hlib_tools_stop(void) {
    for (int i = 0; i < s_tool_count; i++)
        if (s_tools[i]->stop) s_tools[i]->stop();
}

/* the link start: the edition's modules settled by hand, so modules.list names what runs */
static void mark_module(const char *name, int up) {
    int i = hlib_module_index(name);
    if (i < 0) return;
    s_module_settled[i] = 1, s_module_active[i] = up, s_module_installed[i] = up;
    if (up && core_lc_set(i, MLC_CONFIGURED)) core_lc_set(i, MLC_ACTIVE);
    hlib_logf("module %s: %s (class %s)", name, up ? "active" : "off", fc_class_name(s_module_class[i]));
    core_lc_settled(i);
}

/* The link helper's start: never a start mode, no switch button, no script table; its tools only, each on its own
   targets as the dormant start does. */
static void link_start(void) {
    core_lc_begin();
    hlib_edition()->register_modules();
    hlib_log("link helper: the live link build (no module of the helper library, no switch button, no script table)");
    if (s_safe_mode) {
        hlib_log("link helper: safe mode, nothing comes up");
        return;
    }
    tools_start("link helper", 1);
    for (int i = 0; i < s_module_count; i++) mark_module(s_modules[i]->name, tool_up(s_modules[i]->name));
    for (int i = 0; i < s_tool_count; i++)
        if (s_tools[i]->link_report) s_tools[i]->link_report();
    if (cfg_unused_count()) hlib_logf("config: %d key(s) of the ini are not read by the link helper", cfg_unused_count());
}

/* The dormant start (the start mode said so): no module, no script table, nothing written; only what the edition
   adds (the helper library's title switch button) and the tools any mod can use; the start mode's late check runs
   until it is done (the helper library: the loader's list, for an override the profile check missed), then the thread
   ends. */
static void dormant_start(void) {
    const HlibEdition *ed = hlib_edition();
    char why[256];
    if (ed->link_only) {
        link_start();
        return;
    }
    config_dormant_reason(why, sizeof(why));
    hlib_logf("dormant: %s; no module, no script table: the game runs as without the library", why);
    if (ed->dormant) ed->dormant();
    tools_start("dormant", 0);
    int unused = cfg_unused_count();
    if (unused) hlib_logf("config: %d key(s) of the ini are not read in a dormant start", unused);
    for (int s = 0; !config_late_check(s >= 300); s += 2) Sleep(2000);
}

/* The watcher's phases each run guarded: an access violation in the config reader, the mods scanner, a module's
   resolve or a report would otherwise end the game's process (an exception on a thread with no handler). */
typedef void (*Phase)(void);

static void phase_run(void *p) { ((Phase)p)(); }

static int phase(const char *name, Phase fn) { return hlib_guarded(name, phase_run, (void *)fn); }

static int s_perf; /* seconds between cost reports, 0 none */

static void ph_build(void *p) { *(int *)p = build_matches(); }
static void ph_dormant(void) { dormant_start(); }
static void ph_load_config(void) { load_config(); }
static void ph_mods_index(void) { if (!s_safe_mode) hlib_mods_index(); }
void hlib_data_replaced(void) {
    const HlibEdition *ed = hlib_edition();
    if (ed->data_replaced) ed->data_replaced();
}

static void ph_tools(void) { if (hlib_edition()->register_tools) hlib_edition()->register_tools(); }
static void ph_early(void) { if (!s_safe_mode && hlib_edition()->early) hlib_edition()->early(); } /* boot hooks, before the mod loader */
static void ph_before_report(void) { if (!s_safe_mode && hlib_edition()->before_report) hlib_edition()->before_report(); } /* the switch button names an obsolete ini key */
static void ph_digest(void) {
    cfg_report_unused();
    log_digest("of this start");
}
static void ph_after_report(void) { if (!s_safe_mode && hlib_edition()->after_report) hlib_edition()->after_report(); } /* the settings mod carries this digest */

typedef struct {
    int i, loader;
} Tick;

static void ph_tick(void *p) {
    Tick *t = (Tick *)p;
    if (!t->loader) t->loader = config_late_check(t->i >= 300);
    if (s_perf && t->i % s_perf == 0) core_perf_report(s_perf);
}

static int s_matched;

int hlib_build_matched(void) { return s_matched; }

static const CoreStartCheck *s_start_check;

void core_start_check_set(const CoreStartCheck *check) { s_start_check = check; }

/* a check that takes the start over runs with nothing of the library placed, and the start goes on dormant */
static void check_or_early(void) {
    if (s_start_check && s_start_check->wanted()) {
        core_force_dormant(s_start_check->reason);
        phase("start check", s_start_check->run);
        return;
    }
    phase("edition early", ph_early);
}

static DWORD WINAPI watcher(LPVOID p) {
    int matches = 0;
    (void)p;
    s_base = (unsigned char *)GetModuleHandleA(NULL);
    phase("documents folder", core_resolve_documents);
    hlib_log_release(); /* the lines held since the load, into the right log */
    phase("config", ph_load_config);
    s_matched = hlib_guarded("build guard", ph_build, &matches) && matches;
    phase("mode decision", core_decide_start); /* on any build: the edition's decision also repairs what a crash left */
    if (!s_matched) return 0;
    phase("edition tools", ph_tools); /* before either start brings one up */
    check_or_early();
    if (hlib_dormant()) {
        phase("dormant start", ph_dormant);
        return 0;
    }
    hlib_log("guard: build matches, polling for the target prologues");
    phase("mods index", ph_mods_index);
    phase("bring-up", resolve_and_bring_up);
    phase("mods release", hlib_mods_release);
    s_perf = s_safe_mode ? 0 : hlib_config_int("perf_log", 60);
    if (s_perf < 0 || s_perf > 3600) s_perf = 60;
    phase("edition before the report", ph_before_report);
    phase("config report", ph_digest);
    phase("edition after the report", ph_after_report);
    Tick t = {0, s_safe_mode}; /* the loader has long written its list by now; a slow one is waited for */
    for (t.i = 1;; t.i++) {   /* stay resident; hooks and ticks log their own work */
        hlib_guarded("watcher", ph_tick, &t);
        Sleep(1000);
    }
}

static LARGE_INTEGER s_load_qpc; /* DllMain's moment: the probes' timelines count from it */

double hlib_load_ms(void) {
    LARGE_INTEGER now, f;
    QueryPerformanceCounter(&now);
    QueryPerformanceFrequency(&f);
    return f.QuadPart ? (double)(now.QuadPart - s_load_qpc.QuadPart) * 1000.0 / (double)f.QuadPart : 0.0;
}

void hlib_core_start(void) {
    QueryPerformanceCounter(&s_load_qpc);
    HANDLE h = CreateThread(NULL, 0, watcher, NULL, 0, NULL);
    if (h) CloseHandle(h); /* the watcher runs on (or ends on an unknown build) without anyone waiting on it */
    else hlib_log_release();
}
