/* The live reload's files (reload_files.h): no engine call, only Windows' file and code page calls; reload_test.c
   covers it on a folder with letters outside the ANSI code page. Start at rl_log_utf8. */
#include "reload_files.h"
#include "utf8.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <windows.h>

#define TEXT_MAX (96LL << 20)

static char *copy_of(const char *s, size_t n) {
    char *out = (char *)malloc(n + 1);
    if (out) memcpy(out, s, n), out[n] = 0;
    return out;
}

static char *from_code_page(const char *s, int n, unsigned cp) {
    int wide = MultiByteToWideChar(cp, 0, s, n, NULL, 0);
    wchar_t *w = wide > 0 ? (wchar_t *)malloc((size_t)wide * sizeof(wchar_t)) : NULL;
    char *out = NULL;
    if (w && MultiByteToWideChar(cp, 0, s, n, w, wide) == wide) {
        int k = WideCharToMultiByte(CP_UTF8, 0, w, wide, NULL, 0, NULL, NULL);
        out = k > 0 ? (char *)malloc((size_t)k + 1) : NULL;
        if (out) out[WideCharToMultiByte(CP_UTF8, 0, w, wide, out, k, NULL, NULL)] = 0;
    }
    free(w);
    return out;
}

char *rl_log_utf8(const char *log, size_t len, unsigned ansi, const char **how) {
    size_t whole = len;
    if (len >= 3 && !memcmp(log, "\xef\xbb\xbf", 3)) {
        *how = "UTF-8 (it has a byte order mark)";
        return copy_of(log + 3, len - 3);
    }
    while (whole && log[whole - 1] != '\n') whole--; /* a line still being written may end inside a letter */
    if (hlib_utf8_valid(log, whole)) {
        *how = "UTF-8";
        return copy_of(log, len);
    }
    *how = "the ANSI code page (it is not UTF-8)";
    return len <= (size_t)TEXT_MAX ? from_code_page(log, (int)len, ansi) : NULL;
}

/* "<folder>/<tail>" in UTF-16; 0 when it does not fit or is no UTF-8 */
static int wide_path(wchar_t *out, int cap, const char *folder, const char *tail) {
    char full[RL_PATH_MAX * 4];
    int n = snprintf(full, sizeof full, "%s/%s", folder, tail);
    return n > 0 && n < (int)sizeof full && MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, full, -1, out, cap) > 0;
}

int rl_accepting(long on, long lock_dead) { return on && !lock_dead; }

int rl_file_ok(const char *folder, const char *rel) {
    wchar_t path[RL_PATH_MAX * 2];
    WIN32_FILE_ATTRIBUTE_DATA a;
    if (!wide_path(path, RL_PATH_MAX * 2, folder, rel) || !GetFileAttributesExW(path, GetFileExInfoStandard, &a)) return 0;
    return !(a.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) && (a.nFileSizeHigh || a.nFileSizeLow);
}

char *rl_file_text(const char *folder, const char *rel, size_t *len) {
    wchar_t path[RL_PATH_MAX * 2];
    LARGE_INTEGER size;
    char *text = NULL;
    DWORD got = 0;
    if (!wide_path(path, RL_PATH_MAX * 2, folder, rel)) return NULL;
    HANDLE h = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, NULL, OPEN_EXISTING, 0, NULL);
    if (h == INVALID_HANDLE_VALUE) return NULL;
    if (GetFileSizeEx(h, &size) && size.QuadPart < TEXT_MAX) text = (char *)malloc((size_t)size.QuadPart + 1);
    if (text && !ReadFile(h, text, (DWORD)size.QuadPart, &got, NULL)) free(text), text = NULL;
    if (text) text[got] = 0, *len = got;
    CloseHandle(h);
    return text;
}

/* rel: the folder below the mod's being walked, "" or ending in '/' */
static void walk(RLSnap *s, int mod, const char *folder, const char *rel) {
    char tail[RL_PATH_MAX + 2], name[MAX_PATH * 3], sub[RL_PATH_MAX];
    wchar_t pattern[RL_PATH_MAX * 2];
    WIN32_FIND_DATAW f;
    snprintf(tail, sizeof tail, "%s*", rel);
    if (!wide_path(pattern, RL_PATH_MAX * 2, folder, tail)) return;
    HANDLE h = FindFirstFileExW(pattern, FindExInfoBasic, &f, FindExSearchNameMatch, NULL, FIND_FIRST_EX_LARGE_FETCH);
    if (h == INVALID_HANDLE_VALUE) return;
    do {
        if (f.cFileName[0] == L'.' || !WideCharToMultiByte(CP_UTF8, 0, f.cFileName, -1, name, sizeof name, NULL, NULL))
            continue;
        int dir = (f.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) != 0;
        int n = snprintf(sub, sizeof sub, "%s%s%s", rel, name, dir ? "/" : "");
        if (n < 0 || n >= (int)sizeof sub - 1) continue;
        if (dir) {
            walk(s, mod, folder, sub);
        } else {
            uint64_t t = ((uint64_t)f.ftLastWriteTime.dwHighDateTime << 32) | f.ftLastWriteTime.dwLowDateTime;
            rl_snap_add(s, mod, sub, t);
        }
    } while (FindNextFileW(h, &f));
    FindClose(h);
}

void rl_walk(RLSnap *s, int mod, const char *folder) { walk(s, mod, folder, ""); }
