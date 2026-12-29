/* The core's log and the user folder (core.c's watcher resolves the folder first): the Documents folder as the shell
   has it, the paths below the game's folder there, a text file read whole, and the log's writers (one open, write
   and close per line; the file moved aside past its size). */
#include "core_int.h"
#include "util.h"
#include <stdarg.h>

/* The Documents folder as the shell has it (OneDrive's folder move, a relocated profile), in the ANSI code page the
   file calls of this library use; set once by the watcher, not in DllMain (loader lock). Until then, and when the shell
   cannot answer or the name has characters the code page lacks and no short name, %USERPROFILE%\Documents. */
static char s_docs[MAX_PATH];
static volatile LONG s_docs_ready;

typedef HRESULT(WINAPI *KnownFolderFn)(const GUID *, DWORD, HANDLE, wchar_t **);
typedef void(WINAPI *CoFreeFn)(void *);
typedef HRESULT(WINAPI *GuidFn)(const wchar_t *, GUID *);

static int docs_ansi(const wchar_t *w, char *out) {
    BOOL lossy = FALSE;
    return WideCharToMultiByte(CP_ACP, WC_NO_BEST_FIT_CHARS, w, -1, out, MAX_PATH, NULL, &lossy) > 0 && !lossy;
}

void core_resolve_documents(void) {
    GUID documents; /* FOLDERID_Documents */
    HMODULE shell = LoadLibraryA("shell32.dll"), ole = LoadLibraryA("ole32.dll");
    GuidFn parse = ole ? (GuidFn)(void *)GetProcAddress(ole, "CLSIDFromString") : NULL;
    KnownFolderFn get = shell ? (KnownFolderFn)(void *)GetProcAddress(shell, "SHGetKnownFolderPath") : NULL;
    CoFreeFn release = ole ? (CoFreeFn)(void *)GetProcAddress(ole, "CoTaskMemFree") : NULL;
    wchar_t *w = NULL;
    char path[MAX_PATH];
    if (parse && get && release && 0 == parse(L"{FDD39AD0-238F-46AF-ADB4-6C85480369C7}", &documents) && 0 == get(&documents, 0, NULL, &w) && w) {
        int ok = docs_ansi(w, path);
        if (!ok) { /* a name the code page cannot hold: its 8.3 form, when the volume has one */
            wchar_t shortw[MAX_PATH];
            DWORD n = GetShortPathNameW(w, shortw, MAX_PATH);
            ok = n > 0 && n < MAX_PATH && docs_ansi(shortw, path);
        }
        release(w);
        if (ok && lstrlenA(path) + 40 < MAX_PATH) {
            lstrcpyA(s_docs, path);
            InterlockedExchange(&s_docs_ready, 1);
            hlib_logf("documents folder: %s", s_docs);
            return;
        }
        hlib_log("documents folder: the shell's path cannot be used with the ANSI file calls, using %USERPROFILE%");
    } else {
        hlib_log("documents folder: the shell did not answer, using %USERPROFILE%");
    }
}

/* the one remapped folder (hlib_user_remap) */
static char s_from[32], s_to[MAX_PATH];

void hlib_user_remap(const char *from, const char *to) {
    s_from[0] = 0; /* off while the pair changes */
    lstrcpynA(s_to, to, sizeof(s_to));
    lstrcpynA(s_from, from, sizeof(s_from));
}

/* rel, or its place below the remapped folder in buf; 0 when that does not fit */
static const char *remapped(const char *rel, char *buf) {
    size_t n = s_from[0] ? (size_t)lstrlenA(s_from) : 0;
    if (!n || CompareStringA(LOCALE_INVARIANT, NORM_IGNORECASE, rel, (int)(lstrlenA(rel) < (int)n ? lstrlenA(rel) : n),
                             s_from, (int)n) != CSTR_EQUAL || (rel[n] && rel[n] != '/' && rel[n] != '\\'))
        return rel;
    if (lstrlenA(s_to) + lstrlenA(rel + n) >= MAX_PATH) return 0;
    lstrcpyA(buf, s_to);
    lstrcatA(buf, rel + n);
    return buf;
}

/* <Documents>/<the game's folder>/<rel> (game.h); 0 when the path does not fit */
int hlib_user_path(char *out, const char *rel) {
    static const char dir[] = G_USER_FOLDER;
    char moved[MAX_PATH];
    DWORD n;
    if (!(rel = remapped(rel, moved))) return 0;
    if (s_docs_ready) {
        n = (DWORD)lstrlenA(s_docs);
        lstrcpyA(out, s_docs);
    } else {
        static const char docs[] = "/Documents";
        n = GetEnvironmentVariableA("USERPROFILE", out, MAX_PATH);
        if (n == 0 || n + sizeof(docs) >= MAX_PATH) return 0;
        lstrcatA(out, docs);
        n += sizeof(docs) - 1;
    }
    if (n + sizeof(dir) + lstrlenA(rel) >= MAX_PATH) return 0;
    lstrcatA(out, dir);
    lstrcatA(out, rel);
    return 1;
}

int hlib_user_wpath(wchar_t *out, int cap, const char *rel, unsigned cp) {
    char base[MAX_PATH], moved[MAX_PATH];
    if (!(rel = remapped(rel, moved)) || !hlib_user_path(base, "")) return 0;
    int n = MultiByteToWideChar(CP_ACP, 0, base, -1, out, cap);
    DWORD strict = cp == CP_UTF8 ? MB_ERR_INVALID_CHARS : 0;
    if (n <= 0 || MultiByteToWideChar(cp, strict, rel, -1, out + n - 1, cap - n + 1) <= 0) return 0;
    for (wchar_t *c = out; *c; c++)
        if (*c == L'\\') *c = L'/';
    return 1;
}

int hlib_read_text(const char *path, char *buf, int cap) {
    HANDLE h = CreateFileA(path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, NULL, OPEN_EXISTING, 0, NULL);
    DWORD got = 0;
    if (cap < 1) return -1;
    buf[0] = 0;
    if (h == INVALID_HANDLE_VALUE) return -1;
    BOOL ok = ReadFile(h, buf, (DWORD)cap - 1, &got, NULL);
    CloseHandle(h);
    buf[ok ? got : 0] = 0;
    return ok ? (int)got : -1;
}

/* The log is appended to across starts; past LOG_MAX it becomes helper-library.old.log (one older file kept) and starts
   anew. One thread at a time moves it; the others write on. */
#define LOG_MAX (8ll << 20)
static volatile LONG s_log_moving, s_log_through;
static HlibLogTap volatile s_log_tap;

void hlib_log_tap(HlibLogTap fn) { InterlockedExchangePointer((PVOID volatile *)&s_log_tap, (PVOID)fn); }

void hlib_log_write_through(void) { InterlockedExchange(&s_log_through, 1); }

/* each line is its own open, write and close, so no buffer of ours or the game's logger stands between it and the file */
static HANDLE log_open(const char *path) {
    return CreateFileA(path, FILE_APPEND_DATA, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, NULL, OPEN_ALWAYS,
                       FILE_ATTRIBUTE_NORMAL | (s_log_through ? FILE_FLAG_WRITE_THROUGH : 0), NULL);
}

static void write_log(const char *line, int len) {
    char path[MAX_PATH], old[MAX_PATH];
    LARGE_INTEGER size;
    if (!hlib_user_path(path, G_LOG_FILE)) return;
    HANDLE h = log_open(path);
    if (h == INVALID_HANDLE_VALUE) return;
    if (GetFileSizeEx(h, &size) && size.QuadPart > LOG_MAX && hlib_user_path(old, G_LOG_OLD_FILE) &&
        !InterlockedCompareExchange(&s_log_moving, 1, 0)) {
        CloseHandle(h);
        MoveFileExA(path, old, MOVEFILE_REPLACE_EXISTING);
        InterlockedExchange(&s_log_moving, 0);
        if ((h = log_open(path)) == INVALID_HANDLE_VALUE) return;
    }
    DWORD w;
    WriteFile(h, line, len, &w, NULL);
    CloseHandle(h);
}

#define HELD_MAX (16 * 1024)
static char s_held[HELD_MAX];
static int s_held_n;
static volatile LONG s_holding;
static SRWLOCK s_held_lock = SRWLOCK_INIT;

void hlib_log_hold(void) { InterlockedExchange(&s_holding, 1); }

void hlib_log_release(void) {
    AcquireSRWLockExclusive(&s_held_lock);
    if (InterlockedExchange(&s_holding, 0) && s_held_n) write_log(s_held, s_held_n);
    s_held_n = 0;
    ReleaseSRWLockExclusive(&s_held_lock);
}

/* 1 when the line is held (or left out for want of room) instead of written */
static int held_back(const char *line, int len) {
    if (!s_holding) return 0;
    AcquireSRWLockExclusive(&s_held_lock);
    int holding = s_holding != 0;
    if (holding && s_held_n + len <= HELD_MAX) memcpy(s_held + s_held_n, line, (size_t)len), s_held_n += len;
    ReleaseSRWLockExclusive(&s_held_lock);
    return holding;
}

void hlib_log(const char *msg) {
    SYSTEMTIME t;
    GetLocalTime(&t);
    char line[1200];
    int len = hlib_format(line, (int)sizeof(line) - 2, "%04d-%02d-%02d %02d:%02d:%02d %s", t.wYear, t.wMonth, t.wDay,
                           t.wHour, t.wMinute, t.wSecond, msg ? msg : "");
    line[len++] = '\r';
    line[len++] = '\n';
    HlibLogTap tap = s_log_tap;
    if (tap) tap(line, len);
    if (!held_back(line, len)) write_log(line, len);
}

void hlib_logf(HLIB_FMT const char *fmt, ...) {
    char msg[1100];
    va_list ap;
    va_start(ap, fmt);
    hlib_vformat(msg, sizeof(msg), fmt, ap);
    va_end(ap);
    hlib_log(msg);
}

void hlib_log_n(int *counter, int cap, HLIB_FMT const char *fmt, ...) {
    char msg[1100];
    va_list ap;
    if (*(volatile int *)counter >= cap || InterlockedIncrement((volatile LONG *)counter) > cap) return;
    va_start(ap, fmt);
    hlib_vformat(msg, sizeof(msg), fmt, ap);
    va_end(ap);
    hlib_log(msg);
}

void hlib_log_once(volatile LONG *done, HLIB_FMT const char *fmt, ...) {
    char msg[1100];
    va_list ap;
    if (*done || InterlockedIncrement(done) != 1) return;
    va_start(ap, fmt);
    hlib_vformat(msg, sizeof(msg), fmt, ap);
    va_end(ap);
    hlib_log(msg);
}

void hlib_log_every(HlibLogRate *rate, int ms, HLIB_FMT const char *fmt, ...) {
    char msg[1100];
    va_list ap;
    LONG64 now = (LONG64)GetTickCount64(), next = rate->next_ms;
    if (now < next || InterlockedCompareExchange64(&rate->next_ms, now + ms, next) != next) {
        InterlockedIncrement(&rate->held);
        return;
    }
    int held = (int)InterlockedExchange(&rate->held, 0), len;
    va_start(ap, fmt);
    len = hlib_vformat(msg, sizeof(msg) - 40, fmt, ap);
    va_end(ap);
    if (held) hlib_format(msg + len, 40, " (%d more held back)", held);
    hlib_log(msg);
}
