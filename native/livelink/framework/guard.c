/* The SEH guard: hlib_fault_filter (what is a fault and what passes on) and hlib_guarded, which runs a call so that a
   fault is logged (once in a while per site) and a scope or acting participant switched inside comes back. Start at
   hlib_guarded; guard_test.c covers it. */
#include "core_int.h"
#include "faultfilter_logic.h"
#include "framework.h"
#include "targets.h"
#include "util.h"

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

static const char s_inside_proxy; /* an address inside this library, for the module lookup */

static void fault_where(const FaultNote *n, char *out, int cap) {
    HMODULE self = NULL;
    GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, &s_inside_proxy,
                       &self);
    HMODULE in = NULL;
    GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                       (LPCSTR)n->pc, &in);
    unsigned char *pc = (unsigned char *)n->pc;
    int at;
    if (hlib_in_image(pc)) /* as the file's own address */
        at = hlib_format(out, cap, " at image 0x%llX", hlib_exe_addr(pc));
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

typedef struct {
    void (*fn)(int arg);
    int arg;
} StepCall;

static void step_run(void *ctx) {
    const StepCall *c = (const StepCall *)ctx;
    c->fn(c->arg);
}

int hlib_guard_each(const HlibGuardStep *steps, int n, int arg) {
    int faults = 0;
    for (int i = 0; i < n; i++) {
        StepCall c = {steps[i].fn, arg};
        if (!hlib_guarded(steps[i].name, step_run, &c)) faults++;
    }
    return faults;
}

int hlib_guarded(const char *site, HlibThunk fn, void *ctx) {
    HlibScope sc;
    FaultNote note = {0};
    int saved = hlib_scope_save(&sc);
    uint32_t acting = hlib_current_participant(); /* 0 is a participant to put back too; no block: the set does nothing */
    __try {
        __try {
            fn(ctx);
        } __finally {
            if (AbnormalTermination()) { /* a scope or acting participant switched inside comes back */
                if (saved) hlib_scope_leave(&sc);
                hlib_set_participant(acting);
            }
        }
        return 1;
    } __except (fault_note(GetExceptionInformation(), &note)) {
        char where[96];
        fault_where(&note, where, sizeof(where));
        hlib_log_every(fault_rate(site), FAULT_LOG_MS, "fault in %s (exception 0x%08lX%s)", site, GetExceptionCode(), where);
        return 0;
    }
}
