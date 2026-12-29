/* Host test of the crash report: the pure part (crashreport_logic.c) and the engine side (mod_crashreport.c) with the core
   stubbed. The process tests start this program again as a child that crashes for real: an unhandled access violation
   three calls deep, the same under a later filter that calls ours back, a fault inside a warm-switch step that a guard
   catches, and a stack overflow. Each child's report is read back whole (every section, the scrub, the reporter before
   ours called after it). No game needed. Start at main. */
#define _CRT_SECURE_NO_WARNINGS
#include "crashreport.h"
#include "crashreport_module.h"
#include "hlib.h"
#include "util.h"
#include "hosttest.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* the core, stubbed: the log folder is the test's own (CR_TEST_DIR), the log lines go to the tap only */
static char g_dir[MAX_PATH];
static HlibLogTap g_tap;
void hlib_log_tap(HlibLogTap fn) { g_tap = fn; }
int hlib_user_path(char *out, const char *rel) {
    hlib_format(out, MAX_PATH, "%s/%s", g_dir, rel);
    return 1;
}
int hlib_read_text(const char *path, char *buf, int cap) {
    FILE *f = fopen(path, "rb");
    int n = f ? (int)fread(buf, 1, (size_t)cap - 1, f) : -1;
    if (f) fclose(f);
    buf[n > 0 ? n : 0] = 0;
    return n;
}
int hlib_fault_filter(unsigned long code) { return code == EXCEPTION_ACCESS_VIOLATION ? EXCEPTION_EXECUTE_HANDLER : EXCEPTION_CONTINUE_SEARCH; }
void *hlib_target(int id) { return (void)id, NULL; } /* the script lock is not resolved in this test: its section says so */
void hlib_log(const char *msg) {
    char line[1200];
    int n = hlib_format(line, sizeof(line) - 2, "2026-11-26 21:37:24 %s", msg);
    line[n++] = '\r', line[n++] = '\n';
    if (g_tap) g_tap(line, n);
}
void hlib_logf(const char *fmt, ...) {
    char msg[1100];
    va_list ap;
    va_start(ap, fmt);
    hlib_vformat(msg, sizeof(msg), fmt, ap);
    va_end(ap);
    hlib_log(msg);
}
void hlib_log_n(int *counter, int cap, const char *fmt, ...) {
    char msg[1100];
    va_list ap;
    if ((*counter)++ >= cap) return;
    va_start(ap, fmt);
    hlib_vformat(msg, sizeof(msg), fmt, ap);
    va_end(ap);
    hlib_log(msg);
}
int hlib_config_int(const char *key, int dflt) { return (void)key, dflt; }
unsigned long long hlib_exe_addr(const void *p) { return (unsigned long long)(uintptr_t)p; }
uint32_t hlib_library_build(void) { return 0x1234567u; }
int hlib_module_count(void) { return 2; }
int hlib_module_state(int i, HlibModuleState *out) {
    ZeroMemory(out, sizeof(*out));
    out->name = i == 0 ? "trees" : "godmode";
    out->on = i == 0;
    return i < 2;
}
static int mode_on(void) { return 1; }
static const HlibStartMode k_mode = {0, 0, 0, "start_mode", mode_on};
static const HlibEdition k_edition = {"test", 0, 0, 0, 0, 0, &k_mode};
const HlibEdition *hlib_edition(void) { return &k_edition; }
void hlib_register_module(const HlibModule *m, int feature_class) { (void)m, (void)feature_class; }
/* the link helper's tool: registered with the core, its switch asked by name */
static const HlibTool *g_tool;
static int g_switch_on;
void hlib_register_tool(const HlibTool *t) { g_tool = t; }
int hlib_feature_on(const char *name) { return g_switch_on && !strcmp(name, "crash_report"); }
void hlib_tool_crash_report(void);
/* the heartbeats: the hang child's stand-in UI thread beats the UI frame */
static volatile LONG64 g_ui_beat;
static volatile LONG g_ui_thread;
uint64_t hlib_point_last(HlibPoint at, uint32_t *thread) {
    if (thread) *thread = at == HLIB_AT_UI_FRAME ? (uint32_t)g_ui_thread : 0;
    return at == HLIB_AT_UI_FRAME ? (uint64_t)g_ui_beat : 0;
}
int hlib_point_live(HlibPoint at) { return at == HLIB_AT_UI_FRAME; }
uint64_t hlib_present_last(uint32_t *thread) {
    if (thread) *thread = 0;
    return 0;
}
double hlib_load_ms(void) { return 1000.0; }
void crm_progress_install(void) {}

/* the link helper's tool: registered under the module's key, up only in the link start and with the switch on */
static void test_tool(void) {
    hlib_tool_crash_report();
    CHECK(g_tool && !strcmp(g_tool->module, "crash_report") && g_tool->start);
    g_switch_on = 1;
    CHECK(!g_tool->start("a dormant start", 0)); /* the helper library's own start brings the module up instead */
    g_switch_on = 0;
    CHECK(!g_tool->start("link helper", 1)); /* the switch is off by default: no filter taken, no thread */
}

/* the pure part */
static void test_buf_and_names(void) {
    char tiny[8], name[64];
    CrBuf b;
    cr_buf_init(&b, tiny, sizeof(tiny));
    cr_str(&b, "0123456789");
    CHECK(b.len == 7 && b.cut && !strcmp(tiny, "0123456"));
    char big[64];
    cr_buf_init(&b, big, sizeof(big));
    cr_hex(&b, 0xC0000005u, 8), cr_str(&b, " "), cr_hex(&b, 0x10, 16), cr_str(&b, " "), cr_dec(&b, -42);
    CHECK(!strcmp(big, "0xC0000005 0x0000000000000010 -42"));
    CHECK(!strcmp(cr_exception_name(CR_EXC_ACCESS_VIOLATION), "access violation"));
    CHECK(!strcmp(cr_exception_name(0x12345678u), ""));
    CHECK(cr_fatal_code(CR_EXC_ACCESS_VIOLATION) && !cr_fatal_code(CR_EXC_CPP) && !cr_fatal_code(CR_EXC_BREAKPOINT));
    CHECK(cr_vectored_code(CR_EXC_STACK_OVERFLOW) && !cr_vectored_code(CR_EXC_ACCESS_VIOLATION));
    cr_file_name("crash", 2026, 11, 6, 9, 5, 4, name, sizeof(name));
    CHECK(!strcmp(name, "crash-2026-11-06-09-05-04.txt"));
    cr_file_name("hang", 2026, 11, 29, 12, 30, 31, name, sizeof(name));
    CHECK(!strcmp(name, "hang-2026-11-29-12-30-31.txt"));
    cr_time_text(2026, 11, 6, 9, 5, 4, name, sizeof(name));
    CHECK(!strcmp(name, "2026-11-06 09:05:04"));
}

/* the script lock section: held (owner and depth), free, not readable */
static void test_script_lock_text(void) {
    char out[200];
    CrBuf b;
    cr_buf_init(&b, out, sizeof(out));
    cr_script_lock_put(&b, 1, 6464, 2);
    CHECK(strstr(out, "[script lock]") && strstr(out, "owner thread: 6464") && strstr(out, "depth: 2"));
    cr_buf_init(&b, out, sizeof(out));
    cr_script_lock_put(&b, 1, 0xFFFFFFFFu, 0);
    CHECK(strstr(out, "free") && !strstr(out, "owner thread"));
    cr_buf_init(&b, out, sizeof(out));
    cr_script_lock_put(&b, 0, 0, 0);
    CHECK(strstr(out, "not readable"));
}

/* the filters ours calls: added, put back, emptied, the newest kept when full */
static void test_links(void) {
    static const char a, b, c, d;
    const void *l[3];
    int n = cr_links_take(l, 0, 3, &a);
    n = cr_links_take(l, n, 3, &b);
    CHECK(n == 2 && l[0] == &a && l[1] == &b);
    CHECK(cr_links_take(l, n, 3, &a) == 1);    /* the first one put back: the one after it went */
    CHECK(cr_links_take(l, n, 3, NULL) == 0);  /* every filter taken away */
    n = cr_links_take(l, n, 3, &c);
    CHECK(n == 3 && cr_links_take(l, n, 3, &d) == 3 && l[2] == &d && l[0] == &a);
}

static void test_scrub(void) {
    static CrPrivacy p;
    char out[512];
    CrBuf b;
    const char *in = "docs D:\\Profiles\\Test Person\\Documents and d:/profiles/test person/x; user TestPerson, "
                     "TestPersonal stays; box TESTBOX-1. save accounts\\a1b2c3d4-e5f6-4789\\Nora\\save.a8s end\r\n"
                     "folder accounts/abc";
    CHECK(cr_privacy_add(&p, CR_SCRUB_PROFILE, "D:\\Profiles\\Test Person\\"));
    CHECK(cr_privacy_add(&p, CR_SCRUB_USER, "TestPerson"));
    CHECK(cr_privacy_add(&p, CR_SCRUB_USER, "testperson")); /* the same name again is kept once */
    CHECK(!cr_privacy_add(&p, CR_SCRUB_USER, "a"));         /* too short to replace safely */
    CHECK(cr_privacy_add(&p, CR_SCRUB_MACHINE, "TESTBOX-1"));
    cr_buf_init(&b, out, sizeof(out));
    cr_scrub(&p, in, (int)strlen(in), &b);
    CHECK(!strcmp(out, "docs %USERPROFILE%\\Documents and %USERPROFILE%/x; user <user>, TestPersonal stays; box "
                       "<machine>. save accounts\\<account>\\<profile>\\save.a8s end\r\nfolder accounts/<account>"));
}

static void test_modules(void) {
    CrModule m[2] = {{0x7ff600000000ull, 0x1000, 1, "Anno117.exe"}, {0x7ff800000000ull, 0x200, 2, "version.dll"}};
    char out[96];
    CrBuf b;
    CHECK(cr_module_of(m, 2, 0x7ff600000FFFull) == 0 && cr_module_of(m, 2, 0x7ff600001000ull) < 0);
    cr_buf_init(&b, out, sizeof(out));
    cr_where(&b, m, 2, 0x7ff800000010ull), cr_str(&b, " "), cr_where(&b, m, 2, 0x10);
    CHECK(!strcmp(out, "version.dll+0x10 0x0000000000000010"));
    const unsigned char rel32[7] = {0, 0, 0xE8, 1, 2, 3, 4}, reg[7] = {0, 0, 0, 0, 0x41, 0xFF, 0xD0};
    const unsigned char none[7] = {0x90, 0x90, 0x90, 0x90, 0x90, 0x90, 0x90};
    CHECK(cr_after_call(rel32) && cr_after_call(reg) && !cr_after_call(none));
}

static void test_ring(void) {
    static CrRing r;
    static char out[CR_RING_BYTES + 64];
    char line[64];
    CrBuf b;
    for (int i = 0; i < 5; i++) {
        int n = hlib_format(line, sizeof(line), "line %d\r\n", i);
        cr_ring_put(&r, line, n);
    }
    cr_buf_init(&b, out, sizeof(out));
    CHECK(cr_ring_tail(&r, 2, &b) == 2 && !strcmp(out, "line 3\r\nline 4\r\n"));
    cr_buf_init(&b, out, sizeof(out));
    CHECK(cr_ring_tail(&r, 200, &b) == 5 && !strncmp(out, "line 0\r\n", 8));
    for (int i = 0; i < 20000; i++) { /* past the ring's size: the oldest line kept starts whole */
        int n = hlib_format(line, sizeof(line), "wrapped %d\r\n", i);
        cr_ring_put(&r, line, n);
    }
    cr_buf_init(&b, out, sizeof(out));
    CHECK(cr_ring_tail(&r, 200, &b) == 200 && !strncmp(out, "wrapped 19800\r\n", 15));
    cr_buf_init(&b, out, sizeof(out));
    int all = cr_ring_tail(&r, 100000, &b);
    CHECK(all > 1000 && !strncmp(out, "wrapped ", 8));
}

static void test_loader_and_notes(void) {
    static CrNote notes[2];
    const char *log = "[info] Search mods...\n[info] Enabled mod: C:/old  (old@1)\n[info] Search mods...\n"
                      "[info] Enabled mod: C:/Users/x/mods/samplemod  (samplemod@0.1.1)\r\n"
                      "[info] Enabled mod: mods/plain-folder\r\n[info] Enabled mods: 2 (plus 0 nested)\n";
    char out[256];
    CrBuf b;
    cr_buf_init(&b, out, sizeof(out));
    CHECK(cr_loader_mods(log, (int)strlen(log), &b) == 2 && !strcmp(out, "samplemod@0.1.1\r\nplain-folder\r\n"));
    CHECK(cr_note_set(notes, 2, "branch", "first") && cr_note_set(notes, 2, "census", "listeners 4 -> 5\nmods 2 -> 2"));
    CHECK(cr_note_set(notes, 2, "branch", "vanilla") && !cr_note_set(notes, 2, "third", "x"));
    cr_buf_init(&b, out, sizeof(out));
    cr_notes_put(notes, 2, &b);
    CHECK(!strcmp(out, "branch: vanilla\r\ncensus: listeners 4 -> 5\r\n  mods 2 -> 2\r\n"));
}

/* a note whose text faults (a guard of the caller catches it) leaves the notes' lock free for the next note */
static DWORD WINAPI note_after_fault(LPVOID unused) {
    (void)unused;
    cr_note("census", "the next note");
    return 0;
}

static void test_note_fault(void) {
    __try {
        cr_note("census", (const char *)(uintptr_t)16);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
    HANDLE t = CreateThread(NULL, 0, note_after_fault, NULL, 0, NULL);
    CHECK(t && WaitForSingleObject(t, 2000) == WAIT_OBJECT_0);
    if (t) CloseHandle(t);
}

static void test_head(void) {
    static char out[16384];
    CrModule m[1] = {{0x7ff600000000ull, 0x100000, 1, "Anno117.exe"}};
    uint64_t frames[2] = {0x7ff600001234ull, 0x7ff600005678ull}, scan[1] = {0x7ff600009abcull}, at[1] = {0x28};
    CrFacts f = {0};
    CrBuf b;
    f.kind = CR_KIND_UNHANDLED, f.code = CR_EXC_ACCESS_VIOLATION, f.address = 0x7ff600001234ull, f.params = 2;
    f.param[0] = 0, f.param[1] = 0x10, f.thread_id = 77, f.frames = frames, f.frame_count = 2, f.walk_end = "complete";
    f.scan = scan, f.scan_at = at, f.scan_count = 1, f.modules = m, f.module_count = 1, f.step = "mods pass";
    lstrcpyA(f.time, "2026-11-26 21:37:24");
    cr_buf_init(&b, out, sizeof(out));
    cr_report_head(&b, &f);
    CHECK(strstr(out, "crash report, version 1\r\n") && strstr(out, "It holds no copy of the game's memory."));
    CHECK(strstr(out, "kind: unhandled\r\n") && strstr(out, "step: mods pass\r\n") && strstr(out, "thread: 77\r\n"));
    CHECK(strstr(out, "code: 0xC0000005 (access violation)\r\n") && strstr(out, "address: Anno117.exe+0x1234\r\n"));
    CHECK(strstr(out, "access: reading 0x0000000000000010\r\n") && strstr(out, "rip: 0x0000000000000000\r\n"));
    CHECK(strstr(out, "[stack]\r\n0: Anno117.exe+0x1234\r\n1: Anno117.exe+0x5678\r\nwalk: complete\r\n"));
    CHECK(strstr(out, "[stack scan]\r\nrsp+0x28: Anno117.exe+0x9ABC\r\n") && !b.cut);
}

/* the stall decision: one report per stall, again only after a beat ended it, at most CR_HANG_REPORTS a start */
static void test_stall(void) {
    CrStall s = {0};
    CHECK(cr_stall_step(&s, 50000, 0, 20000) == CR_STALL_NONE);     /* no UI frame yet: nothing to compare */
    CHECK(cr_stall_step(&s, 50000, 40000, 0) == CR_STALL_NONE);     /* the watch off */
    CHECK(cr_stall_step(&s, 59999, 40000, 20000) == CR_STALL_NONE); /* just under the limit */
    CHECK(cr_stall_step(&s, 60000, 40000, 20000) == CR_STALL_REPORT && s.reports == 1 && s.stalled_at == 40000);
    CHECK(cr_stall_step(&s, 90000, 40000, 20000) == CR_STALL_NONE); /* the same stall: no second report */
    CHECK(cr_stall_step(&s, 91000, 90500, 20000) == CR_STALL_ENDED && s.stalled_at == 40000);
    CHECK(cr_stall_step(&s, 92000, 91900, 20000) == CR_STALL_NONE);
    CHECK(cr_stall_step(&s, 30000, 91900, 20000) == CR_STALL_NONE); /* a beat newer than now (a race): no stall */
    for (int i = 2; i <= CR_HANG_REPORTS; i++) {
        uint64_t beat = 100000ull * (uint64_t)i;
        CHECK(cr_stall_step(&s, beat + 20000, beat, 20000) == CR_STALL_REPORT && s.reports == i);
        CHECK(cr_stall_step(&s, beat + 21000, beat + 20500, 20000) == CR_STALL_ENDED);
    }
    CHECK(cr_stall_step(&s, 2000000, 1000000, 20000) == CR_STALL_SEEN && s.reports == CR_HANG_REPORTS);
    uint64_t next = 0;
    CHECK(cr_due(&next, 5000, 10000) && next == 15000 && !cr_due(&next, 14999, 10000) && cr_due(&next, 15000, 10000));
}

/* the function table's lookup, the states' changes */
static void test_functions_and_states(void) {
    const uint32_t table[] = {0x1000, 0x1010, 1, 0x1010, 0x1080, 2, 0x2000, 0x2400, 3};
    CHECK(cr_function_at(table, 3, 0x1000) == 0 && cr_function_at(table, 3, 0x100F) == 0);
    CHECK(cr_function_at(table, 3, 0x1010) == 1 && cr_function_at(table, 3, 0x23FF) == 2);
    CHECK(cr_function_at(table, 3, 0xFFF) < 0 && cr_function_at(table, 3, 0x1080) < 0 && cr_function_at(table, 3, 0x2400) < 0);
    CHECK(cr_function_at(table, 0, 0x1000) < 0);
    uint32_t before[CR_UI_WORDS] = {0}, now[CR_UI_WORDS] = {0};
    CrStateChange c[4];
    before[0] = 1u << 12, before[1] = 1u << 12;      /* 12 and 44 active */
    now[1] = (1u << 12) | (1u << 28), now[7] = 1u << 31; /* 44 stays, 60 and 255 come, 12 goes */
    int n = cr_states_diff(before, now, c, 4);
    CHECK(n == 3 && c[0].id == 12 && !c[0].entered && c[1].id == 60 && c[1].entered && c[2].id == 255 && c[2].entered);
    CHECK(cr_states_diff(before, now, c, 1) == 1 && c[0].id == 12);
    CHECK(cr_states_diff(now, now, c, 4) == 0);
}

static void test_hang_text(void) {
    static char out[8192];
    CrModule m[1] = {{0x7ff600000000ull, 0x100000, 1, "Anno117.exe"}};
    CrBeat beats[3] = {{"ui frame", 40000, 4242, 1}, {"game step", 0, 0, 1}, {"present", 0, 0, 0}};
    uint64_t frames[2] = {0x7ff600001234ull, 0x7ff812340000ull}, scan[1] = {0x7ff600009abcull}, at[1] = {0x28};
    CrHangFacts f = {0};
    CrBuf b;
    lstrcpyA(f.time, "2026-11-29 12:30:31");
    f.now_ms = 63000, f.limit_ms = 20000, f.number = 1, f.beats = beats, f.beat_count = 3, f.frames = 2322;
    f.last_state = "EpilepsyWarning", f.last_state_id = 12, f.last_state_ms = 31500, f.active = "Game (44), EpilepsyWarning (12)";
    cr_buf_init(&b, out, sizeof(out));
    cr_hang_head(&b, &f);
    CHECK(strstr(out, "hang report, version 1\r\n") && strstr(out, "It holds no copy of the game's memory.") && !b.cut);
    CHECK(strstr(out, "[hang]\r\ntime: 2026-11-29 12:30:31\r\nreport: 1 of at most 4 "));
    CHECK(strstr(out, "limit: 20.0 s\r\nui frame: 23.0 s ago, thread 4242\r\ngame step: never\r\npresent: not observed\r\n"));
    CHECK(strstr(out, "ui frames: 2322\r\nlast state: EpilepsyWarning (id 12), entered 31.5 s ago\r\ntitle reached: no\r\n"));
    CHECK(strstr(out, "active states: Game (44), EpilepsyWarning (12)\r\n"));
    CrThreadFacts t = {0};
    t.id = 4242, t.role = "UI thread (the UI frame's)", t.name = "", t.state = CR_THREAD_WALKED;
    t.frames = frames, t.frame_count = 2, t.walk_end = "complete", t.scan = scan, t.scan_at = at, t.scan_count = 1;
    t.modules = m, t.module_count = 1;
    cr_buf_init(&b, out, sizeof(out));
    cr_thread_put(&b, &t);
    CHECK(!strcmp(out, "\r\n[thread]\r\nid: 4242\r\nrole: UI thread (the UI frame's)\r\nstate: walked\r\n0: Anno117.exe+0x1234\r\n"
                       "1: 0x00007FF812340000\r\nwalk: complete\r\nscan rsp+0x28: Anno117.exe+0x9ABC\r\n"));
    t.state = CR_THREAD_EXITED, t.role = "", t.name = "Worker";
    cr_buf_init(&b, out, sizeof(out));
    cr_thread_put(&b, &t);
    CHECK(!strcmp(out, "\r\n[thread]\r\nid: 4242\r\nname: Worker\r\nstate: exited\r\n"));
}

/* the child processes */
static LONG WINAPI stand_in(EXCEPTION_POINTERS *ep) { /* the game's reporter: it ends the process, quietly */
    char path[MAX_PATH], marker[MAX_PATH];
    WIN32_FIND_DATAA found;
    hlib_format(path, sizeof(path), "%s/log/crash-*.txt", g_dir);
    HANDLE h = FindFirstFileA(path, &found);
    hlib_format(marker, sizeof(marker), "%s/chained.txt", g_dir);
    FILE *f = fopen(marker, "wb");
    if (f) fputs(h != INVALID_HANDLE_VALUE ? "after the report" : "before the report", f), fclose(f);
    if (h != INVALID_HANDLE_VALUE) FindClose(h);
    (void)ep;
    return EXCEPTION_EXECUTE_HANDLER;
}

/* a filter set after ours that calls the one it replaced (ours), as an overlay's filter does */
static LPTOP_LEVEL_EXCEPTION_FILTER g_after_prev;
static volatile LONG g_after_calls;
static LONG WINAPI after_ours(EXCEPTION_POINTERS *ep) {
    InterlockedIncrement(&g_after_calls);
    if (g_after_calls > 1) return EXCEPTION_CONTINUE_SEARCH; /* without the chain's order: ours called it again */
    return g_after_prev ? g_after_prev(ep) : EXCEPTION_CONTINUE_SEARCH;
}

static volatile int *g_null_page = (volatile int *)(uintptr_t)16;
__declspec(noinline) static void crash_inner(int v) { *g_null_page = v; }
__declspec(noinline) static void crash_mid(int v) { crash_inner(v + 1); }
__declspec(noinline) static void crash_outer(int v) { crash_mid(v + 1); }
#pragma warning(disable : 4717) /* the overflow is the point */
__declspec(noinline) static int overflow(int depth) {
    volatile char pad[4096];
    pad[0] = (char)depth;
    return overflow(depth + 1) + pad[0];
}

/* the hang child: a stand-in UI thread beats, then blocks; another thread starts threads that end at once all along */
static HANDLE g_resume;
static volatile LONG g_churn_stop;
__declspec(noinline) static void ui_blocked_inner(void) { WaitForSingleObject(g_resume, INFINITE); }
__declspec(noinline) static void ui_blocked(void) { ui_blocked_inner(); }
static DWORD WINAPI ui_stand_in(LPVOID unused) {
    (void)unused;
    InterlockedExchange(&g_ui_thread, (LONG)GetCurrentThreadId());
    for (;;) {
        for (int i = 0; i < 25; i++) InterlockedExchange64(&g_ui_beat, (LONG64)GetTickCount64()), Sleep(20);
        ui_blocked();
    }
}
static DWORD WINAPI short_lived(LPVOID unused) { return (DWORD)(uintptr_t)unused; }
static DWORD WINAPI churn(LPVOID unused) {
    (void)unused;
    while (!g_churn_stop) {
        HANDLE t = CreateThread(NULL, 0, short_lived, NULL, 0, NULL);
        if (t) CloseHandle(t);
        Sleep(1);
    }
    return 0;
}

static char g_report[CR_RING_BYTES * 4];

/* the reports of a kind ("crash", "hang") in the log folder; the which-th (by name, so by time) read into g_report */
static int read_reports(const char *kind, int which) {
    char path[MAX_PATH];
    WIN32_FIND_DATAA found;
    int n = 0;
    g_report[0] = 0;
    hlib_format(path, sizeof(path), "%s/log/%s-*.txt", g_dir, kind);
    HANDLE h = FindFirstFileA(path, &found);
    if (h == INVALID_HANDLE_VALUE) return 0;
    do {
        if (n++ != which) continue;
        hlib_format(path, sizeof(path), "%s/log/%s", g_dir, found.cFileName);
        hlib_read_text(path, g_report, sizeof(g_report));
    } while (FindNextFileA(h, &found));
    FindClose(h);
    return n;
}

static int has(const char *text) { return strstr(g_report, text) != NULL; }

static int hang_reports_done(void) {
    int done = 0, n = read_reports("hang", 0);
    for (int i = 0; i < n; i++) done += read_reports("hang", i) && has("\r\n[end]\r\n");
    return done;
}

static int wait_reports(int n, DWORD ms) {
    for (DWORD waited = 0; waited < ms; waited += 100) {
        if (hang_reports_done() >= n) return 1;
        Sleep(100);
    }
    return 0;
}

static int hang_child(void) {
    lstrcpyA(crm_progress.names[12], "TestState");
    crm_progress.named[12] = 1, crm_progress.last_id = 12, crm_progress.last_ms = (LONG64)GetTickCount64();
    crm_progress.active[0] = 1 << 12;
    g_resume = CreateEventA(NULL, FALSE, FALSE, NULL);
    cr_hang_limit(1000);
    HANDLE ui = CreateThread(NULL, 0, ui_stand_in, NULL, 0, NULL), other = CreateThread(NULL, 0, churn, NULL, 0, NULL);
    if (!g_resume || !ui || !other) return 8;
    if (!wait_reports(1, 15000)) return 5;
    SetEvent(g_resume); /* the stall ends: the stand-in beats again, then blocks again */
    if (!wait_reports(2, 15000)) return 6;
    Sleep(2500); /* the second stall goes on: no third report */
    InterlockedExchange(&g_churn_stop, 1);
    return hang_reports_done() == 2 ? 0 : 7;
}

static int child(const char *what) {
    char loader[MAX_PATH];
    SetErrorMode(SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX);
    SetUnhandledExceptionFilter(stand_in);
    hlib_format(loader, sizeof(loader), "%s/mods/mod-loader.log", g_dir);
    FILE *f = fopen(loader, "wb");
    if (f) fputs("[info] Search mods...\n[info] Enabled mod: D:/Profiles/Test Person/mods/samplemod  (samplemod@0.1.1)\n", f), fclose(f);
    hlib_format(loader, sizeof(loader), "%s/log/helper-library.log", g_dir); /* the lines before the start */
    f = fopen(loader, "wb");
    if (f) {
        fputs("2026-11-26 21:37:24 documents folder: D:\\Profiles\\Test Person\\Documents\r\n", f);
        fputs("2026-11-26 21:37:24 profile: accounts\\a1b2c3d4-e5f6-4789-a012-3456789abcde\\Nora\\game.a8s on TESTBOX-1 "
              "for TestPerson\r\n", f);
        fclose(f);
    }
    cr_note("branch", "test-branch");
    if (!cr_report_start(5000)) return 3;
    hlib_log("after the start: TestPerson"); /* through the tap */
    if (!strcmp(what, "av")) crash_outer(1);
    if (!strcmp(what, "overflow")) return overflow(0);
    if (!strcmp(what, "chain")) { /* the writer's thread takes the top again within a second */
        g_after_prev = SetUnhandledExceptionFilter(after_ours);
        Sleep(2500);
        crash_outer(1);
    }
    if (!strcmp(what, "step")) {
        cr_step("test step");
        for (int i = 0; i < 2; i++) { /* the second fault of the step is not written again */
            __try {
                crash_outer(i);
            } __except (EXCEPTION_EXECUTE_HANDLER) {
            }
        }
        cr_step_done();
        return 0;
    }
    if (!strcmp(what, "hang")) return hang_child();
    return 4;
}

/* the child's one crash report, read whole; how many it wrote */
static int read_report(void) { return read_reports("crash", 0); }

static void clean_dir(void) {
    char path[MAX_PATH];
    WIN32_FIND_DATAA found;
    const char *const subs[] = {"log", "mods", ""};
    for (int s = 0; s < 3; s++) {
        hlib_format(path, sizeof(path), "%s/%s%s*", g_dir, subs[s], s < 2 ? "/" : "");
        HANDLE h = FindFirstFileA(path, &found);
        if (h == INVALID_HANDLE_VALUE) continue;
        do {
            if (found.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) continue;
            hlib_format(path, sizeof(path), "%s/%s%s%s", g_dir, subs[s], s < 2 ? "/" : "", found.cFileName);
            DeleteFileA(path);
        } while (FindNextFileA(h, &found));
        FindClose(h);
    }
}

static DWORD run_child(const char *self, const char *what) {
    char cmd[MAX_PATH * 2];
    STARTUPINFOA si = {sizeof(si)};
    PROCESS_INFORMATION pi;
    DWORD code = 1;
    clean_dir();
    hlib_format(cmd, sizeof(cmd), "\"%s\" child %s", self, what);
    if (!CreateProcessA(self, cmd, NULL, NULL, FALSE, 0, NULL, NULL, &si, &pi)) return 2;
    WaitForSingleObject(pi.hProcess, 60000);
    GetExitCodeProcess(pi.hProcess, &code);
    CloseHandle(pi.hProcess), CloseHandle(pi.hThread);
    return code;
}

static void check_private(void) {
    CHECK(!has("Test Person") && !has("TestPerson") && !has("TESTBOX-1") && !has("Nora") && !has("a1b2c3d4"));
    CHECK(has("documents folder: %USERPROFILE%\\Documents") && has("accounts\\<account>\\<profile>\\game.a8s"));
    CHECK(has("on <machine> for <user>"));
}

static void test_unhandled(const char *self) {
    char marker[MAX_PATH], text[64];
    CHECK(run_child(self, "av") == CR_EXC_ACCESS_VIOLATION);
    CHECK(read_report() == 1);
    CHECK(has("kind: unhandled\r\n") && has("code: 0xC0000005 (access violation)\r\n"));
    CHECK(has("access: writing 0x0000000000000010\r\n") && has("address: crashreport_test.exe+0x"));
    CHECK(has("[stack]\r\n0: crashreport_test.exe+0x") && has("\r\n2: crashreport_test.exe+0x"));
    CHECK(has("[registers]\r\nrax: 0x") && has("[modules]\r\ncrashreport_test.exe base 0x"));
    CHECK(has("[builds]\r\ngame: crashreport_test.exe stamp 0x") && has("library build: 0x01234567 stamp "));
    CHECK(has("[library modules on]\r\ntrees\r\n") && !has("godmode"));
    CHECK(has("[notes]\r\nstart_mode: on\r\nbranch: test-branch\r\n"));
    CHECK(has("[thread name]\r\nname: ") && has("[mods]\r\nsamplemod@0.1.1\r\n"));
    CHECK(has("[log]\r\n2026-11-26 21:37:24 documents folder:") && has("\r\n[end]\r\n"));
    CHECK(has("2026-11-26 21:37:24 after the start: <user>\r\n"));
    check_private();
    hlib_format(marker, sizeof(marker), "%s/chained.txt", g_dir);
    CHECK(hlib_read_text(marker, text, sizeof(text)) > 0 && !strcmp(text, "after the report"));
}

static void test_step(const char *self) {
    CHECK(run_child(self, "step") == 0);
    CHECK(read_report() == 1);
    CHECK(has("kind: first chance in a warm-switch step\r\n") && has("step: test step\r\n"));
    CHECK(has("warm_switch_step: 1 test step (running)\r\n") && has("\r\n[end]\r\n"));
    check_private();
}

/* a filter set after ours that calls ours back: ours then calls the one before it (the game's reporter), once each */
static void test_chain(const char *self) {
    char marker[MAX_PATH], text[64];
    CHECK(run_child(self, "chain") == CR_EXC_ACCESS_VIOLATION);
    CHECK(read_report() == 1);
    CHECK(has("kind: unhandled\r\n") && has("\r\n[end]\r\n"));
    hlib_format(marker, sizeof(marker), "%s/chained.txt", g_dir);
    CHECK(hlib_read_text(marker, text, sizeof(text)) > 0 && !strcmp(text, "after the report"));
}

static void test_overflow(const char *self) {
#ifdef __SANITIZE_ADDRESS__
    (void)self; /* ASan's frames of redzones jump the guard page: the child dies of an access violation, not an overflow */
    return;
#endif
    CHECK(run_child(self, "overflow") == CR_EXC_STACK_OVERFLOW);
    CHECK(read_report() == 1);
    CHECK(has("kind: first chance, fatal\r\n") && has("code: 0xC00000FD (stack overflow)\r\n") && has("\r\n[end]\r\n"));
}

/* the text of the first [thread] section that holds what */
static const char *thread_of(const char *what, char *out, int cap) {
    const char *at = strstr(g_report, what), *start = at, *end;
    out[0] = 0;
    if (!at) return out;
    while (start > g_report && strncmp(start, "[thread]", 8)) start--;
    end = strstr(at, "[thread]");
    if (!end) end = strstr(at, "[builds]");
    int n = end ? (int)(end - start) : (int)strlen(start);
    lstrcpynA(out, start, n + 1 < cap ? n + 1 : cap);
    return out;
}

/* a UI thread that blocks: one report per stall, the UI thread first and walked into its own frames, no third report */
static void test_hang(const char *self) {
    static char section[8192];
    CHECK(run_child(self, "hang") == 0);
    CHECK(read_reports("hang", 0) == 2);
    CHECK(has("Anno 117 helper library hang report, version 1\r\n") && has("report: 1 of at most 4 "));
    CHECK(has("limit: 1.0 s\r\nui frame: ") && has(" s ago, thread ") && has("present: not observed\r\n"));
    CHECK(has("last state: TestState (id 12), entered ") && has("active states: TestState (12)\r\n"));
    const char *first = strstr(g_report, "\r\n[thread]\r\nid: ");
    CHECK(first && strstr(first, "role: UI thread (the UI frame's)") == strstr(g_report, "role: UI thread"));
    thread_of("role: UI thread (the UI frame's)", section, sizeof(section));
    CHECK(strstr(section, "state: walked\r\n0: ") && strstr(section, "crashreport_test.exe+0x"));
    CHECK(strstr(section, "scan rsp+0x"));
    CHECK(has("role: main thread (the process's oldest)") && has("state: this report's writer, not walked\r\n"));
    CHECK(has("[builds]\r\ngame: crashreport_test.exe") && has("[notes]\r\n") && has("[log]\r\n") && has("\r\n[end]\r\n"));
    check_private();
    CHECK(read_reports("hang", 1) == 2 && has("report: 2 of at most 4 "));
    CHECK(has("written (report 1, at most 4)") && has("hang report: the UI frame came again after "));
}

int main(int argc, char **argv) {
    char self[MAX_PATH];
    if (argc == 3 && !strcmp(argv[1], "child")) {
        GetEnvironmentVariableA("CR_TEST_DIR", g_dir, MAX_PATH);
        return child(argv[2]);
    }
    test_tool();
    test_buf_and_names();
    test_script_lock_text();
    test_links();
    test_scrub();
    test_modules();
    test_ring();
    test_loader_and_notes();
    test_note_fault();
    test_head();
    test_stall();
    test_functions_and_states();
    test_hang_text();
    GetModuleFileNameA(NULL, self, MAX_PATH);
    GetTempPathA(MAX_PATH, g_dir);
    hlib_format(g_dir + lstrlenA(g_dir), MAX_PATH - lstrlenA(g_dir), "crashreport_test_%lu", GetCurrentProcessId());
    char sub[MAX_PATH];
    CreateDirectoryA(g_dir, NULL);
    hlib_format(sub, sizeof(sub), "%s/log", g_dir), CreateDirectoryA(sub, NULL);
    hlib_format(sub, sizeof(sub), "%s/mods", g_dir), CreateDirectoryA(sub, NULL);
    SetEnvironmentVariableA("CR_TEST_DIR", g_dir);
    SetEnvironmentVariableA("USERPROFILE", "D:\\Profiles\\Test Person");
    SetEnvironmentVariableA("USERNAME", "TestPerson");
    SetEnvironmentVariableA("COMPUTERNAME", "TESTBOX-1");
    test_unhandled(self);
    test_chain(self);
    test_step(self);
    test_overflow(self);
    test_hang(self);
    clean_dir();
    hlib_format(sub, sizeof(sub), "%s/log", g_dir), RemoveDirectoryA(sub);
    hlib_format(sub, sizeof(sub), "%s/mods", g_dir), RemoveDirectoryA(sub);
    RemoveDirectoryA(g_dir);
    printf("crashreport_test: %s\n", fails ? "FAILED" : "ok");
    HOSTTEST_END("crashreport_test");
}
