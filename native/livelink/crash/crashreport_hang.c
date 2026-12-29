/* The stall watch and the hang report: once a second on the crash report's writer thread, the UI frame's heartbeat
   against hang_report_s. A stall writes log/hang-<date>-<time>.txt: the heartbeats, the last UI states and every
   thread's stack, each thread suspended alone for its own walk. What uses the heap or a lock (the thread list, the
   names, the file) comes before any suspension, and nothing calls the game. Also the start's "still starting" line
   while the title has not been reached. The decision and the text are pure (crashreport_logic.c). */
#include "crashreport.h"
#include "crashreport_module.h"
#include "hlib.h"
#include "targets.h"
#include "util.h"

#include <tlhelp32.h>

#define HANG_THREADS 512 /* [I] the threads one report walks; a started game runs well under that */
#define HANG_NAME 64
#define HANG_ROLE 128
#define STARTING_PERIOD_MS 10000 /* [I] the "still starting" line's period */
#define STARTING_LINES 180       /* [I] 30 minutes of that line, then it stops */
#define STALL_LINES 16           /* [I] each of the lines a stall past the cap and a stall's end write, per start */

enum { RANK_UI, RANK_MAIN, RANK_SIM, RANK_RENDER, RANK_OTHER };

CrmProgress crm_progress = {.last_id = -1};

static volatile LONG64 s_limit_ms;
static CrStall s_stall;
static uint64_t s_next_starting;
static int s_starting_lines, s_seen_lines, s_ended_lines;

typedef struct {
    DWORD id;
    HANDLE h;
    FILETIME created;
    ULONG_PTR stack_high;
    int rank;
    char name[HANG_NAME], role[HANG_ROLE];
} HangThread;
static HangThread s_threads[HANG_THREADS];
static int s_thread_count;
static CONTEXT s_context;
static uint64_t s_frames[CRM_FRAMES], s_scan[CRM_SCAN], s_scan_at[CRM_SCAN];
static char s_active[CR_ACTIVE_TEXT];

/* ThreadBasicInformation of NtQueryInformationThread: the thread block's address gives the stack's top */
typedef struct {
    LONG exit_status;
    PVOID teb;
    ULONG_PTR client[2], affinity;
    LONG priority, base_priority;
} ThreadBasic;
typedef LONG(WINAPI *QueryThreadFn)(HANDLE, ULONG, PVOID, ULONG, PULONG);

void cr_hang_limit(unsigned long limit_ms) { InterlockedExchange64(&s_limit_ms, (LONG64)limit_ms); }

/* The function table entry from the image's own exception directory: no lock, unlike RtlLookupFunctionEntry, which
   can wait for the loader's table while a suspended thread holds it. Called inside the walk's guard. */
static PRUNTIME_FUNCTION image_lookup(DWORD64 pc, DWORD64 *base) {
    int i = cr_module_of(crm_modules, crm_module_count, pc);
    if (i < 0) return NULL;
    const unsigned char *image = (const unsigned char *)(ULONG_PTR)crm_modules[i].base;
    const IMAGE_NT_HEADERS *nt = (const IMAGE_NT_HEADERS *)(image + ((const IMAGE_DOS_HEADER *)image)->e_lfanew);
    const IMAGE_DATA_DIRECTORY *d = &nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_EXCEPTION];
    if (!d->VirtualAddress || d->Size < sizeof(RUNTIME_FUNCTION)) return NULL;
    const uint32_t *table = (const uint32_t *)(image + d->VirtualAddress);
    int k = cr_function_at(table, (int)(d->Size / sizeof(RUNTIME_FUNCTION)), (uint32_t)(pc - (DWORD64)(ULONG_PTR)image));
    if (k < 0) return NULL;
    PRUNTIME_FUNCTION fn = (PRUNTIME_FUNCTION)(table + 3 * k);
    if (fn->UnwindData & 1u) fn = (PRUNTIME_FUNCTION)(image + (fn->UnwindData & ~1u)); /* an entry that names another */
    *base = (DWORD64)(ULONG_PTR)image;
    return fn;
}

/* the heap and the kernel's locks: while every thread runs */
static void thread_facts(HangThread *t, QueryThreadFn query) {
    FILETIME exited, kernel, user;
    ThreadBasic basic;
    crm_thread_name(t->h, t->name, sizeof(t->name));
    GetThreadTimes(t->h, &t->created, &exited, &kernel, &user);
    if (!query || query(t->h, 0, &basic, sizeof(basic), NULL) != 0 || !basic.teb) return;
    __try {
        t->stack_high = (ULONG_PTR)((const NT_TIB *)basic.teb)->StackBase;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        t->stack_high = 0;
    }
}

static void gather_threads(void) {
    HMODULE nt = GetModuleHandleA("ntdll.dll");
    QueryThreadFn query = nt ? (QueryThreadFn)(void *)GetProcAddress(nt, "NtQueryInformationThread") : NULL;
    THREADENTRY32 te;
    DWORD pid = GetCurrentProcessId();
    s_thread_count = 0;
    HANDLE snap = CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0);
    if (snap == INVALID_HANDLE_VALUE) return;
    te.dwSize = sizeof(te);
    for (BOOL ok = Thread32First(snap, &te); ok && s_thread_count < HANG_THREADS; ok = Thread32Next(snap, &te)) {
        if (te.th32OwnerProcessID != pid) continue;
        HangThread *t = &s_threads[s_thread_count++];
        ZeroMemory(t, sizeof(*t));
        t->id = te.th32ThreadID;
        t->rank = RANK_OTHER;
        if (t->id == crm_writer_thread) continue;
        t->h = OpenThread(THREAD_SUSPEND_RESUME | THREAD_GET_CONTEXT | THREAD_QUERY_INFORMATION, FALSE, t->id);
        if (t->h) thread_facts(t, query);
    }
    CloseHandle(snap);
}

static void role_add(HangThread *t, int rank, const char *text) {
    CrBuf b;
    cr_buf_init(&b, t->role, HANG_ROLE);
    b.len = lstrlenA(t->role);
    if (b.len) cr_str(&b, "; ");
    cr_str(&b, text);
    if (rank < t->rank) t->rank = rank;
}

/* the roles the library knows, then the order: the threads with a role first, each group by id */
static void sort_threads(void) {
    uint32_t ui, sim, meta, render;
    int oldest = -1;
    hlib_point_last(HLIB_AT_UI_FRAME, &ui);
    hlib_point_last(HLIB_AT_GAME_STEP, &sim);
    hlib_point_last(HLIB_AT_META_STEP, &meta);
    hlib_present_last(&render);
    if (!sim) sim = meta;
    for (int i = 0; i < s_thread_count; i++) {
        const FILETIME *c = &s_threads[i].created;
        if (s_threads[i].h && (c->dwHighDateTime || c->dwLowDateTime) &&
            (oldest < 0 || CompareFileTime(c, &s_threads[oldest].created) < 0))
            oldest = i;
    }
    for (int i = 0; i < s_thread_count; i++) {
        HangThread *t = &s_threads[i];
        if (ui && t->id == ui) role_add(t, RANK_UI, "UI thread (the UI frame's)");
        if (i == oldest) role_add(t, RANK_MAIN, "main thread (the process's oldest)");
        if (sim && t->id == sim) role_add(t, RANK_SIM, "simulation thread (the game step's)");
        if (render && t->id == render) role_add(t, RANK_RENDER, "render thread (the present's)");
    }
    for (int i = 1; i < s_thread_count; i++) { /* insertion sort: no heap, a few hundred entries */
        HangThread t = s_threads[i];
        int j = i - 1;
        while (j >= 0 && (s_threads[j].rank > t.rank || (s_threads[j].rank == t.rank && s_threads[j].id > t.id))) {
            s_threads[j + 1] = s_threads[j];
            j--;
        }
        s_threads[j + 1] = t;
    }
}

/* Only this thread stops, and only for the walk: no lock, no heap, no call into the game until it runs again. */
static int walk_thread(const HangThread *t, CrThreadFacts *f) {
    int state = CR_THREAD_UNREAD;
    if (WaitForSingleObject(t->h, 0) == WAIT_OBJECT_0) return CR_THREAD_EXITED;
    if (SuspendThread(t->h) == (DWORD)-1) return WaitForSingleObject(t->h, 0) == WAIT_OBJECT_0 ? CR_THREAD_EXITED : state;
    __try {
        s_context.ContextFlags = CONTEXT_CONTROL | CONTEXT_INTEGER;
        if (GetThreadContext(t->h, &s_context)) {
            ULONG_PTR rsp = (ULONG_PTR)s_context.Rsp;
            f->walk_end = crm_walk(&s_context, image_lookup, s_frames, &f->frame_count);
            f->scan_count = t->rank < RANK_OTHER ? crm_scan(rsp, t->stack_high, s_scan, s_scan_at) : 0;
            state = CR_THREAD_WALKED;
        }
    } __finally {
        ResumeThread(t->h);
    }
    return state;
}

static void thread_section(HANDLE h, CrBuf *b, const HangThread *t) {
    CrThreadFacts f;
    ZeroMemory(&f, sizeof(f));
    f.id = t->id, f.role = t->role, f.name = t->name;
    f.frames = s_frames, f.scan = s_scan, f.scan_at = s_scan_at;
    f.modules = crm_modules, f.module_count = crm_module_count;
    if (t->id == crm_writer_thread) f.state = CR_THREAD_WRITER;
    else f.state = t->h ? walk_thread(t, &f) : CR_THREAD_UNREAD;
    cr_thread_put(b, &f);
    crm_flush(h, b);
}

static void active_text(void) {
    CrBuf b;
    cr_buf_init(&b, s_active, sizeof(s_active));
    for (int id = 0; id < CR_UI_STATES; id++) {
        if (!(((ULONG)crm_progress.active[id / 32] >> (id % 32)) & 1u)) continue;
        if (b.len) cr_str(&b, ", ");
        cr_str(&b, crm_progress.named[id] ? crm_progress.names[id] : "?");
        cr_str(&b, " ("), cr_dec(&b, id), cr_str(&b, ")");
    }
}

static void hang_head(CrBuf *b, uint64_t now, int number) {
    CrBeat beats[5] = {{"ui frame"}, {"game step"}, {"meta step"}, {"session step"}, {"present"}};
    static const HlibPoint points[4] = {HLIB_AT_UI_FRAME, HLIB_AT_GAME_STEP, HLIB_AT_META_STEP, HLIB_AT_SESSION_STEP};
    CrHangFacts f;
    SYSTEMTIME t;
    ZeroMemory(&f, sizeof(f));
    for (int i = 0; i < 4; i++) {
        beats[i].last_ms = hlib_point_last(points[i], &beats[i].thread);
        beats[i].observed = hlib_point_live(points[i]);
    }
    beats[4].last_ms = hlib_present_last(&beats[4].thread);
    beats[4].observed = beats[4].last_ms != 0;
    GetLocalTime(&t);
    cr_time_text(t.wYear, t.wMonth, t.wDay, t.wHour, t.wMinute, t.wSecond, f.time, sizeof(f.time));
    f.now_ms = now, f.limit_ms = (uint64_t)s_limit_ms, f.number = number;
    f.beats = beats, f.beat_count = 5;
    f.frames = crm_progress.frames;
    LONG id = crm_progress.last_id;
    f.last_state = id >= 0 && id < CR_UI_STATES ? (crm_progress.named[id] ? crm_progress.names[id] : "?") : "";
    f.last_state_id = id, f.last_state_ms = (uint64_t)crm_progress.last_ms;
    f.title_reached = crm_progress.title_reached;
    active_text();
    f.active = s_active;
    cr_hang_head(b, &f);
}

/* the script engine's lock, read where the library keeps its row (its layout). A hang whose render thread waits on
   it is named by the owner and depth; the engine's own mod pass returns with no level held, so a level that stays
   came from a script call that ended in a caught fault. */
static void lock_section(CrBuf *b) {
    const unsigned char *m = (const unsigned char *)hlib_target(T_DATA_SCRIPT_LOCK);
    uint32_t owner = 0xFFFFFFFFu;
    int depth = 0, readable = 0;
    if (m) {
        __try {
            owner = *(const volatile uint32_t *)(m + T_OFF_SCRIPTLOCK_OWNER);
            depth = *(const volatile int *)(m + T_OFF_SCRIPTLOCK_COUNT);
            readable = 1;
        } __except (hlib_fault_filter(GetExceptionCode())) {
            readable = 0;
        }
    }
    cr_script_lock_put(b, readable, owner, depth);
}

/* one report: the head first, then the threads (the heap's part before any suspension), then the rest */
static int write_hang(uint64_t now, int number, char *name, int cap) {
    CrBuf b;
    crm_gather_modules();
    HANDLE h = crm_open_report("hang", name, cap);
    if (h == INVALID_HANDLE_VALUE) return 0;
    crm_text_begin(&b);
    __try {
        hang_head(&b, now, number);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        cr_str(&b, "\r\n(the collector faulted in its first section)\r\n");
    }
    crm_flush(h, &b);
    crm_section(h, &b, lock_section, "script lock");
    gather_threads();
    sort_threads();
    for (int i = 0; i < s_thread_count; i++) {
        thread_section(h, &b, &s_threads[i]);
        if (s_threads[i].h) CloseHandle(s_threads[i].h);
    }
    crm_section(h, &b, crm_builds_section, "builds");
    crm_section(h, &b, crm_state_section, "library modules and notes");
    crm_section(h, &b, crm_log_section, "log");
    cr_str(&b, "\r\n[end]\r\n");
    crm_flush(h, &b);
    CloseHandle(h);
    return 1;
}

/* while the title has not been reached: where the start stands, every 10 s */
static void starting_line(uint64_t now, uint64_t ui_last) {
    if (!crm_progress.on || crm_progress.title_reached || s_starting_lines >= STARTING_LINES) return;
    if (!s_next_starting) s_next_starting = now + STARTING_PERIOD_MS;
    if (!cr_due(&s_next_starting, now, STARTING_PERIOD_MS)) return;
    s_starting_lines++;
    LONG id = crm_progress.last_id;
    long long frames = crm_progress.frames;
    char last[48] = "no UI frame yet";
    if (ui_last) hlib_format(last, sizeof(last), "the last %.1f s ago", (double)(now - ui_last) / 1000.0);
    if (id < 0 || id >= CR_UI_STATES) {
        hlib_logf("start: still starting: no UI state entered yet, %.0f s after the library loaded, UI frames %lld, %s",
                  hlib_load_ms() / 1000.0, frames, last);
        return;
    }
    hlib_logf("start: still starting: last state %s (id %ld) for %llu s, UI frames %lld, %s",
              crm_progress.named[id] ? crm_progress.names[id] : "?", id,
              (unsigned long long)((now - (uint64_t)crm_progress.last_ms) / 1000), frames, last);
}

void crm_hang_tick(void) {
    char name[64] = "";
    uint32_t thread;
    uint64_t now = GetTickCount64(), ui = hlib_point_last(HLIB_AT_UI_FRAME, &thread);
    __try {
        starting_line(now, ui);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
    switch (cr_stall_step(&s_stall, now, ui, (uint64_t)s_limit_ms)) {
    case CR_STALL_REPORT: {
        int ok = 0;
        __try {
            ok = write_hang(now, s_stall.reports, name, sizeof(name));
        } __except (EXCEPTION_EXECUTE_HANDLER) {
        }
        if (ok)
            hlib_logf("hang report: the UI frame has not come for %llu s; log/%s written (report %d, at most %d)",
                      (unsigned long long)((now - ui) / 1000), name, s_stall.reports, CR_HANG_REPORTS);
        else
            hlib_logf("hang report: the UI frame has not come for %llu s; the report could not be written",
                      (unsigned long long)((now - ui) / 1000));
        break;
    }
    case CR_STALL_SEEN:
        hlib_log_n(&s_seen_lines, STALL_LINES,
                   "hang report: the UI frame has not come for %llu s; no report (the %d of this start are written)",
                   (unsigned long long)((now - ui) / 1000), CR_HANG_REPORTS);
        break;
    case CR_STALL_ENDED:
        hlib_log_n(&s_ended_lines, STALL_LINES, "hang report: the UI frame came again after %.1f s",
                   (double)(ui - s_stall.stalled_at) / 1000.0);
        break;
    }
}
