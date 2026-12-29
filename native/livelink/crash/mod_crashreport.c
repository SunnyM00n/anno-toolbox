/* The crash report (switch crash_report, class EXPERIMENTAL): on an exception that ends the game,
   log/crash-<date>-<time>.txt is written from memory set aside at install, then the filter that stood before ours
   (the game's own reporter) runs, as without the library. The writing happens on a thread of its own that waits from
   the start, so the faulting thread only copies its exception and waits; nothing on the way takes a lock or the
   heap. Also a first-chance watch over our own warm-switch steps, notes for the next report (crashreport.h) and, on
   the writer's thread, the stall watch (crashreport_hang.c). Pure part: crashreport_logic.c. The helper library runs
   it as a module, the link helper as a tool of its own (hlib_tool_crash_report, Anno 117 only). Start at cr_start. */
#include "crashreport.h"
#include "crashreport_module.h"
#include "hlib.h"
#include "util.h"

#include <winternl.h>

#define CR_TEXT_BYTES (256 * 1024) /* one section before the scrub; a section that needs more is cut and says so */
#define CR_FILE_BYTES (512 * 1024) /* the loader's log, read for the mod list */
#define CR_SCAN_BYTES (16 * 1024) /* [I] the stack words the scan reads: the frames of a deep engine call chain */
#define CR_MODULES 256
#define CR_STEP 96
#define CR_WAIT_MS 20000 /* [I] how long the faulting thread waits for its report before the game's reporter runs */
#define CR_HANG_S 20 /* [I] the UI frame missing this long is a stall */
#define CR_LINKS 8 /* [I] the filters ours replaced: the game's reporter and a few set after it */

#ifndef HLIB_BUILD_STAMP
#define HLIB_BUILD_STAMP __DATE__ " " __TIME__
#endif
#ifndef HLIB_BUILD_COMMIT
#define HLIB_BUILD_COMMIT "unknown"
#endif

extern IMAGE_DOS_HEADER __ImageBase;

static CrRing s_ring;
static CrNote s_notes[CR_NOTES];
static volatile LONG s_notes_busy;
static CrPrivacy s_privacy;

/* the warm-switch step running now, the thread it runs on (0 none) and whether its first-chance fault was written */
static char s_step[CR_STEP];
static volatile LONG s_step_thread, s_step_reported, s_step_number;

/* the exception handed to the writer */
static struct {
    EXCEPTION_RECORD record;
    CONTEXT context;
    DWORD thread;
    int kind;
    ULONG_PTR stack_low, stack_high;
    char step[CR_STEP];
} s_job;
static HANDLE s_go, s_done;
DWORD crm_writer_thread;
static volatile LONG s_busy, s_on;
static volatile LONG64 s_fatal_at; /* the address of the fatal exception written (its filter call writes none again) */
static const void *s_links[CR_LINKS]; /* cr_links_take: the filters ours calls, the oldest first */
static volatile LONG s_link_count;
static __declspec(thread) int t_link_depth; /* the links this thread's exception has passed through ours */
static PVOID volatile s_vectored;
static DWORD s_wait_ms = CR_WAIT_MS;
static char s_dir[MAX_PATH], s_loader[MAX_PATH];
typedef HRESULT(WINAPI *ThreadNameFn)(HANDLE, PWSTR *);
typedef LONG(WINAPI *VersionFn)(RTL_OSVERSIONINFOW *);
static ThreadNameFn s_thread_name;
static VersionFn s_os_version;

static char s_text[CR_TEXT_BYTES], s_clean[CR_TEXT_BYTES + CR_TEXT_BYTES / 2], s_file[CR_FILE_BYTES];
CrModule crm_modules[CR_MODULES];
int crm_module_count;
static uint64_t s_frames[CRM_FRAMES], s_scan[CRM_SCAN], s_scan_at[CRM_SCAN];

static LONG WINAPI cr_filter(EXCEPTION_POINTERS *ep);
static LONG CALLBACK cr_vectored(EXCEPTION_POINTERS *ep);

/* what others leave for the report: the log's lines (the core's log tap), the notes, the steps */
static void log_tap(const char *line, int len) { cr_ring_put(&s_ring, line, len); }

/* the log's last part before the tap was set, so the report's tail reaches back to the start */
static void seed_ring(void) {
    char path[MAX_PATH];
    LARGE_INTEGER size, at;
    DWORD got = 0;
    if (!hlib_user_path(path, G_LOG_FILE)) return;
    HANDLE h = CreateFileA(path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, NULL, OPEN_EXISTING, 0, NULL);
    if (h == INVALID_HANDLE_VALUE) return;
    if (GetFileSizeEx(h, &size)) {
        at.QuadPart = size.QuadPart > CR_RING_BYTES / 2 ? size.QuadPart - CR_RING_BYTES / 2 : 0;
        if (SetFilePointerEx(h, at, NULL, FILE_BEGIN) && ReadFile(h, s_file, CR_RING_BYTES / 2, &got, NULL) && got) {
            int skip = 0; /* a cut first line is left out */
            while (at.QuadPart && skip < (int)got && s_file[skip++] != '\n') {
            }
            cr_ring_put(&s_ring, s_file + skip, (int)got - skip);
        }
    }
    CloseHandle(h);
}

void cr_note(const char *key, const char *text) {
    while (InterlockedCompareExchange(&s_notes_busy, 1, 0)) YieldProcessor(); /* writers only; the crash path reads */
    __try {
        cr_note_set(s_notes, CR_NOTES, key, text);
    } __finally { /* a text that faults is the caller's guard's, the lock is free for the next note */
        InterlockedExchange(&s_notes_busy, 0);
    }
}

static void step_note(const char *state) {
    char text[CR_STEP + 32];
    hlib_format(text, sizeof(text), "%ld %s (%s)", s_step_number, s_step, state);
    cr_note("warm_switch_step", text);
}

void cr_step(const char *step) {
    lstrcpynA(s_step, step ? step : "", CR_STEP);
    InterlockedIncrement(&s_step_number);
    InterlockedExchange(&s_step_reported, 0);
    InterlockedExchange(&s_step_thread, (LONG)GetCurrentThreadId());
    step_note("running");
}

void cr_step_done(void) {
    InterlockedExchange(&s_step_thread, 0);
    step_note("done");
}

/* The faulting thread's part: the exception copied for the writer, then a bounded wait for it. Several threads at once:
   the first is written, the others wait for it and write none. */
static void capture(EXCEPTION_POINTERS *ep, int kind) {
    if (!s_on || GetCurrentThreadId() == crm_writer_thread) return;
    if (InterlockedCompareExchange(&s_busy, 1, 0)) {
        for (DWORD waited = 0; s_busy && waited < s_wait_ms; waited += 50) Sleep(50);
        return;
    }
    NT_TIB *tib = (NT_TIB *)NtCurrentTeb();
    s_job.record = *ep->ExceptionRecord;
    s_job.context = *ep->ContextRecord;
    s_job.thread = GetCurrentThreadId();
    s_job.kind = kind;
    s_job.stack_low = (ULONG_PTR)tib->StackLimit;
    s_job.stack_high = (ULONG_PTR)tib->StackBase;
    lstrcpynA(s_job.step, s_step_thread == (LONG)s_job.thread ? s_step : "", CR_STEP);
    ResetEvent(s_done);
    SetEvent(s_go);
    WaitForSingleObject(s_done, s_wait_ms);
    if (kind != CR_KIND_FIRST_CHANCE) InterlockedExchange64(&s_fatal_at, (LONG64)(ULONG_PTR)ep->ExceptionRecord->ExceptionAddress);
    InterlockedExchange(&s_busy, 0);
}

static LONG call_link(LPTOP_LEVEL_EXCEPTION_FILTER next, EXCEPTION_POINTERS *ep) {
    __try {
        return next(ep);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return EXCEPTION_CONTINUE_SEARCH;
    }
}

/* Ours stands first among the top-level filters and calls the ones it replaced, the newest first, each once on every
   path. A filter that calls back the one it replaced (ours) enters again on its thread and gets the one before it. */
static LONG WINAPI cr_filter(EXCEPTION_POINTERS *ep) {
    int depth = t_link_depth, n = s_link_count;
    LONG r = EXCEPTION_CONTINUE_SEARCH;
    if (!depth && ep && ep->ExceptionRecord && (LONG64)(ULONG_PTR)ep->ExceptionRecord->ExceptionAddress != s_fatal_at)
        capture(ep, CR_KIND_UNHANDLED);
    LPTOP_LEVEL_EXCEPTION_FILTER next = depth < n ? (LPTOP_LEVEL_EXCEPTION_FILTER)s_links[n - 1 - depth] : NULL;
    if (!next || next == cr_filter) return r;
    t_link_depth = depth + 1;
    r = call_link(next, ep);
    t_link_depth = depth;
    return r;
}

/* First in the vectored list: the two codes the game's reporter ends the game on before any filter, and a fatal fault
   inside our own warm-switch step; it always passes the exception on. */
static LONG CALLBACK cr_vectored(EXCEPTION_POINTERS *ep) {
    DWORD code = ep->ExceptionRecord->ExceptionCode;
    if (cr_vectored_code(code)) {
        capture(ep, CR_KIND_VECTORED);
    } else if (s_step_thread && s_step_thread == (LONG)GetCurrentThreadId() && cr_fatal_code(code) &&
               !InterlockedExchange(&s_step_reported, 1)) {
        capture(ep, CR_KIND_FIRST_CHANCE);
    }
    return EXCEPTION_CONTINUE_SEARCH;
}

/* A filter set after ours (the game's reporter comes up after the library) joins the ones ours calls, and ours goes
   first again; the vectored watch too. Run at install and then every second on the writer's thread. */
static void take_top(void) {
    static int s_logged;
    LPTOP_LEVEL_EXCEPTION_FILTER prev = SetUnhandledExceptionFilter(cr_filter);
    if (prev == cr_filter) return;
    InterlockedExchange(&s_link_count, cr_links_take(s_links, s_link_count, CR_LINKS, (const void *)prev));
    PVOID old = InterlockedExchangePointer(&s_vectored, AddVectoredExceptionHandler(1, cr_vectored));
    if (old) RemoveVectoredExceptionHandler(old);
    hlib_log_n(&s_logged, 8, "crash report: the filter before ours is %s0x%llX, ours runs first and calls it after",
               prev ? "" : "none ", (unsigned long long)hlib_exe_addr((const void *)(ULONG_PTR)prev));
}

/* the writer's part */
static void narrow(const wchar_t *w, int n, char *out, int cap) {
    int got = WideCharToMultiByte(CP_ACP, 0, w, n, out, cap - 1, NULL, NULL);
    out[got > 0 ? got : 0] = 0;
}

void crm_gather_modules(void) {
    crm_module_count = 0;
    __try {
        PEB_LDR_DATA *ldr = NtCurrentTeb()->ProcessEnvironmentBlock->Ldr;
        LIST_ENTRY *head = &ldr->InMemoryOrderModuleList;
        for (LIST_ENTRY *e = head->Flink; e && e != head && crm_module_count < CR_MODULES; e = e->Flink) {
            LDR_DATA_TABLE_ENTRY *m = CONTAINING_RECORD(e, LDR_DATA_TABLE_ENTRY, InMemoryOrderLinks);
            unsigned char *base = (unsigned char *)m->DllBase;
            if (!base) continue;
            IMAGE_NT_HEADERS *nt = (IMAGE_NT_HEADERS *)(base + ((IMAGE_DOS_HEADER *)base)->e_lfanew);
            CrModule *out = &crm_modules[crm_module_count++];
            out->base = (uint64_t)(ULONG_PTR)base;
            out->size = nt->OptionalHeader.SizeOfImage;
            out->stamp = nt->FileHeader.TimeDateStamp;
            const wchar_t *full = m->FullDllName.Buffer, *name = full;
            int len = m->FullDllName.Length / 2;
            for (int i = 0; full && i < len; i++)
                if (full[i] == L'\\' || full[i] == L'/') name = full + i + 1; /* the file name alone */
            narrow(name, len - (int)(name - full), out->name, CR_MODULE_NAME);
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
}

/* the frames by the image's unwind data; a frame without it is taken as a leaf only when its return lies in a module */
const char *crm_walk(CONTEXT *c, CrmLookupFn lookup, uint64_t *frames, int *count) {
    int n = 0;
    const char *why = "complete";
    __try {
        while (n < CRM_FRAMES) {
            DWORD64 pc = c->Rip, base = 0;
            if (!pc) break;
            frames[n++] = pc;
            PRUNTIME_FUNCTION fn = lookup(pc, &base);
            if (fn) {
                PVOID data;
                DWORD64 frame;
                RtlVirtualUnwind(UNW_FLAG_NHANDLER, base, pc, fn, c, &data, &frame, NULL);
            } else {
                c->Rip = *(DWORD64 *)c->Rsp;
                c->Rsp += sizeof(DWORD64);
            }
            if (c->Rip && cr_module_of(crm_modules, crm_module_count, c->Rip) < 0) {
                why = fn ? "an address outside every module" : "a frame without unwind data";
                break;
            }
        }
        if (n == CRM_FRAMES) why = "cut at 64 frames";
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        why = "a fault while unwinding";
    }
    *count = n;
    return why;
}

__declspec(no_sanitize_address) int crm_scan(ULONG_PTR rsp, ULONG_PTR stack_high, uint64_t *found, uint64_t *found_at) {
    int n = 0;
    ULONG_PTR end = rsp + CR_SCAN_BYTES;
    if (stack_high > rsp && stack_high < end) end = stack_high;
    for (ULONG_PTR at = rsp & ~(ULONG_PTR)7; at + 8 <= end && n < CRM_SCAN; at += 8) {
        __try {
            uint64_t v = *(const uint64_t *)at;
            if (v < 8 || cr_module_of(crm_modules, crm_module_count, v) < 0) continue;
            if (!cr_after_call((const unsigned char *)(ULONG_PTR)(v - 7))) continue;
            found[n] = v, found_at[n] = at - rsp, n++;
        } __except (EXCEPTION_EXECUTE_HANDLER) {
            continue;
        }
    }
    return n;
}

static PRUNTIME_FUNCTION rtl_lookup(DWORD64 pc, DWORD64 *base) { return RtlLookupFunctionEntry(pc, base, NULL); }

static void facts_of(CrFacts *f) {
    const CONTEXT *c = &s_job.context;
    const DWORD64 regs[CR_REGISTERS] = {c->Rax, c->Rbx, c->Rcx, c->Rdx, c->Rsi, c->Rdi, c->Rbp, c->Rsp, c->R8,
                                        c->R9,  c->R10, c->R11, c->R12, c->R13, c->R14, c->R15, c->Rip, c->EFlags};
    SYSTEMTIME t;
    GetLocalTime(&t);
    ZeroMemory(f, sizeof(*f));
    cr_time_text(t.wYear, t.wMonth, t.wDay, t.wHour, t.wMinute, t.wSecond, f->time, sizeof(f->time));
    f->kind = s_job.kind;
    f->code = s_job.record.ExceptionCode;
    f->flags = s_job.record.ExceptionFlags;
    f->address = (uint64_t)(ULONG_PTR)s_job.record.ExceptionAddress;
    f->params = (int)(s_job.record.NumberParameters < 4 ? s_job.record.NumberParameters : 4);
    for (int i = 0; i < f->params; i++) f->param[i] = s_job.record.ExceptionInformation[i];
    for (int i = 0; i < CR_REGISTERS; i++) f->registers[i] = regs[i];
    f->thread_id = s_job.thread;
    f->modules = crm_modules;
    f->module_count = crm_module_count;
    f->step = s_job.step;
    CONTEXT unwind = s_job.context;
    f->frames = s_frames;
    f->walk_end = crm_walk(&unwind, rtl_lookup, s_frames, &f->frame_count);
    f->scan = s_scan, f->scan_at = s_scan_at;
    f->scan_count = crm_scan((ULONG_PTR)c->Rsp, s_job.stack_high, s_scan, s_scan_at);
}

void crm_text_begin(CrBuf *b) { cr_buf_init(b, s_text, sizeof(s_text)); }

/* each section scrubbed and written at once, so a section that stalls leaves the ones before it on disk */
void crm_flush(HANDLE h, CrBuf *b) {
    CrBuf out;
    DWORD wrote;
    cr_buf_init(&out, s_clean, sizeof(s_clean));
    cr_scrub(&s_privacy, b->p, b->len, &out);
    if (b->cut) cr_str(&out, "(this section was cut at its size)\r\n");
    WriteFile(h, out.p, (DWORD)out.len, &wrote, NULL);
    crm_text_begin(b);
}

static void image_line(CrBuf *b, const char *key, const unsigned char *base) {
    const IMAGE_NT_HEADERS *nt = (const IMAGE_NT_HEADERS *)(base + ((const IMAGE_DOS_HEADER *)base)->e_lfanew);
    int i = cr_module_of(crm_modules, crm_module_count, (uint64_t)(ULONG_PTR)base);
    cr_key(b, key);
    cr_str(b, i >= 0 ? crm_modules[i].name : "?");
    cr_str(b, " stamp ");
    cr_hex(b, nt->FileHeader.TimeDateStamp, 8);
    cr_str(b, " size ");
    cr_hex(b, nt->OptionalHeader.SizeOfImage, 1);
    cr_end_line(b);
}

void crm_builds_section(CrBuf *b) {
    RTL_OSVERSIONINFOW os = {sizeof(os)};
    cr_str(b, "\r\n[builds]\r\n");
    image_line(b, "game", (const unsigned char *)GetModuleHandleA(NULL));
    image_line(b, "library", (const unsigned char *)&__ImageBase);
    cr_key(b, "library build");
    cr_hex(b, hlib_library_build(), 8);
    cr_str(b, " stamp " HLIB_BUILD_STAMP " commit " HLIB_BUILD_COMMIT "\r\n");
    if (s_os_version && !s_os_version(&os)) {
        cr_key(b, "windows");
        cr_dec(b, os.dwMajorVersion), cr_str(b, "."), cr_dec(b, os.dwMinorVersion), cr_str(b, "."), cr_dec(b, os.dwBuildNumber);
        cr_end_line(b);
    }
}

/* the modules the report names: the game, the library and every one an address above lies in */
static void modules_section(CrBuf *b, const CrFacts *f) {
    cr_str(b, "\r\n[modules]\r\n");
    for (int i = 0; i < crm_module_count; i++) {
        uint64_t lo = crm_modules[i].base, hi = lo + crm_modules[i].size;
        int named = lo == (uint64_t)(ULONG_PTR)GetModuleHandleA(NULL) || lo == (uint64_t)(ULONG_PTR)&__ImageBase ||
                    (f->address >= lo && f->address < hi);
        for (int j = 0; !named && j < f->frame_count; j++) named = f->frames[j] >= lo && f->frames[j] < hi;
        for (int j = 0; !named && j < f->scan_count; j++) named = f->scan[j] >= lo && f->scan[j] < hi;
        if (!named) continue;
        cr_str(b, crm_modules[i].name);
        cr_str(b, " base "), cr_hex(b, lo, 16), cr_str(b, " size "), cr_hex(b, crm_modules[i].size, 1);
        cr_str(b, " stamp "), cr_hex(b, crm_modules[i].stamp, 8), cr_end_line(b);
    }
}

void crm_state_section(CrBuf *b) {
    const HlibStartMode *mode = hlib_edition() ? hlib_edition()->mode : NULL;
    HlibModuleState st;
    cr_str(b, "\r\n[library modules on]\r\n");
    for (int i = 0, n = hlib_module_count(); i < n; i++)
        if (hlib_module_state(i, &st) && st.on) cr_str(b, st.name), cr_end_line(b);
    cr_str(b, "\r\n[notes]\r\n");
    if (mode && mode->digest_key && mode->active)
        cr_key(b, mode->digest_key), cr_str(b, mode->active() ? "on" : "off"), cr_end_line(b);
    cr_notes_put(s_notes, CR_NOTES, b);
}

int crm_thread_name(HANDLE thread, char *out, int cap) {
    PWSTR name = NULL;
    out[0] = 0;
    if (thread && s_thread_name && SUCCEEDED(s_thread_name(thread, &name)) && name) {
        narrow(name, -1, out, cap);
        LocalFree(name);
    }
    return out[0] != 0;
}

static void thread_section(CrBuf *b) {
    HANDLE t = OpenThread(THREAD_QUERY_LIMITED_INFORMATION, FALSE, s_job.thread);
    char text[128];
    cr_str(b, "\r\n[thread name]\r\n");
    crm_thread_name(t, text, sizeof(text)); /* the heap, so late in the file */
    if (t) CloseHandle(t);
    cr_key(b, "name");
    cr_str(b, text[0] ? text : "-");
    cr_end_line(b);
}

static void mods_section(CrBuf *b) {
    int n = hlib_read_text(s_loader, s_file, sizeof(s_file));
    cr_str(b, "\r\n[mods]\r\n");
    if (n <= 0 || !cr_loader_mods(s_file, n, b)) cr_str(b, "-\r\n");
}

void crm_section(HANDLE h, CrBuf *b, CrmSection fn, const char *name) {
    __try {
        fn(b);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        cr_str(b, "\r\n(the collector faulted in its section "), cr_str(b, name), cr_str(b, ")\r\n");
    }
    crm_flush(h, b);
}

void crm_log_section(CrBuf *b) {
    cr_str(b, "\r\n[log]\r\n");
    cr_ring_tail(&s_ring, CR_LOG_LINES, b);
}

HANDLE crm_open_report(const char *kind, char *name, int cap) {
    SYSTEMTIME t;
    char stamp[64], path[MAX_PATH];
    int dir = lstrlenA(s_dir);
    GetLocalTime(&t);
    cr_file_name(kind, t.wYear, t.wMonth, t.wDay, t.wHour, t.wMinute, t.wSecond, stamp, sizeof(stamp));
    for (int i = 1; i <= 9; i++) { /* a second report in the same second: -2 .. -9 */
        CrBuf b;
        cr_buf_init(&b, path, MAX_PATH);
        cr_str(&b, s_dir);
        cr_strn(&b, stamp, lstrlenA(stamp) - 4);
        if (i > 1) cr_str(&b, "-"), cr_dec(&b, i);
        cr_str(&b, ".txt");
        HANDLE h = CreateFileA(path, GENERIC_WRITE, FILE_SHARE_READ, NULL, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, NULL);
        if (h != INVALID_HANDLE_VALUE && name) lstrcpynA(name, path + dir, cap);
        if (h != INVALID_HANDLE_VALUE || GetLastError() != ERROR_FILE_EXISTS) return h;
    }
    return INVALID_HANDLE_VALUE;
}

static void write_report(void) {
    CrFacts f;
    CrBuf b;
    HANDLE h = crm_open_report("crash", NULL, 0);
    if (h == INVALID_HANDLE_VALUE) return;
    crm_text_begin(&b);
    crm_gather_modules();
    __try {
        facts_of(&f);
        cr_report_head(&b, &f);
        modules_section(&b, &f);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        cr_str(&b, "\r\n(the collector faulted in its first sections)\r\n");
    }
    crm_flush(h, &b);
    crm_section(h, &b, crm_builds_section, "builds");
    crm_section(h, &b, crm_state_section, "library modules and notes");
    crm_section(h, &b, thread_section, "thread name");
    crm_section(h, &b, mods_section, "mods");
    crm_section(h, &b, crm_log_section, "log");
    cr_str(&b, "\r\n[end]\r\n");
    crm_flush(h, &b);
    CloseHandle(h);
}

static DWORD WINAPI writer(LPVOID p) {
    (void)p;
    for (;;) {
        if (WaitForSingleObject(s_go, 1000) == WAIT_OBJECT_0) {
            __try {
                write_report();
            } __except (EXCEPTION_EXECUTE_HANDLER) {
            }
            SetEvent(s_done);
        } else {
            take_top();
            crm_hang_tick();
        }
    }
    return 0;
}

static void add_privacy(int kind, const wchar_t *w) {
    char text[CR_SCRUB_TEXT];
    if (!w || !w[0]) return;
    narrow(w, -1, text, sizeof(text));
    cr_privacy_add(&s_privacy, kind, text);
    if (kind == CR_SCRUB_PROFILE) { /* the folder's short (8.3) name as well */
        wchar_t shortw[CR_SCRUB_TEXT];
        DWORD n = GetShortPathNameW(w, shortw, CR_SCRUB_TEXT);
        if (n && n < CR_SCRUB_TEXT) narrow(shortw, -1, text, sizeof(text)), cr_privacy_add(&s_privacy, kind, text);
    }
}

static void privacy(void) {
    static const struct {
        int kind;
        const wchar_t *var;
    } vars[] = {{CR_SCRUB_PROFILE, L"USERPROFILE"}, {CR_SCRUB_USER, L"USERNAME"}, {CR_SCRUB_MACHINE, L"COMPUTERNAME"}};
    wchar_t w[CR_SCRUB_TEXT];
    DWORD n;
    for (int i = 0; i < 3; i++)
        if ((n = GetEnvironmentVariableW(vars[i].var, w, CR_SCRUB_TEXT)) && n < CR_SCRUB_TEXT) add_privacy(vars[i].kind, w);
    n = CR_SCRUB_TEXT;
    if (GetUserNameW(w, &n)) add_privacy(CR_SCRUB_USER, w);
    n = CR_SCRUB_TEXT;
    if (GetComputerNameW(w, &n)) add_privacy(CR_SCRUB_MACHINE, w);
}

int cr_report_start(unsigned long wait_ms) {
    HMODULE k32 = GetModuleHandleA("kernel32.dll"), nt = GetModuleHandleA("ntdll.dll");
    if (s_on) return 1;
    s_wait_ms = wait_ms;
    privacy();
    if (!hlib_user_path(s_dir, "log/") || !hlib_user_path(s_loader, G_LOADER_LOG)) return 0;
    seed_ring();
    hlib_log_tap(log_tap);
    s_thread_name = k32 ? (ThreadNameFn)(void *)GetProcAddress(k32, "GetThreadDescription") : NULL;
    s_os_version = nt ? (VersionFn)(void *)GetProcAddress(nt, "RtlGetVersion") : NULL;
    s_go = CreateEventA(NULL, FALSE, FALSE, NULL);
    s_done = CreateEventA(NULL, TRUE, FALSE, NULL);
    HANDLE t = s_go && s_done ? CreateThread(NULL, 256 * 1024, writer, NULL, 0, &crm_writer_thread) : NULL;
    if (!t) return 0;
    CloseHandle(t);
    InterlockedExchange(&s_on, 1);
    take_top();
    return 1;
}

/* the module */
static int cr_resolve(void) { return 1; } /* no target: the filters are the process's, not the engine's */

/* the settings read, the filters taken and the stall watch set: the module's install and the link helper's tool both */
static int cr_start(void) {
    int wait_ms = hlib_config_int("crash_report_wait_ms", CR_WAIT_MS);
    int hang_s = hlib_config_int("hang_report_s", CR_HANG_S);
    if (wait_ms < 1000 || wait_ms > 120000) wait_ms = CR_WAIT_MS;
    if (hang_s < 0 || hang_s > 600) hang_s = CR_HANG_S;
    cr_hang_limit((unsigned long)hang_s * 1000ul);
    if (!cr_report_start((DWORD)wait_ms)) {
        hlib_log("crash report: could not start (no log folder or no thread), the game's own reporter alone");
        return 0;
    }
    hlib_logf("crash report: on, an exception that ends the game is written to log/crash-<date>-<time>.txt");
    if (hang_s)
        hlib_logf("crash report: the stall watch is on, a UI frame missing for %d s writes log/hang-<date>-<time>.txt", hang_s);
    else
        hlib_log("crash report: the stall watch is off (hang_report_s=0)");
    crm_progress_install();
    return 1;
}

static void cr_install(void) { cr_start(); }

/* the link helper brings up no module: the report is its tool, off unless crash_report=1 and only where the library
   has a game's log folder to write into (game.h G_HAS_ENGINE) */
static int cr_tool_start(const char *who, int link_start) {
    if (!link_start || !G_HAS_ENGINE) return 0;
    if (!hlib_feature_on("crash_report")) {
        hlib_logf("%s: crash_report is off, no crash report is written (crash_report=1 switches it on)", who);
        return 0;
    }
    return cr_start();
}

static const HlibLifecycle k_lifecycle = {{0}, {0}};
static const HlibModule g_mod = {"crash_report", cr_resolve, cr_install, 0, 0, 0, 0, 0, 0, .lifecycle = &k_lifecycle};
static const HlibTool k_tool = {"crash_report", cr_tool_start, 0, 0};
void hlib_register_crash_report(void) { hlib_register_module(&g_mod, HLIB_EXPERIMENTAL); }
void hlib_tool_crash_report(void) { hlib_register_tool(&k_tool); }
