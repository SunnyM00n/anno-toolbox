/* Host test of hooks.c's code writes: an entry redirect placed and taken out again, again and again, on a
   function three other threads call without pause; every call must still return its value. build.cmd test.
   Start at main. */
#include "targets.h"
static HlibTarget s_row; /* the bytes the test's site "was resolved on", for every target id */
#define HOOK_ROW(id) ((void)(id), &s_row)
#include "hooks.c"
#include <stdio.h>

static unsigned char *g_site;
static char g_log[256];
int hlib_fault_filter(unsigned long code) { return code == EXCEPTION_ACCESS_VIOLATION ? EXCEPTION_EXECUTE_HANDLER : EXCEPTION_CONTINUE_SEARCH; }
void hlib_log(const char *m) {
    printf("hooks_test log: %s\n", m);
    snprintf(g_log + strlen(g_log), sizeof g_log - strlen(g_log), "%s|", m); /* every line since the test reset it */
}
void hlib_logf(const char *f, ...) {
    printf("hooks_test log: %s\n", f);
    snprintf(g_log + strlen(g_log), sizeof g_log - strlen(g_log), "%s|", f);
}
void *hlib_target(int id) {
    (void)id;
    return g_site;
}
int hlib_target_ok(int id) {
    (void)id;
    return 1;
}

static volatile LONG g_calls, g_hooked, g_stop, g_wrong;
static int (*o_fn)(int);
static int hooked(int x) {
    InterlockedIncrement(&g_hooked);
    return o_fn(x);
}

static DWORD WINAPI caller(LPVOID p) {
    int (*fn)(int) = (int (*)(int))p;
    while (!g_stop) {
        if (fn(5) != 7) InterlockedIncrement(&g_wrong);
        InterlockedIncrement(&g_calls);
    }
    return 0;
}

/* the resolved bytes of the test's site: what s_row says the site held when it was resolved */
static void row_set(const void *bytes, int n) {
    memset(&s_row, 0, sizeof s_row);
    s_row.rva = 1;
    s_row.verify_len = (uint8_t)n;
    memcpy(s_row.verify, bytes, (size_t)n);
}

/* the thunk retarget: a non-jump site refused, a jump re-pointed since it was resolved (another hook) refused, the
   old target kept as next, the rel32 re-pointed and put back */
static int (*o_thunk)(int);
static int thunked(int x) { return o_thunk(x) + 100; }
static int thunk_case(unsigned char *mem) {
    DWORD old;
    unsigned char *fn = mem + 0x200, *thunk = mem + 0x40, jump[5] = {0xE9};
    VirtualProtect(mem, 0x1000, PAGE_EXECUTE_READWRITE, &old);
    memcpy(fn, "\x8d\x41\x02\xc3", 4); /* lea eax, [rcx+2] ; ret */
    int32_t rel = (int32_t)(fn - (thunk + 5)), was, other = rel + 0x10;
    memcpy(jump + 1, &rel, 4);
    row_set(jump, 5);
    thunk[0] = 0x90;
    VirtualProtect(mem, 0x1000, PAGE_EXECUTE_READ, &old);
    g_site = thunk;
    int refused = !hlib_thunk_retarget(0, (void *)thunked, (void **)&o_thunk);
    VirtualProtect(mem, 0x1000, PAGE_EXECUTE_READWRITE, &old);
    thunk[0] = 0xE9;
    memcpy(thunk + 1, &other, 4);
    VirtualProtect(mem, 0x1000, PAGE_EXECUTE_READ, &old);
    int moved = !hlib_thunk_retarget(0, (void *)thunked, (void **)&o_thunk) && !memcmp(thunk + 1, &other, 4);
    VirtualProtect(mem, 0x1000, PAGE_EXECUTE_READWRITE, &old);
    memcpy(thunk + 1, &rel, 4);
    VirtualProtect(mem, 0x1000, PAGE_EXECUTE_READ, &old);
    if (!moved) {
        printf("FAIL hooks_test thunk: a jump re-pointed since it was resolved was retargeted\n");
        return 0;
    }
    int placed = hlib_thunk_retarget(0, (void *)thunked, (void **)&o_thunk);
    int (*call)(int) = (int (*)(int))thunk;
    MEMORY_BASIC_INFORMATION page;
    VirtualQuery(s_thunk_page, &page, sizeof page); /* live relays stay executable at every moment */
    int relay_page_ok = page.Protect == PAGE_EXECUTE_READWRITE;
    int through = call(5), next_ok = (unsigned char *)o_thunk == fn;
    int back = hlib_thunks_restore();
    memcpy(&was, thunk + 1, 4);
    int plain = call(5);
    if (!relay_page_ok) {
        printf("FAIL hooks_test thunk: the relay page is not executable and writable for good (%lx)\n", (unsigned long)page.Protect);
        return 0;
    }
    if (!refused || !placed || !next_ok || through != 107 || back != 1 || was != rel || plain != 7) {
        printf("FAIL hooks_test thunk: refused %d, placed %d, next %d, through %d, back %d, rel %d, after %d\n", refused,
               placed, next_ok, through, back, was == rel, plain);
        return 0;
    }
    printf("hooks_test: the thunk retarget passed\n");
    return 1;
}

/* the byte patch: written into a site that holds the bytes it was resolved on, refused (nothing written) on one whose
   bytes changed since (another hook) */
static int patch_case(unsigned char *mem) {
    DWORD old;
    unsigned char *fn = mem + 0x300, three = 3, four = 4;
    VirtualProtect(mem, 0x1000, PAGE_EXECUTE_READWRITE, &old);
    memcpy(fn, "\x8d\x41\x02\xc3", 4); /* lea eax, [rcx+2] ; ret */
    VirtualProtect(mem, 0x1000, PAGE_EXECUTE_READ, &old);
    g_site = fn;
    row_set("\x8d\x41\x02\xc3", 4);
    HlibPatch p = {0, 2, &three, 1};
    int written = hlib_patch_bytes(&p, 1) && ((int (*)(int))fn)(5) == 8;
    HlibPatch q = {0, 2, &four, 1}; /* the site now holds 3 where it was resolved on 2 */
    int refused = !hlib_patch_bytes(&q, 1) && fn[2] == 3;
    if (!written || !refused) {
        printf("FAIL hooks_test patch: written %d, refused on changed bytes %d (byte now %d)\n", written, refused, fn[2]);
        return 0;
    }
    printf("hooks_test: the byte patch passed\n");
    return 1;
}

/* The slot chain (slotchain_logic.h, hlib_slot_chain_wrap): a table in this program's data is the class's table, and
   a foreign hook outside the program (a jump in allocated memory, as a third party's overlay sits in its own module)
   takes whatever the slot holds as its original, each time it hooks. Hooked before and after ours, the two must not
   call each other: the call ends once in the table's own function, found in the program's file. */
typedef int (*ChainFn)(int);
static volatile LONG g_real_calls, g_mine_calls, g_foreign_calls;
static int chain_real(int x) {
    InterlockedIncrement(&g_real_calls);
    return x + 2;
}
static void *g_table[2] = {(void *)chain_real, (void *)chain_real}; /* the file holds chain_real, moved by the load */
static HlibSlotChain g_chain[2];
static __declspec(thread) int t_chain_depth[2];
static ChainFn g_foreign_next, g_plain_next;
static __declspec(thread) int t_foreign_depth;
static unsigned char *g_foreign_jump; /* the foreign hook's address: outside every module */

static int chain_through(int k, int x) {
    InterlockedIncrement(&g_mine_calls);
    int r = ((ChainFn)hlib_slot_chain_enter(&g_chain[k], &t_chain_depth[k]))(x);
    hlib_slot_chain_leave(&t_chain_depth[k]);
    return r;
}
static int chain_mine0(int x) { return chain_through(0, x); }
static int chain_other(int x) { return x; }
static void *g_layered_table[1] = {(void *)chain_real};
static void *layered_original(void *const *slot) { return slot == &g_layered_table[0] ? (void *)chain_other : NULL; }
static int chain_mine1(int x) { return chain_through(1, x); }
static int chain_plain(int x) { return g_plain_next(x); } /* the wrap before the fix: the saved pointer, always */

static int chain_foreign(int x) {
    InterlockedIncrement(&g_foreign_calls);
    if (++t_foreign_depth > 8) { /* the endless recursion of the crash, cut so the test can report it */
        t_foreign_depth--;
        return -1;
    }
    int r = g_foreign_next(x);
    t_foreign_depth--;
    return r;
}
static void foreign_hook(void **slot) {
    g_foreign_next = (ChainFn)*slot;
    *slot = g_foreign_jump;
}

static int chain_case(unsigned char *mem) {
    DWORD old;
    VirtualProtect(mem, 0x1000, PAGE_EXECUTE_READWRITE, &old);
    g_foreign_jump = mem + 0x400;
    hlib_abs_jump(g_foreign_jump, (void *)chain_foreign);
    /* before the fix: foreign, plain ours, foreign again; the two call each other until the cut */
    foreign_hook(&g_table[0]);
    g_plain_next = (ChainFn)g_table[0];
    g_table[0] = (void *)chain_plain;
    foreign_hook(&g_table[0]);
    int looped = ((ChainFn)g_table[0])(5) == -1;
    /* the crash's order with the chain: foreign, ours, foreign again */
    g_table[0] = (void *)chain_real;
    g_real_calls = g_mine_calls = g_foreign_calls = 0;
    foreign_hook(&g_table[0]);
    int wrapped = hlib_slot_chain_wrap(&g_chain[0], &g_table[0], (void *)chain_mine0, "hooks_test foreign first");
    int found = g_chain[0].real == (void *)chain_real && g_chain[0].next == (void *)g_foreign_jump;
    foreign_hook(&g_table[0]);
    int result = ((ChainFn)g_table[0])(5);
    int once = g_real_calls == 1 && g_foreign_calls == 2 && g_mine_calls == 2 && g_chain[0].reentered;
    int again = hlib_slot_chain_wrap(&g_chain[0], &g_table[0], (void *)chain_mine0, "hooks_test again");
    int kept = g_table[0] == (void *)g_foreign_jump && g_chain[0].next == (void *)g_foreign_jump; /* never re-patched */
    /* ours first, then the foreign hook: foreign, ours, the table's own */
    g_real_calls = g_mine_calls = g_foreign_calls = 0;
    int first = hlib_slot_chain_wrap(&g_chain[1], &g_table[1], (void *)chain_mine1, "hooks_test ours first");
    foreign_hook(&g_table[1]);
    int second = ((ChainFn)g_table[1])(5) == 7 && g_real_calls == 1 && g_mine_calls == 1 && !g_chain[1].reentered;
    /* a table outside every module has no owner whose function a re-entry could call: left alone */
    HlibSlotChain loose = {0};
    void **heap_table = (void **)(mem + 0x800);
    heap_table[0] = (void *)g_foreign_jump;
    int refused = !hlib_slot_chain_wrap(&loose, heap_table, (void *)chain_mine0, "hooks_test no owner") &&
                  heap_table[0] == (void *)g_foreign_jump && !loose.next &&
                  !hlib_slot_chain_wrap(&loose, NULL, (void *)chain_mine0, "hooks_test no slot"); /* a NULL slot: refused */
    /* a slot a slot layer holds: the registry's original is the owner's function, not what the file says */
    static HlibSlotChain layered;
    g_layered_table[0] = (void *)g_foreign_jump;
    hlib_slot_chain_knows(layered_original);
    int known = hlib_slot_chain_wrap(&layered, &g_layered_table[0], (void *)chain_mine0, "hooks_test layered") &&
                layered.real == (void *)chain_other && layered.next == (void *)g_foreign_jump;
    hlib_slot_chain_knows(NULL);
    if (!known) {
        printf("FAIL hooks_test chain: a slot layer's original was not taken as the owner's function\n");
        return 0;
    }
    if (!looped || !wrapped || !found || result != 7 || !once || !again || !kept || !first || !second || !refused) {
        printf("FAIL hooks_test chain: looped before %d, wrapped %d, found %d, result %d, once %d (real %ld, foreign %ld, "
               "ours %ld), again %d, kept %d, ours first %d/%d, no owner %d\n", looped, wrapped, found, result, once,
               g_real_calls, g_foreign_calls, g_mine_calls, again, kept, first, second, refused);
        return 0;
    }
    printf("hooks_test: the slot chain passed (two hooks re-patching each other end once in the table's own function)\n");
    return 1;
}

/* An exception through next (a C++ exception, code 0xE06D7363, or a fault) must not leave the thread's depth up: a depth
   left at 1 sends every later entry of the thread to the owner's function, past every other hook. HLIB_SLOT_VIA unwinds. */
static HlibSlotChain g_boom;
static __declspec(thread) int t_boom_raw, t_boom_via;
static int boom_next(int x) {
    (void)x;
    RaiseException(0xE06D7363, 0, 0, NULL);
    return 0;
}
static int boom_raw(int x) { /* the pair as it was: a fault between enter and leave skips the leave */
    int r = ((ChainFn)hlib_slot_chain_enter(&g_boom, &t_boom_raw))(x);
    hlib_slot_chain_leave(&t_boom_raw);
    return r;
}
static int boom_via(int x) {
    int r = 0, first = 0;
    HLIB_SLOT_VIA_FIRST(&t_boom_via, first, r = ((ChainFn)hlib_slot_chain_enter(&g_boom, &t_boom_via))(x))
    return first ? r : -r;
}
static int boom_survives(int (*fn)(int), int x) {
    __try {
        return fn(x);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return -1000;
    }
}

static int unwind_case(void) {
    g_boom.next = (void *)boom_next;
    g_boom.real = (void *)chain_real;
    int raw_faulted = boom_survives(boom_raw, 1) == -1000, raw_depth = t_boom_raw;
    int via_faulted = boom_survives(boom_via, 1) == -1000, via_depth = t_boom_via;
    g_boom.next = (void *)chain_other; /* the next call: a first entry again calls next (x), a stuck depth calls real (x + 2) */
    int after_via = boom_via(5) == 5 && !g_boom.reentered;
    if (!raw_faulted || raw_depth != 1 || !via_faulted || via_depth != 0 || !after_via) {
        printf("FAIL hooks_test unwind: raw depth %d (want 1, the old bug), via depth %d (want 0), later entry %d\n", raw_depth,
               via_depth, after_via);
        return 0;
    }
    printf("hooks_test: an exception through the chain's next unwinds the depth\n");
    return 1;
}

/* A function patched in place: the table's own function starts with a jump to a hook outside the
   program, and the hook calls back through the slot. Wrapped anyway, next and real both lead into the hook, so the two
   call each other until the cut; hlib_slot_chain_wrap leaves such a slot alone. A jump inside the program is wrapped. */
#pragma section(".hkcode", read, execute)
__declspec(allocate(".hkcode")) static unsigned char g_owner_code[48] = {0xC3};
static void *g_patched_table[3] = {g_owner_code, g_owner_code + 16, g_owner_code + 32};
static HlibSlotChain g_patched_chain[3];
static __declspec(thread) int t_patched_depth[3], t_hook_depth;

static int patched_through(int k, int x) {
    int r = ((ChainFn)hlib_slot_chain_enter(&g_patched_chain[k], &t_patched_depth[k]))(x);
    hlib_slot_chain_leave(&t_patched_depth[k]);
    return r;
}
static int patched_mine0(int x) { return patched_through(0, x); }
static int patched_mine2(int x) { return patched_through(2, x); }
static int patched_hook(int x) { /* the hook's body calls through the slot, as the overlay's does */
    if (++t_hook_depth > 8) {
        t_hook_depth--;
        return -1;
    }
    int r = ((ChainFn)g_patched_table[0])(x);
    t_hook_depth--;
    return r;
}

/* the patch's jump at g_owner_code (mov rax; jmp rax to a body in allocated memory), a jump into kernel32 at +16 and
   a thunk to chain_real at +32; the three shapes the landing follows besides, and a jump to itself */
static void patched_write(unsigned char *mem) {
    DWORD old;
    unsigned char *body = mem + 0xC00;
    void *hook = (void *)patched_hook, *kernel = (void *)GetProcAddress(GetModuleHandleA("kernel32.dll"), "GetTickCount");
    void *far_end = mem + 0xD30;
    int32_t rel = (int32_t)((unsigned char *)chain_real - (g_owner_code + 37));
    memcpy(body, "\x48\x83\xec\x28\x48\xb8", 6); /* sub rsp, 28h ; mov rax, patched_hook ; call rax ; add rsp, 28h ; ret */
    memcpy(body + 6, &hook, 8);
    memcpy(body + 14, "\xff\xd0\x48\x83\xc4\x28\xc3", 7);
    memcpy(mem + 0xD00, "\xeb\xfe", 2);
    memcpy(mem + 0xD10, "\x49\xbb", 2);
    memcpy(mem + 0xD12, &far_end, 8);
    memcpy(mem + 0xD1A, "\x41\xff\xe3", 3);
    memcpy(mem + 0xD30, "\x90\xc3", 2);
    memcpy(mem + 0xD40, "\xeb\x0e", 2);
    VirtualProtect(g_owner_code, sizeof g_owner_code, PAGE_EXECUTE_READWRITE, &old);
    memcpy(g_owner_code, "\x48\xb8", 2);
    memcpy(g_owner_code + 2, &body, 8);
    memcpy(g_owner_code + 10, "\xff\xe0", 2);
    memcpy(g_owner_code + 16, "\xff\x25\x00\x00\x00\x00", 6);
    memcpy(g_owner_code + 22, &kernel, 8);
    g_owner_code[32] = 0xE9;
    memcpy(g_owner_code + 33, &rel, 4);
    VirtualProtect(g_owner_code, sizeof g_owner_code, old, &old);
    FlushInstructionCache(GetCurrentProcess(), g_owner_code, sizeof g_owner_code);
}

static int patched_case(unsigned char *mem) {
    patched_write(mem);
    int shapes = hlib_slot_chain_landing(mem + 0xD10) == mem + 0xD30 && hlib_slot_chain_landing(mem + 0xD40) == mem + 0xD50 &&
                 !hlib_slot_chain_landing(mem + 0xD00) && hlib_slot_chain_landing(g_owner_code) == mem + 0xC00;
    /* the wrap without the check: ours, the hook, ours again, the hook again, until the cut */
    int planned = hlib_slot_chain_plan(&g_patched_chain[0], g_patched_table[0], (void *)patched_mine0, g_patched_table[0], 0) ==
                  HLIB_CHAIN_WRAP;
    g_patched_table[0] = (void *)patched_mine0;
    int looped = ((ChainFn)g_patched_table[0])(5) == -1 && g_patched_chain[0].reentered;
    g_patched_table[0] = g_owner_code;
    memset(&g_patched_chain[0], 0, sizeof g_patched_chain[0]);
    /* with the check: the patched slot left alone, the jump into kernel32 too, the program's own thunk wrapped */
    int refused = !hlib_slot_chain_wrap(&g_patched_chain[0], &g_patched_table[0], (void *)patched_mine0, "hooks_test patched") &&
                  g_patched_table[0] == (void *)g_owner_code && !g_patched_chain[0].next;
    int other_module = !hlib_slot_chain_wrap(&g_patched_chain[1], &g_patched_table[1], (void *)patched_mine0, "hooks_test kernel32") &&
                       g_patched_table[1] == (void *)(g_owner_code + 16) && !g_patched_chain[1].next;
    g_real_calls = 0;
    int thunk = hlib_slot_chain_wrap(&g_patched_chain[2], &g_patched_table[2], (void *)patched_mine2, "hooks_test own thunk") &&
                ((ChainFn)g_patched_table[2])(5) == 7 && g_real_calls == 1;
    if (!shapes || !planned || !looped || !refused || !other_module || !thunk) {
        printf("FAIL hooks_test patched in place: shapes %d, looped without the check %d/%d, refused %d, other module %d, own thunk %d\n",
               shapes, planned, looped, refused, other_module, thunk);
        return 0;
    }
    printf("hooks_test: the patched-function check passed (a slot whose function is patched in place is left alone)\n");
    return 1;
}

/* The prefix rule of the entry hooks: the stolen bytes are copied to the relay verbatim, so they must be whole
   instructions without a rip-relative operand or a relative branch, other than the one call hlib_build_relay
   rewrites. relay.h's decoder reads them; an opcode it does not know fails the test, so the decoder is extended with
   the table rather than a row going unchecked. */
/* what an inline layer outside the game may move (relay.h hlib_movable_prefix): never a call or a jump through a
   register or memory, which would leave the copy; a push of memory moves; 16-bit immediates are 2 bytes */
static int movable_case(void) {
    unsigned char code[32];
    static const unsigned char branches[][4] = {{0xFF, 0xD0}, {0xFF, 0xE0}, {0xFF, 0x50, 0x10}, {0xFF, 0x60, 0x10},
                                                {0xFF, 0x18}, {0xFF, 0x28}, {0x41, 0xFF, 0xD2}};
    for (int i = 0; i < (int)(sizeof(branches) / sizeof(branches[0])); i++) {
        memset(code, 0x90, sizeof(code));
        int n = branches[i][2] ? 3 : 2;
        memcpy(code + 2, branches[i], (size_t)n);
        if (hlib_movable_prefix(code)) {
            printf("FAIL hooks_test movable: the indirect branch %02x %02x is taken as movable\n", branches[i][0], branches[i][1]);
            return 0;
        }
    }
    memset(code, 0x90, sizeof(code));
    code[0] = 0xFF, code[1] = 0x70, code[2] = 0x10; /* push qword [rax+16] */
    int riprel, rel;
    static const unsigned char word_ops[][4] = {{0x66, 0xB8, 1, 2}, {0x66, 0x68, 1, 2}, {0x66, 0xA9, 1, 2}};
    if (!hlib_movable_prefix(code)) {
        printf("FAIL hooks_test movable: a push of memory is refused\n");
        return 0;
    }
    for (int i = 0; i < 3; i++)
        if (hlib_x64_len(word_ops[i], 4, &riprel, &rel) != 4) {
            printf("FAIL hooks_test movable: the 16-bit immediate of 66 %02x is not 2 bytes\n", word_ops[i][1]);
            return 0;
        }
    printf("hooks_test: the movable prefix refuses indirect branches\n");
    return 1;
}

/* every entry hook of the table: the prefix is whole instructions, position independent, and fits a relay */
static int targets_case(void) {
    int bad = 0, checked = 0;
    for (int id = 0; id < T_COUNT; id++) {
        const HlibTarget *t = &g_targets[id];
        if (!t->rva || !t->is_entry_hook) continue;
        checked++;
        if (!hlib_relay_fits(t->verify_len, t->call_off)) {
            printf("FAIL hooks_test targets: %s: prefix %d / call at %d does not fit a relay\n", g_target_names[id], t->verify_len,
                   t->call_off);
            bad++;
            continue;
        }
        if (t->call_off && t->verify[t->call_off] != 0xE8) {
            printf("FAIL hooks_test targets: %s: no E8 at call_off %d\n", g_target_names[id], t->call_off);
            bad++;
        }
        int at = 0;
        while (at < t->verify_len) {
            int riprel, rel, n = hlib_x64_len(t->verify + at, t->verify_len - at, &riprel, &rel);
            if (!n || at + n > t->verify_len) {
                printf("FAIL hooks_test targets: %s: instruction at +%d is not decodable (or is cut by the prefix end); extend the "
                       "decoder or the prefix\n", g_target_names[id], at);
                bad++;
                break;
            }
            if (riprel || (rel && !(t->call_off && at == t->call_off))) {
                printf("FAIL hooks_test targets: %s: instruction at +%d is %s, not position independent\n", g_target_names[id], at,
                       riprel ? "rip-relative" : "a relative branch");
                bad++;
            }
            at += n;
        }
    }
    if (bad) return 0;
    printf("hooks_test: the prefix rule holds for %d entry hook(s)\n", checked);
    return 1;
}

static int protection_is(const void *at, DWORD want) {
    MEMORY_BASIC_INFORMATION mbi;
    return VirtualQuery(at, &mbi, sizeof mbi) && mbi.Protect == want;
}

/* a write whose source runs into an unreadable page after 4 bytes faults half way: the site must be as it was (a code
   write held or hot, a value batch, one atomic store), the page's protection back and the lock free */
static int write_fault_cases(void) {
    unsigned char *src = (unsigned char *)VirtualAlloc(NULL, 0x2000, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    unsigned char *pg = (unsigned char *)VirtualAlloc(NULL, 0x1000, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    static const struct {
        int offset, n, kind;
        const char *name;
    } cases[] = {{0x100, 8, WRITE_CODE, "a hot code write"},
                 {0x10F, 8, WRITE_CODE, "a held code write"},
                 {0x180, 20, WRITE_VALUES, "a held value batch"},
                 {0x200, 8, WRITE_VALUES, "one atomic value store"}};
    DWORD was;
    int ok = src && pg;
    if (!ok) return 0;
    memset(pg, 0xAA, 0x1000);
    VirtualProtect(pg, 0x1000, PAGE_EXECUTE_READ, &was);
    VirtualProtect(src + 0x1000, 0x1000, PAGE_NOACCESS, &was);
    for (int i = 0; i < 4; i++) {
        unsigned char before[STOLEN_MAX + 8];
        Write w = {pg + cases[i].offset, src + 0x1000 - 4, cases[i].n, 0, {0, 0}};
        memcpy(before, w.at, (size_t)w.n);
        g_log[0] = 0;
        if (write_all(&w, 1, cases[i].kind) || memcmp(w.at, before, (size_t)w.n) || !protection_is(pg, PAGE_EXECUTE_READ) ||
            !TryAcquireSRWLockExclusive(&s_write_lock)) {
            printf("FAIL hooks_test: %s that faults left the site changed, the page open or the lock held (log: %s)\n", cases[i].name,
                   g_log);
            ok = 0;
            continue;
        }
        ReleaseSRWLockExclusive(&s_write_lock);
        if (!strstr(g_log, "fault")) {
            printf("FAIL hooks_test: %s that faults did not log the fault (log: %s)\n", cases[i].name, g_log);
            ok = 0;
        }
    }
    {   /* a site longer than the old bytes kept is refused before a byte is written */
        Write w = {pg + 0x300, src, STOLEN_MAX + 1, 0, {0, 0}};
        g_log[0] = 0;
        if (write_all(&w, 1, WRITE_CODE) || pg[0x300] != 0xAA || !strstr(g_log, "longer than")) {
            printf("FAIL hooks_test: a site past STOLEN_MAX was not refused (log: %s)\n", g_log);
            ok = 0;
        }
    }
    VirtualFree(pg, 0, MEM_RELEASE);
    VirtualFree(src, 0, MEM_RELEASE);
    return ok;
}
/* a value batch that cannot be one atomic store is held-thread written, never as a hot patch (its first two bytes would
   become a jump to itself in the middle of an instruction); a code write that faults puts the site back as it was and
   does not leave it spinning; the write lock is free afterwards */
static int write_cases(unsigned char *mem) {
    unsigned char big[20], *site = mem + 0x200;
    for (int i = 0; i < 20; i++) big[i] = (unsigned char)(0x40 + i);
    Write v = {site, big, 20, 0, {0, 0}};
    g_log[0] = 0;
    if (!write_all(&v, 1, WRITE_VALUES) || memcmp(site, big, 20) || !strstr(g_log, "cannot be stored atomically")) {
        printf("FAIL hooks_test: a non-atomic value write (log: %s)\n", g_log);
        return 0;
    }
    return write_fault_cases();
}

int main(void) {
    unsigned char *mem = (unsigned char *)VirtualAlloc(NULL, 0x1000, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
    unsigned char *pads = (unsigned char *)VirtualAlloc(NULL, 0x1000, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
    DWORD old;
    HANDLE t[3];
    int ok = mem && pads;
    if (!ok) return 1;
    /* a 16-aligned function: 15 bytes of whole stores into the home area, then lea eax, [rcx+2] ; ret */
    g_site = mem + 0x100;
    memcpy(g_site, "\x48\x89\x5c\x24\x08\x48\x89\x74\x24\x10\x48\x89\x7c\x24\x18\x8d\x41\x02\xc3", 19);
    VirtualProtect(mem, 0x1000, PAGE_EXECUTE_READ, &old);
    hlib_build_relay(pads, g_site, 15, 0);
    o_fn = (int (*)(int))pads;
    for (int i = 0; i < 3; i++) t[i] = CreateThread(NULL, 0, caller, g_site, 0, NULL);
    Sleep(50);
    unsigned char orig[15], code[15];
    memcpy(orig, g_site, 15);
    hlib_abs_jump(code, (void *)hooked);
    code[14] = 0x90;
    for (int round = 0; round < 30 && ok; round++) {
        Write on = {g_site, code, 15, 0, {0, 0}}, off = {g_site, orig, 15, 0, {0, 0}};
        ok = write_all(&on, 1, WRITE_CODE);
        Sleep(5);
        ok = ok && write_all(&off, 1, WRITE_CODE);
        Sleep(2);
    }
    g_stop = 1;
    WaitForMultipleObjects(3, t, TRUE, 5000);
    /* values: one atomic store inside an instruction */
    unsigned char three = 3;
    Write val = {g_site + 0x11, &three, 1, 0, {0, 0}}; /* lea eax, [rcx+3] */
    ok = ok && write_all(&val, 1, WRITE_VALUES);
    int after = ((int (*)(int))g_site)(5);
    if (!ok || g_wrong || !g_hooked || after != 8) {
        printf("FAIL hooks_test: written %d, wrong results %ld, hooked calls %ld, after the value patch %d\n", ok, g_wrong,
               g_hooked, after);
        return 1;
    }
    if (!write_cases(mem) || !thunk_case(mem) || !patch_case(mem) || !chain_case(pads) || !unwind_case() || !patched_case(pads) || !movable_case() || !targets_case()) return 1;
    printf("hooks_test: all passed (%ld calls, %ld through the redirect)\n", g_calls, g_hooked);
    return 0;
}
