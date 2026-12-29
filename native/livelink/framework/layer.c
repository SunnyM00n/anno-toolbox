/* The layer registry: every module's layers around engine calls and its few patches, in one table. The first layer
   on a target places the entry redirect (hooks.c); a later one, of any module, is spliced in behind the innermost
   (it calls on what that layer called, that layer now calls it), so one target carries several modules' layers in
   the order they came and the original runs once. A layer that may leave the original out, and every patch, carries
   its kind and why: logged when placed, listed in the start's report. Slots of class tables go in as a batch of
   their own (hlib_slot_layers). */
#include "framework.h"
#include "layercount_logic.h"
#include "targets.h"
#include "guardedread.h"

#define LY_MAX LCNT_MAX_ROWS
#define LY_BATCH 16
#define LY_SLOT_BATCH 64

enum { PLACED_LAYER, PLACED_JUMP, PLACED_BYTES, PLACED_THUNK, PLACED_SLOT };

typedef struct {
    const char *owner, *why;
    int target, kind, placed;
    void *fn;
    void **next;
    /* a slot's row only: where the slot is, the module that placed it, whether its original is back in it */
    void **slot;
    unsigned offset;
    int module, withdrawn;
    /* target_check=live: what the engine is given instead of fn (a stub that counts the entry), and the counters (index
       + 1, 0 none): entered for this row, forwarded on the row that first took the target */
    void *placed_fn;
    int entered_ctr, forwarded_ctr;
} Row;

static Row s_rows[LY_MAX];
static int s_nrows;
static SRWLOCK s_lock = SRWLOCK_INIT;

static const char *kind_name(int k) {
    static const char *const names[] = {"?", "before", "after", "around", "replaces", "skips"};
    return k >= HLIB_BEFORE && k <= HLIB_SKIPS ? names[k] : names[0];
}
static const char *placed_name(int p) {
    static const char *const names[] = {"layer", "jump", "bytes", "thunk", "slot"};
    return names[p];
}
static int splices(int p) { return p == PLACED_LAYER || p == PLACED_THUNK; } /* a later layer goes in behind it */

/* the innermost layer on a target so far, -1 none; whether a patch sits on it */
static int innermost(int target) {
    for (int i = s_nrows - 1; i >= 0; i--)
        if (s_rows[i].target == target && splices(s_rows[i].placed)) return i;
    return -1;
}
static int patched(int target) {
    for (int i = 0; i < s_nrows; i++)
        if (s_rows[i].target == target && !splices(s_rows[i].placed) && s_rows[i].placed != PLACED_SLOT) return 1;
    return 0;
}

/* NULL when the batch may go in, else why not */
static const char *check(const Row *in, int n) {
    if (n < 1 || n > LY_BATCH) return "a batch holds 1 to 16 rows";
    if (s_nrows + n > LY_MAX) return "the layer table is full";
    for (int i = 0; i < n; i++) {
        const Row *r = &in[i];
        if (r->target < 0 || r->target >= T_COUNT) return "an unknown target";
        if (r->kind < HLIB_BEFORE || r->kind > HLIB_SKIPS) return "a row without its kind";
        if (!r->fn || (splices(r->placed) && !r->next)) return "a layer without its function or next";
        if (r->kind >= HLIB_REPLACES && (!r->why || !r->why[0])) return "a replace or skip without its reason";
        if (patched(r->target)) return "a target that carries a patch";
        if (!splices(r->placed) && innermost(r->target) >= 0) return "a patch on a target that carries a layer";
        for (int t = 0; t < s_nrows; t++)
            if (s_rows[t].target == r->target && s_rows[t].fn == r->fn) return "the same layer twice";
        for (int j = 0; j < i; j++)
            if (in[j].target == r->target && (!splices(r->placed) || !splices(in[j].placed) || in[j].fn == r->fn))
                return "one target twice in a batch";
    }
    return NULL;
}

static void declare(const Row *r) {
    if (r->kind >= HLIB_REPLACES || r->placed != PLACED_LAYER)
        hlib_logf("layers: %s %s %s %s (%s)", r->owner, placed_name(r->placed), kind_name(r->kind),
                   g_target_names[r->target], r->why ? r->why : "no reason given");
}

/* Counting (target_check=live, design 4.2): the engine is given a stub that counts the entry and jumps to the layer, and the
   first layer's next goes through one that counts what reaches the original. Stubs and counters are one allocation, so
   the counters are always in reach of the stubs; it is never freed. All of it under the lock. */
#define POOL_SIZE 65536
#define POOL_COUNTERS 32768 /* the counters start here: entered by row, forwarded by LY_MAX + the first row */
#ifndef LY_STUB_CAP
#define LY_STUB_CAP (POOL_COUNTERS / LCNT_STUB_BYTES)
#endif
#ifndef LY_ALLOC
#define LY_ALLOC VirtualAlloc
#endif

/* the pool holds every stub two rows can need, the counters are page aligned, and the stub's rel32 reaches them */
typedef char pool_holds_the_counters[2 * LY_MAX * 8 <= POOL_SIZE - POOL_COUNTERS ? 1 : -1];
typedef char pool_counters_are_page_aligned[POOL_COUNTERS % 4096 == 0 ? 1 : -1];
typedef char pointers_are_eight_bytes[sizeof(void *) == 8 ? 1 : -1];

static int s_counting, s_nstubs;
static unsigned char *s_pool;
static volatile LONG64 s_hits[T_COUNT];

void hlib_layers_counting(int on) { s_counting = on; }

void hlib_hit(int target) {
    if (s_counting && target >= 0 && target < T_COUNT) InterlockedIncrement64(&s_hits[target]);
}

int hlib_hits_read(uint64_t *out, int cap) {
    int n = cap < T_COUNT ? cap : T_COUNT;
    for (int i = 0; i < n; i++) out[i] = (uint64_t)s_hits[i];
    return n;
}

static volatile LONG64 *counter(int index) { return (volatile LONG64 *)(s_pool + POOL_COUNTERS) + index; }

/* the stubs' half executable and read-only, the counters' half writable and never executable; NULL when memory is short */
static unsigned char *pool_open(void) {
    unsigned char *p = (unsigned char *)LY_ALLOC(NULL, POOL_SIZE, MEM_RESERVE, PAGE_NOACCESS);
    if (!p) return NULL;
    if (VirtualAlloc(p, POOL_COUNTERS, MEM_COMMIT, PAGE_EXECUTE_READ) &&
        VirtualAlloc(p + POOL_COUNTERS, POOL_SIZE - POOL_COUNTERS, MEM_COMMIT, PAGE_READWRITE))
        return p;
    VirtualFree(p, 0, MEM_RELEASE);
    return NULL;
}

/* a stub that counts and goes to target; NULL when counting cannot be set up (the caller then goes uncounted). Its page
   goes to read-write-execute for the write and back to read-execute: never non-executable, other stubs on it may run. */
static void *make_stub(void *target, int index) {
    DWORD old;
    if (!s_pool) s_pool = pool_open();
    if (!s_pool || s_nstubs >= LY_STUB_CAP) return NULL;
    unsigned char *at = s_pool + s_nstubs * LCNT_STUB_BYTES, *page = s_pool + (size_t)(at - s_pool) / 4096 * 4096;
    if (!VirtualProtect(page, 4096, PAGE_EXECUTE_READWRITE, &old)) return NULL;
    int ok = lcnt_stub(at, (const void *)counter(index), target);
    VirtualProtect(page, 4096, PAGE_EXECUTE_READ, &old);
    if (!ok) return NULL;
    FlushInstructionCache(GetCurrentProcess(), at, LCNT_STUB_BYTES);
    s_nstubs++;
    return at;
}
/* what the engine or the layer in front calls for this row */
static void *ours(const Row *r) { return r->placed_fn ? r->placed_fn : r->fn; }

/* row at index idx: its entry counted; is_first: it places the site of its target, so it also counts what is forwarded */
static void arm(Row *r, int idx, int is_first) {
    r->placed_fn = NULL;
    r->entered_ctr = r->forwarded_ctr = 0;
    if (!s_counting || !splices(r->placed)) return;
    void *stub = make_stub(r->fn, idx);
    if (!stub) {
        hlib_logf("layers: counting: no stub for a layer of %s, it runs uncounted", r->owner);
        return;
    }
    r->placed_fn = stub;
    r->entered_ctr = idx + 1;
    if (is_first) r->forwarded_ctr = LY_MAX + idx + 1;
}

/* the first layer's next (the relay) goes through a counting stub; what a later layer takes as its next is that stub */
static void count_forwarded(Row *r) {
    if (!r->forwarded_ctr) return;
    void *stub = make_stub(*r->next, r->forwarded_ctr - 1);
    if (stub) InterlockedExchangePointer((void *volatile *)r->next, stub);
    else r->forwarded_ctr = 0;
}

/* the batch's first row on a target no layer holds yet places the site */
static int places_site(const Row *in, int i) {
    if (innermost(in[i].target) >= 0) return 0;
    for (int j = 0; j < i; j++)
        if (in[j].target == in[i].target) return 0;
    return 1;
}

int hlib_layers(const char *owner, const HlibLayer *layers, int count) {
    Row rows[LY_BATCH];
    HlibEntry entries[LY_BATCH];
    int site[LY_BATCH], ne = 0, ok = 0;
    if (count < 1 || count > LY_BATCH) {
        hlib_logf("layers: %s: a batch holds 1 to 16 layers, nothing placed", owner);
        return 0;
    }
    for (int i = 0; i < count; i++) {
        Row r = {owner, layers[i].why, layers[i].target, layers[i].kind, PLACED_LAYER, layers[i].fn, layers[i].next};
        rows[i] = r;
    }
    AcquireSRWLockExclusive(&s_lock);
    const char *bad = check(rows, count);
    int stubs = s_nstubs; /* a refused install gives its stubs back */
    if (!bad) {
        for (int i = 0; i < count; i++) {
            site[i] = places_site(rows, i);
            arm(&rows[i], s_nrows + i, site[i]);
            if (site[i]) {
                HlibEntry e = {rows[i].target, ours(&rows[i]), rows[i].next};
                entries[ne++] = e;
            }
        }
        ok = !ne || hlib_install_entry_observers(entries, ne);
        if (!ok) s_nstubs = stubs;
        for (int i = 0; ok && i < count; i++) {
            if (site[i]) count_forwarded(&rows[i]);
            else { /* behind the innermost: its next first, then the innermost calls it */
                void **prev = s_rows[innermost(rows[i].target)].next;
                *rows[i].next = *prev;
                InterlockedExchangePointer((void *volatile *)prev, ours(&rows[i]));
            }
            s_rows[s_nrows++] = rows[i];
            declare(&rows[i]);
        }
    }
    ReleaseSRWLockExclusive(&s_lock);
    if (bad) hlib_logf("layers: %s: %s, nothing placed", owner, bad);
    return ok;
}

/* one layer on a jump thunk: the first re-points the thunk (hooks.c), a later one is spliced in behind the innermost */
int hlib_thunk_layer(const char *owner, const HlibLayer *l) {
    Row r = {owner, l->why, l->target, l->kind, PLACED_THUNK, l->fn, l->next};
    int ok = 0;
    AcquireSRWLockExclusive(&s_lock);
    const char *bad = check(&r, 1);
    if (!bad) {
        int in = innermost(r.target);
        int stubs = s_nstubs;
        arm(&r, s_nrows, in < 0);        if (in < 0) {
            ok = hlib_thunk_retarget(r.target, ours(&r), r.next);
            if (ok) count_forwarded(&r);
            else s_nstubs = stubs;
        } else {
            void **prev = s_rows[in].next;
            *r.next = *prev;
            InterlockedExchangePointer((void *volatile *)prev, ours(&r));
            ok = 1;
        }
        if (ok) {
            s_rows[s_nrows++] = r;
            declare(&r);
        }
    }
    ReleaseSRWLockExclusive(&s_lock);
    if (bad) hlib_logf("layers: %s: %s, the thunk layer is not placed", owner, bad);
    return ok;
}

int hlib_site_jump(const char *owner, int target, int kind, void *to, void **back, const char *why) {
    Row r = {owner, why, target, kind, PLACED_JUMP, to, back};
    int ok = 0;
    AcquireSRWLockExclusive(&s_lock);
    const char *bad = check(&r, 1);
    if (!bad && (ok = hlib_patch_jump(target, to, back)) != 0) {
        s_rows[s_nrows++] = r;
        declare(&r);
    }
    ReleaseSRWLockExclusive(&s_lock);
    if (bad) hlib_logf("layers: %s: %s, the jump is not placed", owner, bad);
    return ok;
}

int hlib_site_bytes(const char *owner, const HlibPatch *patches, int count, int kind, const char *why) {
    Row rows[LY_BATCH];
    int ok = 0;
    if (count < 1 || count > LY_BATCH) return 0;
    for (int i = 0; i < count; i++) {
        Row r = {owner, why, patches[i].target, kind, PLACED_BYTES, (void *)patches[i].bytes, NULL};
        rows[i] = r;
    }
    AcquireSRWLockExclusive(&s_lock);
    const char *bad = check(rows, count);
    if (!bad && (ok = hlib_patch_bytes(patches, count)) != 0)
        for (int i = 0; i < count; i++) {
            s_rows[s_nrows++] = rows[i];
            declare(&rows[i]);
        }
    ReleaseSRWLockExclusive(&s_lock);
    if (bad) hlib_logf("layers: %s: %s, the bytes are not written", owner, bad);
    return ok;
}

/* the row of a slot layer on this slot, -1 none */
static int slot_row(void *const *slot) {
    for (int i = 0; i < s_nrows; i++)
        if (s_rows[i].placed == PLACED_SLOT && s_rows[i].slot == slot) return i;
    return -1;
}

static void **slot_address(const HlibSlotLayer *s) {
    unsigned char *table = (unsigned char *)hlib_target(s->table);
    return table ? (void **)(table + s->offset) : NULL;
}

/* from -> to, only while the slot holds from; previous (may be 0) gets what it held, before the store */
static int swap_slot(void **slot, void *from, void *to, void **previous) {
    void *held = NULL;
    void **keep = previous ? previous : &held;
    if (*slot != from || !hlib_redirect_slot_at(slot, to, keep)) return 0;
    if (*keep == from) return 1;
    hlib_redirect_slot_at(slot, *keep, NULL); /* another writer came between the look and the store */
    return 0;
}

/* NULL when slot i of a batch may go in, else why not */
static const char *slot_check(const HlibSlotLayer *s, int i) {
    if (s[i].table < 0 || s[i].table >= T_COUNT) return "an unknown target";
    if (!s[i].fn || !s[i].next) return "a slot without its function or next";
    void **slot = slot_address(&s[i]);
    if (!slot) return "its table is not resolved";
    if (slot_row(slot) >= 0) return "the same slot twice";
    for (int j = 0; j < i; j++)
        if (s[j].table == s[i].table && s[j].offset == s[i].offset) return "one slot twice in a batch";
    if (*slot != (void *)(hlib_image_base() + s[i].expected_rva)) return "it does not hold the expected function";
    return NULL;
}

/* every slot written, or the ones written put back; NULL done, else why with *at the slot it stopped at */
static const char *write_slots(const HlibSlotLayer *s, int count, int *at) {
    for (int i = 0; i < count; i++) {
        void *expected = (void *)(hlib_image_base() + s[i].expected_rva);
        if (swap_slot(slot_address(&s[i]), expected, s[i].fn, s[i].next)) continue;
        *at = i;
        while (i--) swap_slot(slot_address(&s[i]), s[i].fn, *s[i].next, NULL);
        return "it could not be written, the others are put back";
    }
    return NULL;
}

static const char *slot_batch_check(int kind, const HlibSlotLayer *s, int count, const char *why, int *at) {
    if (kind < HLIB_BEFORE || kind > HLIB_SKIPS) return "a batch without its kind";
    if (kind >= HLIB_REPLACES && (!why || !why[0])) return "a replace or skip without its reason";
    if (s_nrows + count > LY_MAX) return "the layer table is full";
    for (int i = 0; i < count; i++) {
        const char *bad = slot_check(s, i);
        if (bad) return *at = i, bad;
    }
    return NULL;
}

int hlib_slot_layers(const char *owner, int kind, const char *why, const HlibSlotLayer *slots, int count) {
    int at = -1;
    if (count < 1 || count > LY_SLOT_BATCH) {
        hlib_logf("layers: %s: a batch holds 1 to 64 slots, nothing redirected", owner);
        return 0;
    }
    AcquireSRWLockExclusive(&s_lock);
    const char *bad = slot_batch_check(kind, slots, count, why, &at);
    if (!bad) bad = write_slots(slots, count, &at);
    for (int i = 0; !bad && i < count; i++) {
        Row r = {owner, why, slots[i].table, kind, PLACED_SLOT, slots[i].fn, slots[i].next};
        r.slot = slot_address(&slots[i]);
        r.offset = slots[i].offset;
        r.module = hlib_installing_module();
        s_rows[s_nrows++] = r;
    }
    ReleaseSRWLockExclusive(&s_lock);
    if (!bad) {
        hlib_slot_chain_knows(hlib_slot_layer_original);
        hlib_logf("layers: %s: %d slot(s) redirected, %s (%s)", owner, count, kind_name(kind), why ? why : "no reason given");
    } else if (at >= 0) {
        int table = slots[at].table; /* slot_check may have refused exactly an unknown one */
        hlib_logf("layers: %s: slot 0x%X of %s: %s, nothing redirected", owner, slots[at].offset,
                  table >= 0 && table < T_COUNT ? g_target_names[table] : "an unknown target", bad);
    } else {
        hlib_logf("layers: %s: %s, nothing redirected", owner, bad);
    }
    return !bad;
}

void *hlib_slot_layer_original(void *const *slot) {
    AcquireSRWLockShared(&s_lock);
    int i = slot_row(slot);
    void *original = i >= 0 ? *s_rows[i].next : NULL;
    ReleaseSRWLockShared(&s_lock);
    return original;
}

/* one row's original back into its slot (off 1) or ours again (off 0); 1 changed, 0 it was so already, -1 left as
   it is (another hook holds the slot). Under the exclusive lock. */
static int slot_switch(Row *r, int off) {
    void *ours = r->fn, *theirs = *r->next;
    if (r->withdrawn == off) return 0;
    if (!swap_slot(r->slot, off ? ours : theirs, off ? theirs : ours, NULL)) {
        hlib_logf("layers: %s: slot 0x%X of %s was taken by another hook since, left as it is", r->owner, r->offset,
                  g_target_names[r->target]);
        return -1;
    }
    r->withdrawn = off;
    return 1;
}

int hlib_slot_layers_withdraw(int module, int off) {
    int left = 0;
    if (module < 0) return 0;
    AcquireSRWLockExclusive(&s_lock);
    for (int i = 0; i < s_nrows; i++)
        if (s_rows[i].placed == PLACED_SLOT && s_rows[i].module == module) left += slot_switch(&s_rows[i], off) < 0;
    ReleaseSRWLockExclusive(&s_lock);
    return left;
}

int hlib_slot_layers_restore(void) {
    int n = 0;
    AcquireSRWLockExclusive(&s_lock);
    for (int i = 0; i < s_nrows; i++)
        if (s_rows[i].placed == PLACED_SLOT) n += slot_switch(&s_rows[i], 1) > 0;
    ReleaseSRWLockExclusive(&s_lock);
    return n;
}

int hlib_layer_on(int target) {
    AcquireSRWLockShared(&s_lock);
    int on = innermost(target) >= 0;
    ReleaseSRWLockShared(&s_lock);
    return on;
}

/* a jump written at site goes to expected: the site's bytes read with the guarded read (a fault must not leave the lock
   held), judged as our absolute jump; a takeover is the landing of whatever else is there */
static int jump_state(const void *site, const void *expected, uint64_t *landing) {
    unsigned char code[16];
    if (!hlib_read_guarded(code, site, sizeof(code))) return LCNT_UNREADABLE;
    return lcnt_judge_jump(code, sizeof(code), expected, landing);
}
/* the earlier row of the same target that a layer was spliced behind, -1 none */
static int before(int i) {
    for (int j = i - 1; j >= 0; j--)
        if (s_rows[j].target == s_rows[i].target && splices(s_rows[j].placed)) return j;
    return -1;
}

/* design 2.3: is what this row wrote still there? Under the lock. */
static int row_state(int i, uint64_t *landing) {
    const Row *r = &s_rows[i];
    *landing = 0;
    switch (r->placed) {
    case PLACED_LAYER:
    case PLACED_THUNK: {
        int prev = before(i);
        if (prev >= 0) return *s_rows[prev].next == ours(r) ? LCNT_OURS : LCNT_CHANGED;
        return r->placed == PLACED_LAYER ? jump_state(hlib_target(r->target), ours(r), landing) : LCNT_UNCHECKED;
    }
    case PLACED_JUMP:
        return jump_state(hlib_target(r->target), r->fn, landing);
    case PLACED_SLOT: {
        if (r->withdrawn) return LCNT_UNCHECKED;
        void *held;
        if (!hlib_read_guarded((void *)&held, (const void *)r->slot, sizeof(held))) return LCNT_UNREADABLE;
        *landing = (uint64_t)(uintptr_t)held;
        return held == r->fn ? LCNT_OURS : LCNT_TAKEN;
    }
    default:
        return LCNT_UNCHECKED; /* patched bytes: the report's window of the target is the check */
    }
}

int hlib_layers_snapshot(LcntRow *out, int cap) {
    int n = 0;
    AcquireSRWLockShared(&s_lock);
    for (int i = 0; i < s_nrows && n < cap; i++, n++) {
        const Row *r = &s_rows[i];
        LcntRow *o = &out[n];
        memset(o, 0, sizeof(*o));
        o->owner = r->owner, o->target = g_target_names[r->target], o->how = placed_name(r->placed), o->kind = kind_name(r->kind);
        o->state = row_state(i, &o->landing);
        if (r->entered_ctr) {
            o->is_counted = 1;
            o->entered = (uint64_t)*counter(r->entered_ctr - 1);
            if (r->forwarded_ctr) {
                o->is_first = 1;
                o->forwarded = (uint64_t)*counter(r->forwarded_ctr - 1);
            }
        }
    }
    ReleaseSRWLockShared(&s_lock);
    return n;
}

/* One summary line and one line per declared replace, skip and patch: the start's list for the audit. */
void hlib_layers_report(void) {
    int kinds[HLIB_SKIPS + 1] = {0}, jumps = 0, bytes = 0, thunks = 0, targets = 0, layers = 0, slots = 0, back = 0;
    AcquireSRWLockShared(&s_lock);
    for (int i = 0; i < s_nrows; i++) {
        const Row *r = &s_rows[i];
        if (r->placed == PLACED_SLOT) slots++, back += r->withdrawn;
        else if (r->placed == PLACED_JUMP) jumps++;
        else if (r->placed == PLACED_BYTES) bytes++;
        else if (r->placed == PLACED_THUNK) thunks++;
        else {
            layers++;
            kinds[r->kind]++;
            targets += innermost(r->target) == i; /* counted once, at its innermost layer */
        }
    }
    hlib_logf("layers: %d layer(s) on %d target(s) (before %d, after %d, around %d, replaces %d, skips %d); %d patch(es) "
               "inside 117's code (jumps %d, bytes %d); %d thunk(s) re-pointed; %d table slot(s) redirected (%d withdrawn)",
               layers, targets, kinds[HLIB_BEFORE], kinds[HLIB_AFTER], kinds[HLIB_AROUND], kinds[HLIB_REPLACES],
               kinds[HLIB_SKIPS], jumps + bytes, jumps, bytes, thunks, slots, back);
    for (int i = 0; i < s_nrows; i++)
        if (s_rows[i].placed == PLACED_SLOT)
            hlib_logf("layers:   %s slot %s %s +0x%X", s_rows[i].owner, kind_name(s_rows[i].kind),
                       g_target_names[s_rows[i].target], s_rows[i].offset);
        else if (s_rows[i].kind >= HLIB_REPLACES || s_rows[i].placed != PLACED_LAYER)
            hlib_logf("layers:   %s %s %s %s", s_rows[i].owner, placed_name(s_rows[i].placed), kind_name(s_rows[i].kind),
                       g_target_names[s_rows[i].target]);
    ReleaseSRWLockShared(&s_lock);
}
