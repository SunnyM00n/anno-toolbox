/* Hook primitives: entry observers (a redirect at a function's entry, forwarding through a relay that holds the
   original opening instructions), code patches and loader-slot redirects. Only functions whose opening bytes the
   target table records and the resolver checks. A batch is all or nothing and goes in as a hot patch so no thread
   ever runs a half-written site. Start at hlib_install_entry_observers. */
#include "framework.h"
#include "targets.h"
#include "relay.h"
#include <tlhelp32.h>

#define REDIRECT_WIDTH HLIB_REDIRECT_WIDTH
#define MAX_WRITES 16
#define STOLEN_MAX 32 /* the longest opening run a site's redirect replaces */
#define MAX_THREADS 2048
#define RELAY_PAGE 0x1000
#define OP_NOP 0x90

/* the row a target was resolved on (its bytes and widths); hooks_test.c supplies rows of its own for its test sites */
#ifndef HOOK_ROW
#define HOOK_ROW(id) (&g_targets[id])
#endif

typedef struct {
    unsigned char *at;
    const unsigned char *bytes;
    int n;
    DWORD old;
    unsigned char head[2]; /* the original first two bytes, for the rollback */
} Write;

enum { WRITE_CODE, WRITE_VALUES };

/* the held threads: static, nothing is allocated while they are held (one may hold the heap's lock) */
static HANDLE s_held[MAX_THREADS];
static int s_nheld;
static CONTEXT s_ctx;
static SRWLOCK s_write_lock = SRWLOCK_INIT;

/* a page's protection put back after a write; a failure leaves it writable (nothing breaks, but it is said) */
static int protect_back(void *at, SIZE_T n, DWORD prot, int log) {
    DWORD was;
    int ok = VirtualProtect(at, n, prot, &was) != 0;
    if (!ok && log) hlib_logf("hook: a page's protection could not be put back (error %lu), it stays writable", GetLastError());
    return ok;
}

static int atomic_ok(const unsigned char *p, int n) {
    ULONG_PTR a = (ULONG_PTR)p;
    return n >= 1 && ((a & 7) + (ULONG_PTR)n <= 8 || (a & 15) + (ULONG_PTR)n <= 16);
}

/* n bytes at p as one locked store, when they lie in one aligned 8- or 16-byte block; 0 otherwise */
static int atomic_put(unsigned char *p, const unsigned char *src, int n) {
    ULONG_PTR a = (ULONG_PTR)p;
    if (!atomic_ok(p, n)) return 0;
    if ((a & 7) + (ULONG_PTR)n <= 8) {
        volatile LONG64 *q = (volatile LONG64 *)(a & ~(ULONG_PTR)7);
        LONG64 was, now;
        do {
            was = *q;
            now = was;
            memcpy((unsigned char *)&now + (a & 7), src, (size_t)n);
        } while (InterlockedCompareExchange64(q, now, was) != was);
        return 1;
    }
    LONG64 *q = (LONG64 *)(a & ~(ULONG_PTR)15);
    __declspec(align(16)) LONG64 cmp[2], now[2];
    cmp[0] = q[0], cmp[1] = q[1];
    do {
        now[0] = cmp[0], now[1] = cmp[1];
        memcpy((unsigned char *)now + (a & 15), src, (size_t)n);
    } while (!InterlockedCompareExchange128(q, now[1], now[0], cmp)); /* a miss puts the current value in cmp */
    return 1;
}

static void release_threads(void) {
    for (int i = 0; i < s_nheld; i++) {
        ResumeThread(s_held[i]);
        CloseHandle(s_held[i]);
    }
    s_nheld = 0;
}

static int rip_inside(DWORD64 rip, const Write *w, int n, int from) {
    for (int k = 0; k < n; k++)
        if (rip >= (DWORD64)(w[k].at + from) && rip < (DWORD64)(w[k].at + w[k].n)) return 1;
    return 0;
}

/* Every other thread, each suspended only long enough to read where it stands (keep 0), or all held until
   release_threads (keep 1). 0 when one stands on a byte from `from` on inside a range. *unchecked counts the threads
   whose place could not be read: refused by OpenThread or SuspendThread, no context, or past the held table (keep 1);
   a thread that ended since the snapshot is not one. */
static int check_threads(const Write *w, int n, int from, int keep, int *unchecked) {
    DWORD self = GetCurrentThreadId(), pid = GetCurrentProcessId();
    HANDLE snap = CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0);
    THREADENTRY32 te;
    int clear = 1;
    s_nheld = 0;
    *unchecked = 0;
    if (snap == INVALID_HANDLE_VALUE) return 0;
    te.dwSize = sizeof(te);
    for (BOOL more = Thread32First(snap, &te); more; more = Thread32Next(snap, &te)) {
        if (te.th32OwnerProcessID != pid || te.th32ThreadID == self) continue;
        if (keep && s_nheld >= MAX_THREADS) {
            ++*unchecked;
            continue;
        }
        HANDLE h = OpenThread(THREAD_SUSPEND_RESUME | THREAD_GET_CONTEXT, FALSE, te.th32ThreadID);
        if (!h) {
            *unchecked += GetLastError() != ERROR_INVALID_PARAMETER; /* that error: the thread is gone */
            continue;
        }
        if (SuspendThread(h) == (DWORD)-1) {
            CloseHandle(h);
            ++*unchecked;
            continue;
        }
        s_ctx.ContextFlags = CONTEXT_CONTROL;
        if (!GetThreadContext(h, &s_ctx)) ++*unchecked;
        else if (rip_inside(s_ctx.Rip, w, n, from)) clear = 0;
        if (keep) {
            s_held[s_nheld++] = h;
        } else {
            ResumeThread(h);
            CloseHandle(h);
        }
    }
    CloseHandle(snap);
    return clear;
}

static void flush(const Write *w, int n) {
    for (int k = 0; k < n; k++) FlushInstructionCache(GetCurrentProcess(), w[k].at, (SIZE_T)w[k].n);
}

/* The sites' old bytes, kept before anything is written: a fault in a write puts them back (no site is left spinning on
   its loop or half written). Each site is at most STOLEN_MAX long (write_all refuses a longer one). */
typedef unsigned char OldBytes[MAX_WRITES][STOLEN_MAX];

/* the old bytes back, whatever state the site is in. 0 when a fault stopped it (the page is gone): it logs nothing, because
   a caller may hold every other thread, and says so itself once they run. */
static int put_old(const Write *w, int n, const OldBytes old, int heads_loop) {
    static const unsigned char loop[2] = {0xEB, 0xFE};
    __try {
        if (heads_loop) { /* every head spins first, so no thread runs through a tail while it is put back */
            for (int k = 0; k < n; k++) atomic_put(w[k].at, loop, 2);
            flush(w, n);
        }
        for (int k = 0; k < n; k++)
            if (w[k].n > 2) memcpy(w[k].at + 2, old[k] + 2, (size_t)(w[k].n - 2));
        flush(w, n);
        for (int k = 0; k < n; k++) atomic_put(w[k].at, old[k], 2 < w[k].n ? 2 : w[k].n);
        flush(w, n);
    } __except (hlib_fault_filter(GetExceptionCode())) {
        return 0;
    }
    return 1;
}

/* code: each head becomes jmp $ (EB FE) atomically, so a thread that arrives waits on it; once no thread stands
   behind a head, the rest goes in, then the new heads. 0 = nothing changed (the old heads are back). */
static int hot_patch(Write *w, int n, const OldBytes old) {
    static const unsigned char loop[2] = {0xEB, 0xFE};
    int ok = 0;
    DWORD code = 0;
    for (int k = 0; k < n; k++) {
        memcpy(w[k].head, w[k].at, 2);
        atomic_put(w[k].at, loop, 2);
    }
    flush(w, n);
    int unchecked = 0, tries = 0;
    /* Nothing logs while a head is a loop: the log opens its file through a function this very write may be placing a layer
       on, and the patching thread would spin in its own loop. What is to be said is counted and said after the heads. */
    for (int attempt = 0; attempt < 200 && !ok; attempt++) {
        ok = check_threads(w, n, 1, 0, &unchecked); /* a thread on the loop itself (offset 0) is fine */
        tries = attempt + 1;
        if (!ok) Sleep(1);
    }
    if (!ok) {
        for (int k = 0; k < n; k++) atomic_put(w[k].at, w[k].head, 2);
        flush(w, n);
        if (tries > 100) hlib_log("hook: a thread still stood in a site after 100 tries");
        return 0;
    }
    __try {
        for (int k = 0; k < n; k++) memcpy(w[k].at + 2, w[k].bytes + 2, (size_t)(w[k].n - 2));
        flush(w, n);
        for (int k = 0; k < n; k++) atomic_put(w[k].at, w[k].bytes, 2);
        flush(w, n);
    } __except (code = GetExceptionCode(), hlib_fault_filter(code)) {
        int back = put_old(w, n, old, 1);
        hlib_logf("hook: a fault (code %08lx) while a code write went in, %s", code,
                  back ? "the sites are back as they were" : "the old bytes could not be put back");
        return 0;
    }
    /* heads are real again: a thread that cannot be read does not stop a hot patch (one such thread would keep every hook
       out), it is said: it may have stood inside a site when its loop went in */
    if (tries > 100) hlib_log("hook: a thread still stood in a site after 100 tries, the write went on");
    if (unchecked) hlib_logf("hook: %d thread(s) could not be checked before a code write, which went in", unchecked);
    return 1;
}

/* the fallback: every other thread held for the write, retried while one stands inside a range or one could not be
   checked (a thread that runs on while the bytes are written could execute half of them) */
static int held_patch(Write *w, int n, const OldBytes old) {
    int ok = 0, unchecked = 0;
    for (int attempt = 0; attempt < 100 && !ok; attempt++) {
        if (check_threads(w, n, 0, 1, &unchecked) && !unchecked) {
            DWORD code = 0;
            int faulted = 0, back = 0;
            __try { /* a fault must not leave the threads held */
                for (int k = 0; k < n; k++) memcpy(w[k].at, w[k].bytes, (size_t)w[k].n);
                flush(w, n);
                ok = 1;
            } __except (code = GetExceptionCode(), hlib_fault_filter(code)) {
                faulted = 1;
            }
            if (faulted) {
                back = put_old(w, n, old, 0); /* the threads are still held: nothing runs through a half-written site */
                release_threads();
                hlib_logf("hook: a fault (code %08lx) while a held code write went in, %s", code, /* logged once the threads run */
                          back ? "the sites are back as they were" : "the old bytes could not be put back");
                return 0;
            }
        }
        release_threads();
        if (!ok) Sleep(1);
    }
    if (!ok && unchecked) hlib_logf("hook: %d thread(s) could not be held for a code write, which was refused", unchecked);
    return ok;
}

/* Open every range, write the batch, restore the protections. Values (immediates whose instruction keeps its
   bounds) go in as one atomic store each, code as a hot patch. Nothing is written unless every range opened. */
static int write_all(Write *w, int n, int kind) {
    int opened = 0, ok = 0, hot = 1, values = kind == WRITE_VALUES;
    OldBytes old;
    if (n < 1 || n > MAX_WRITES) return 0;
    for (int k = 0; k < n; k++) {
        if (w[k].n > STOLEN_MAX) {
            hlib_logf("hook: a site of %d bytes is longer than a write holds (%d), nothing changed", w[k].n, STOLEN_MAX);
            return 0;
        }
        if (!atomic_ok(w[k].at, w[k].n)) values = 0;
        if (w[k].n < 2 || !atomic_ok(w[k].at, 2)) hot = 0;
    }
    if (kind == WRITE_VALUES) hot = 0; /* a value inside an instruction is no head: a loop over its first bytes would stop mid-instruction */
    /* said before the write: a start that hangs inside one (round i3-0i, start 2: the log ended after a placed hook) names it */
    hlib_logf("hook: writing %d site(s) at %p (%s)", n, (void *)w[0].at, values ? "values" : hot ? "hot patch" : "held threads");
    AcquireSRWLockExclusive(&s_write_lock); /* the protections are opened, the bytes written and the protections put back as one */
    for (; opened < n; opened++)
        if (!VirtualProtect(w[opened].at, (SIZE_T)w[opened].n, PAGE_EXECUTE_READWRITE, &w[opened].old)) break;
    if (opened == n) {
        for (int k = 0; k < n; k++) memcpy(old[k], w[k].at, (size_t)w[k].n);
        if (values) {
            DWORD code = 0;
            __try {
                for (int k = 0; k < n; k++) atomic_put(w[k].at, w[k].bytes, w[k].n);
                flush(w, n);
                ok = 1;
            } __except (code = GetExceptionCode(), hlib_fault_filter(code)) {
                for (int k = 0; k < n; k++) atomic_put(w[k].at, old[k], w[k].n); /* a batch is all or nothing, no torn value */
                hlib_logf("hook: a fault (code %08lx) while a value write went in, the old values are back", code);
            }
        } else if (hot) {
            ok = hot_patch(w, n, old);
        } else {
            hlib_log("hook: a site's head cannot be stored atomically, the other threads are held for the write");
            ok = held_patch(w, n, old);
        }
    }
    /* reverse order: of two sites in one page the later one saw the page already writable, so the first one's record
       (the page's true protection) must be put back last */
    int stuck = 0;
    for (int k = opened - 1; k >= 0; k--) stuck += !protect_back(w[k].at, (SIZE_T)w[k].n, w[k].old, 0);
    ReleaseSRWLockExclusive(&s_write_lock);
    if (stuck) hlib_logf("hook: %d site(s) kept a writable page (the protection could not be put back)", stuck);
    if (opened < n) hlib_log("hook: a site could not be opened, nothing changed");
    else if (!ok) hlib_log("hook: a thread stayed inside a site, nothing changed");
    return ok;
}

/* A relay whose stolen bytes end in a call is a frame while that callee runs; its unwind data comes from the
   function's own (relay.h). Laid out in the upper half of the batch's page. */
#define UNWIND_AT 0x800

static int relay_unwind(unsigned char *out, const unsigned char *site, int call_off) {
    DWORD64 base = 0;
    PRUNTIME_FUNCTION f = RtlLookupFunctionEntry((DWORD64)site, &base, NULL);
    if (!f || base + f->BeginAddress != (DWORD64)site) return 0;
    return hlib_relay_unwind(out, (const unsigned char *)(base + f->UnwindData), call_off);
}

/* registers the relays' unwind data for the entries with a call; *table is what to delete again, 0 none */
static int relay_unwind_all(unsigned char *page, const HlibEntry *entries, int count, PRUNTIME_FUNCTION *table) {
    PRUNTIME_FUNCTION rf = (PRUNTIME_FUNCTION)(page + UNWIND_AT);
    unsigned char *infos = page + UNWIND_AT + 16 * sizeof(RUNTIME_FUNCTION);
    int n = 0, missing = 0;
    *table = NULL;
    for (int i = 0; i < count; i++) {
        int id = entries[i].target, call = HOOK_ROW(id)->call_off;
        if (!call) continue;
        if (!relay_unwind(infos + n * HLIB_UNWIND_SIZE, (const unsigned char *)hlib_target(id), call)) {
            missing++;
            continue;
        }
        rf[n].BeginAddress = (DWORD)(i * HLIB_RELAY_SIZE);
        rf[n].EndAddress = (DWORD)(i * HLIB_RELAY_SIZE + HLIB_RELAY_CALL_END(call));
        rf[n].UnwindData = (DWORD)(infos + n * HLIB_UNWIND_SIZE - page);
        n++;
    }
    if (n && RtlAddFunctionTable(rf, (DWORD)n, (DWORD64)page)) *table = rf;
    if (missing || (n && !*table))
        hlib_logf("hook: %d relay(s) with a call have no unwind data (an exception thrown through them would not unwind)",
                   missing + (*table ? 0 : n));
    return n;
}

/* the site still holds the bytes the target was resolved on: another hooker (an overlay) may have patched it since
   the resolution pass, and a relay would copy its jump to another address */
static int site_unchanged(int id) {
    const HlibTarget *t = HOOK_ROW(id);
    const unsigned char *site = (const unsigned char *)hlib_target(id);
    return site && t->verify_len <= (int)sizeof(t->verify) && 0 == memcmp(site, t->verify, (size_t)t->verify_len);
}

/* one batch's relays: a page of its own (a page already in use is never made writable again) and the unwind table of
   those that end in a call */
typedef struct {
    unsigned char *page;
    PRUNTIME_FUNCTION table;
    unsigned char code[MAX_WRITES][STOLEN_MAX]; /* each site's new bytes */
    Write w[MAX_WRITES];
} Relays;

static void relays_free(Relays *r) {
    if (r->table) RtlDeleteFunctionTable(r->table);
    if (r->page) VirtualFree(r->page, 0, MEM_RELEASE);
    r->table = NULL;
    r->page = NULL;
}

/* every entry's target ready, its stolen bytes fit a relay and its site as resolved; 0 logged */
static int batch_ok(const HlibEntry *entries, int count) {
    if (count < 1 || count > MAX_WRITES || count * HLIB_RELAY_SIZE > UNWIND_AT) {
        hlib_log("hook: too many entries for one batch, nothing placed");
        return 0;
    }
    for (int i = 0; i < count; i++) {
        int id = entries[i].target;
        if (!hlib_target_ok(id) || !HOOK_ROW(id)->is_entry_hook || HOOK_ROW(id)->verify_len < REDIRECT_WIDTH ||
            HOOK_ROW(id)->verify_len > STOLEN_MAX) {
            hlib_log("hook: a target is not ready, nothing placed");
            return 0;
        }
        if (!hlib_relay_fits(HOOK_ROW(id)->verify_len, HOOK_ROW(id)->call_off)) {
            hlib_logf("hook: %s: the stolen prefix and its call do not fit a relay, nothing placed", g_target_names[id]);
            return 0;
        }
        if (!site_unchanged(id)) {
            hlib_logf("hook: %s: the site's bytes changed since it was resolved (another hook?), nothing placed",
                       g_target_names[id]);
            return 0;
        }
    }
    return 1;
}

/* the page of relays made and executable, and each site's redirect prepared; 0 logged, nothing kept */
static int relays_build(Relays *r, const HlibEntry *entries, int count) {
    DWORD old;
    r->table = NULL;
    r->page = (unsigned char *)VirtualAlloc(NULL, RELAY_PAGE, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    if (!r->page) {
        hlib_log("hook: relay allocation failed, nothing placed");
        return 0;
    }
    for (int i = 0; i < count; i++) {
        int id = entries[i].target, stolen = HOOK_ROW(id)->verify_len;
        unsigned char *site = (unsigned char *)hlib_target(id);
        hlib_build_relay(r->page + i * HLIB_RELAY_SIZE, site, stolen, HOOK_ROW(id)->call_off);
        hlib_abs_jump(r->code[i], entries[i].observer);
        for (int b = REDIRECT_WIDTH; b < stolen; b++) r->code[i][b] = OP_NOP;
        r->w[i].at = site;
        r->w[i].bytes = r->code[i];
        r->w[i].n = stolen;
    }
    relay_unwind_all(r->page, entries, count, &r->table);
    if (!VirtualProtect(r->page, RELAY_PAGE, PAGE_EXECUTE_READ, &old)) {
        hlib_log("hook: relay protect failed, nothing placed");
        relays_free(r);
        return 0;
    }
    FlushInstructionCache(GetCurrentProcess(), r->page, RELAY_PAGE);
    return 1;
}

/* the sites written, all or nothing; the originals are set before the jumps go in (an observer may run the moment its
   site is written) and put back with the page freed when the write fails */
static int relays_publish(Relays *r, const HlibEntry *entries, int count) {
    void *prev[MAX_WRITES];
    for (int i = 0; i < count; i++) {
        prev[i] = *entries[i].original;
        *entries[i].original = r->page + i * HLIB_RELAY_SIZE;
    }
    if (write_all(r->w, count, WRITE_CODE)) return 1;
    for (int i = 0; i < count; i++) *entries[i].original = prev[i];
    relays_free(r);
    return 0;
}

int hlib_install_entry_observers(const HlibEntry *entries, int count) {
    Relays r;
    if (!batch_ok(entries, count) || !relays_build(&r, entries, count) || !relays_publish(&r, entries, count)) return 0;
    hlib_logf("hook: %d entry observer(s) placed", count);
    return 1;
}

/* An inline layer on a function outside the game (a system export): its opening instructions, whole and movable, go
   into a relay that jumps back behind them; the redirect replaces them. mine calls *next once. */
int hlib_system_layer_fits(const void *site) { return site && hlib_movable_prefix((const unsigned char *)site) != 0; }

int hlib_system_layer(void *site, void *mine, void **next, const char *what) {
    unsigned char *at = (unsigned char *)site, code[32];
    int stolen = hlib_system_layer_fits(site) ? hlib_movable_prefix(at) : 0;
    DWORD old;
    if (!stolen || !hlib_relay_fits(stolen, 0)) {
        hlib_logf("hook: %s: its opening cannot be moved, no layer", what);
        return 0;
    }
    unsigned char *pad = (unsigned char *)VirtualAlloc(NULL, RELAY_PAGE, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    if (!pad) return 0;
    hlib_build_relay(pad, at, stolen, 0);
    if (!VirtualProtect(pad, RELAY_PAGE, PAGE_EXECUTE_READ, &old)) {
        VirtualFree(pad, 0, MEM_RELEASE);
        return 0;
    }
    FlushInstructionCache(GetCurrentProcess(), pad, RELAY_PAGE);
    hlib_abs_jump(code, mine);
    for (int b = REDIRECT_WIDTH; b < stolen; b++) code[b] = OP_NOP;
    *next = pad; /* before the jump goes in: the layer may run the moment it is written */
    Write w = {at, code, stolen, 0, {0, 0}};
    if (write_all(&w, 1, WRITE_CODE)) return 1;
    *next = NULL;
    VirtualFree(pad, 0, MEM_RELEASE);
    return 0;
}

/* The same for a slot found at run time (an entry of a live object's vtable). The slot goes in only if it still holds
   what was read, as hlib_slot_chain_wrap does: another hook may write it at the same time. *previous is set before
   the store (the replacement may run at once) and put back when the store fails. */
int hlib_redirect_slot_at(void **slot, void *replacement, void **previous) {
    if (!slot) return 0;
    DWORD old;
    if (!VirtualProtect(slot, sizeof(void *), PAGE_READWRITE, &old)) return 0;
    void *was = *slot, *kept = previous ? *previous : NULL;
    if (previous) *previous = was;
    int ok = InterlockedCompareExchangePointer(slot, replacement, was) == was;
    if (!ok && previous) *previous = kept;
    protect_back(slot, sizeof(void *), old, 1);
    if (!ok) hlib_log("hook: a slot changed while it was redirected (another hook?), left as it is");
    return ok;
}

/* Chained slots (slotchain_logic.h): the module that holds an address, and whether an address is its code */
static HMODULE module_of(const void *at) {
    HMODULE m = NULL;
    DWORD how = GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT;
    return at && GetModuleHandleExW(how, (LPCWSTR)at, &m) ? m : NULL;
}

static const IMAGE_NT_HEADERS64 *image_headers(HMODULE m) {
    const unsigned char *base = (const unsigned char *)m;
    const IMAGE_NT_HEADERS64 *nt = (const IMAGE_NT_HEADERS64 *)(base + ((const IMAGE_DOS_HEADER *)base)->e_lfanew);
    return nt->Signature == IMAGE_NT_SIGNATURE && nt->OptionalHeader.Magic == IMAGE_NT_OPTIONAL_HDR64_MAGIC ? nt : NULL;
}

static int in_code(HMODULE m, const void *at) {
    const IMAGE_NT_HEADERS64 *nt = m && at ? image_headers(m) : NULL;
    const IMAGE_SECTION_HEADER *s = nt ? IMAGE_FIRST_SECTION(nt) : NULL;
    ULONG_PTR rva = (ULONG_PTR)at - (ULONG_PTR)m;
    for (int i = 0; nt && i < nt->FileHeader.NumberOfSections; i++)
        if ((s[i].Characteristics & IMAGE_SCN_MEM_EXECUTE) && rva >= s[i].VirtualAddress && rva < s[i].VirtualAddress + s[i].Misc.VirtualSize)
            return 1;
    return 0;
}

static int read_at(HANDLE f, LONGLONG at, void *out, DWORD n) {
    LARGE_INTEGER to;
    DWORD got = 0;
    to.QuadPart = at;
    return SetFilePointerEx(f, to, NULL, FILE_BEGIN) && ReadFile(f, out, n, &got, NULL) && got == n;
}

/* The slot's value in the module's file, moved by the module's load offset: what the loader put there before any hook
   changed it. NULL when the file cannot be read or the slot lies in no section the file holds. */
static void *slot_in_file(HMODULE m, void *const *slot) {
    const IMAGE_NT_HEADERS64 *nt = image_headers(m);
    const IMAGE_SECTION_HEADER *s = nt ? IMAGE_FIRST_SECTION(nt) : NULL;
    ULONG_PTR rva = (ULONG_PTR)slot - (ULONG_PTR)m;
    LONGLONG at = -1;
    for (int i = 0; nt && i < nt->FileHeader.NumberOfSections; i++)
        if (rva >= s[i].VirtualAddress && rva + sizeof(void *) <= s[i].VirtualAddress + s[i].SizeOfRawData)
            at = (LONGLONG)s[i].PointerToRawData + (LONGLONG)(rva - s[i].VirtualAddress);
    wchar_t path[MAX_PATH];
    DWORD len = GetModuleFileNameW(m, path, MAX_PATH);
    if (at < 0 || !len || len >= MAX_PATH) return NULL;
    HANDLE f = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_DELETE, NULL, OPEN_EXISTING, 0, NULL);
    if (f == INVALID_HANDLE_VALUE) return NULL;
    IMAGE_DOS_HEADER dos;
    IMAGE_NT_HEADERS64 file_nt;
    ULONGLONG value = 0;
    int ok = read_at(f, 0, &dos, sizeof dos) && dos.e_magic == IMAGE_DOS_SIGNATURE && read_at(f, dos.e_lfanew, &file_nt, sizeof file_nt) &&
             file_nt.Signature == IMAGE_NT_SIGNATURE && file_nt.OptionalHeader.Magic == IMAGE_NT_OPTIONAL_HDR64_MAGIC &&
             read_at(f, at, &value, sizeof value);
    CloseHandle(f);
    ULONGLONG preferred = ok ? file_nt.OptionalHeader.ImageBase : 0;
    if (!ok || value < preferred || value - preferred >= nt->OptionalHeader.SizeOfImage) return NULL;
    return (unsigned char *)m + (value - preferred);
}

static const char *module_name(const void *at, char *out, int cap) {
    char path[MAX_PATH];
    HMODULE m = module_of(at);
    DWORD len = m ? GetModuleFileNameA(m, path, MAX_PATH) : 0;
    const char *name = len && len < MAX_PATH ? path : "no module";
    for (const char *c = name; len && *c; c++)
        if (*c == '\\' || *c == '/') name = c + 1;
    lstrcpynA(out, name, cap);
    return out;
}

/* 1 when the owner's function fn starts with a jump that lands outside owner: another module patched it in place, so
   calling it leads into that module (named in by, "no module" for allocated code) and from there back through the
   slot. A jump that stays inside owner (a thunk of its own) is the owner's code. */
static int patched_by(HMODULE owner, const void *fn, char *by, int cap) {
    const unsigned char *land = NULL;
    __try {
        land = hlib_slot_chain_landing((const unsigned char *)fn);
    } __except (hlib_fault_filter(GetExceptionCode())) {
        land = NULL;
    }
    if (land && module_of(land) == owner) return 0;
    if (land) module_name(land, by, cap);
    else lstrcpynA(by, "an unreadable run of jumps", cap);
    return 1;
}

/* the layer registry's answer for a slot it redirected itself, set once it placed one (layer.c) */
static void *(*s_layer_original)(void *const *slot);
void hlib_slot_chain_knows(void *(*original_of)(void *const *slot)) { s_layer_original = original_of; }

int hlib_slot_chain_wrap(HlibSlotChain *c, void **slot, void *mine, const char *what) {
    char held_by[64], owner_name[64], into[64];
    if (!slot) return 0;
    void *current = *slot, *real = NULL;
    HMODULE owner = module_of(slot);
    DWORD old;
    void *layered = owner && s_layer_original ? s_layer_original(slot) : NULL;
    if (owner && in_code(owner, current)) real = current;
    else if (layered) real = layered; /* a slot layer's: on record, no need to read the file */
    else if (owner && current != mine) real = slot_in_file(owner, slot);
    if (real && !in_code(owner, real)) real = NULL;
    int plan = hlib_slot_chain_plan(c, current, mine, real, real && patched_by(owner, real, into, sizeof into));
    if (plan == HLIB_CHAIN_OURS) return 1;
    if (plan == HLIB_CHAIN_NO_OWNER) {
        hlib_logf("hook: %s: the slot is held by %s and its owner's own function was not found; left alone", what,
                  module_name(current, held_by, sizeof held_by));
        return 0;
    }
    if (plan == HLIB_CHAIN_PATCHED) {
        hlib_logf("hook: %s: %s's own function is patched in place to jump into %s, so every call through the slot leads there "
                  "and back; left alone", what, module_name(real, owner_name, sizeof owner_name), into);
        return 0;
    }
    /* the slot goes in only if it still holds what was planned with: another hook may write it at the same time */
    int is_open = VirtualProtect(slot, sizeof(void *), PAGE_READWRITE, &old);
    int ok = is_open && InterlockedCompareExchangePointer(slot, mine, current) == current;
    if (is_open) protect_back(slot, sizeof(void *), old, 1);
    if (!ok) {
        c->next = NULL, c->real = NULL;
        hlib_logf("hook: %s: the slot could not be wrapped (it changed while it was, or its page is locked)", what);
        return 0;
    }
    if (current != real)
        hlib_logf("hook: %s: the slot was hooked before ours (by %s); ours calls that hook, and a re-entry calls %s's own function",
                  what, module_name(current, held_by, sizeof held_by), module_name(real, owner_name, sizeof owner_name));
    return 1;
}

/* Code patches for the few places a module must change a value or a sequence inside a function (ordinary
   code only, checked against the recorded bytes like every target): bytes at an offset into each target, all
   in one batch, or a jump to our stub over a whole-instruction run of the target's width. */
int hlib_patch_bytes(const HlibPatch *patches, int count) {
    Write w[MAX_WRITES];
    if (count < 1 || count > MAX_WRITES) return 0;
    for (int i = 0; i < count; i++) {
        const HlibPatch *p = &patches[i];
        unsigned char *site = (unsigned char *)hlib_target(p->target);
        if (!site || p->offset < 0 || p->n <= 0 || p->offset + p->n > HOOK_ROW(p->target)->verify_len) {
            hlib_log("hook: a patch site is not ready, nothing changed");
            return 0;
        }
        if (!site_unchanged(p->target)) {
            hlib_logf("hook: %s: the site's bytes changed since it was resolved (another hook?), nothing changed",
                      g_target_names[p->target]);
            return 0;
        }
        w[i].at = site + p->offset;
        w[i].bytes = (const unsigned char *)p->bytes;
        w[i].n = p->n;
    }
    return write_all(w, count, WRITE_VALUES);
}

int hlib_patch_jump(int target, void *to, void **back) {
    unsigned char *site = (unsigned char *)hlib_target(target);
    int width = site ? HOOK_ROW(target)->verify_len : 0;
    unsigned char code[32];
    if (!site || width < REDIRECT_WIDTH || width > (int)sizeof(code)) {
        hlib_log("hook: a jump site is not ready, nothing changed");
        return 0;
    }
    if (!site_unchanged(target)) {
        hlib_logf("hook: %s: the site's bytes changed since it was resolved, nothing changed", g_target_names[target]);
        return 0;
    }
    hlib_abs_jump(code, to);
    for (int b = REDIRECT_WIDTH; b < width; b++) code[b] = OP_NOP;
    if (back) *back = site + width;
    Write w = {site, code, width, 0, {0, 0}};
    return write_all(&w, 1, WRITE_CODE);
}

/* Jump thunks: a 5-byte `jmp rel32` of ordinary code has no room for a redirect, so its rel32 is re-pointed at a
   relay (`jmp [rip]` to our function) on a page within 2 GB of it; the old target stays untouched and becomes next.
   The rel32 goes in as one locked store, and the old one goes back the same way (hlib_thunks_restore). */
#define THUNK_MAX 16
#define THUNK_REACH 0x7ff00000LL
#define THUNK_RELAY 16 /* a relay's jmp [rip] and address, rounded up */
typedef struct {
    unsigned char *site;
    int32_t old_rel;
} Thunk;
static Thunk s_thunks[THUNK_MAX];
static int s_nthunks, s_thunk_used;
static unsigned char *s_thunk_page;

/* a free page within reach of site, from the lowest free region in range upward; 0 none */
static unsigned char *page_near(const unsigned char *site) {
    SYSTEM_INFO si;
    GetSystemInfo(&si);
    ULONG_PTR gran = si.dwAllocationGranularity, lo = (ULONG_PTR)site > THUNK_REACH ? (ULONG_PTR)site - THUNK_REACH : gran;
    ULONG_PTR hi = (ULONG_PTR)site + THUNK_REACH;
    MEMORY_BASIC_INFORMATION mbi;
    for (ULONG_PTR at = (lo + gran - 1) & ~(gran - 1); at < hi && VirtualQuery((void *)at, &mbi, sizeof(mbi));) {
        ULONG_PTR start = ((ULONG_PTR)mbi.BaseAddress + gran - 1) & ~(gran - 1), end = (ULONG_PTR)mbi.BaseAddress + mbi.RegionSize;
        if (mbi.State == MEM_FREE && start + RELAY_PAGE <= end && start + RELAY_PAGE <= hi) {
            /* executable and writable for good: a page of live relays is never made non-executable, even for a moment */
            void *p = VirtualAlloc((void *)start, RELAY_PAGE, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
            if (p) return (unsigned char *)p;
        }
        at = end > at ? end : at + gran;
    }
    return NULL;
}

int hlib_thunk_retarget(int target, void *fn, void **next) {
    unsigned char *site = (unsigned char *)hlib_target(target);
    int32_t rel;
    const HlibTarget *row = HOOK_ROW(target);
    if (!site || row->verify_len < 5 || row->verify[0] != 0xE9 || !atomic_ok(site + 1, 4) || s_nthunks >= THUNK_MAX) {
        hlib_log("hook: a thunk site is not a jump this primitive can re-point, nothing changed");
        return 0;
    }
    /* the whole jump as it was resolved: one re-pointed since (another hook) would make its new target our next */
    if (!site_unchanged(target)) {
        hlib_logf("hook: %s: the thunk's bytes changed since it was resolved (another hook?), nothing changed",
                  g_target_names[target]);
        return 0;
    }
    if (!s_thunk_page || s_thunk_used + THUNK_RELAY > RELAY_PAGE ||
        (LONG64)(s_thunk_page - site) > THUNK_REACH || (LONG64)(site - s_thunk_page) > THUNK_REACH) {
        if ((s_thunk_page = page_near(site)) == NULL) {
            hlib_log("hook: no page within reach of a thunk, nothing changed");
            return 0;
        }
        s_thunk_used = 0;
    }
    unsigned char *relay = s_thunk_page + s_thunk_used;
    hlib_abs_jump(relay, fn);
    FlushInstructionCache(GetCurrentProcess(), relay, HLIB_REDIRECT_WIDTH);
    memcpy(&rel, site + 1, sizeof(rel));
    int32_t now = (int32_t)(relay - (site + 5));
    void *prev = *next;
    *next = site + 5 + rel; /* set before the store: fn may run the moment the thunk points at it */
    Write w = {site + 1, (const unsigned char *)&now, 4, 0, {0, 0}};
    if (!write_all(&w, 1, WRITE_VALUES)) {
        *next = prev;
        return 0;
    }
    s_thunk_used += THUNK_RELAY;
    s_thunks[s_nthunks].site = site;
    s_thunks[s_nthunks++].old_rel = rel;
    return 1;
}

int hlib_thunks_restore(void) {
    int n = 0;
    for (int i = s_nthunks - 1; i >= 0; i--) {
        Write w = {s_thunks[i].site + 1, (const unsigned char *)&s_thunks[i].old_rel, 4, 0, {0, 0}};
        n += write_all(&w, 1, WRITE_VALUES);
    }
    s_nthunks = 0;
    return n; /* the relays stay: a thread may still be on its way through one */
}
