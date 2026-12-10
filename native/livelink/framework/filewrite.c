/* The temporary file written whole (flushed on request), then moved over the target (filewrite.h). Start at
   hlib_replace_file; filewrite_test.c covers it. */
#include "filewrite.h"

#define CHUNK_MAX (1u << 30) /* [I] one WriteFile takes a DWORD */

static int write_all(HANDLE file, const void *data, size_t len) {
    const char *at = (const char *)data;
    while (len) {
        DWORD chunk = len > CHUNK_MAX ? CHUNK_MAX : (DWORD)len, wrote = 0;
        if (!WriteFile(file, at, chunk, &wrote, NULL)) return 0;
        if (wrote != chunk) {
            SetLastError(ERROR_WRITE_FAULT); /* a short write sets none */
            return 0;
        }
        at += wrote, len -= wrote;
    }
    return 1;
}

/* the open temporary file filled and closed; the error, 0 for none */
static DWORD fill(HANDLE file, const void *data, size_t len, unsigned flags) {
    DWORD error = 0;
    if (!write_all(file, data, len) || ((flags & HLIB_WRITE_FLUSH) && !FlushFileBuffers(file))) error = GetLastError();
    if (!CloseHandle(file) && !error) error = GetLastError();
    return error;
}

static int done(DWORD error, DWORD *out) {
    if (out) *out = error;
    return error == 0;
}

int hlib_replace_file_w(const wchar_t *path, const void *data, size_t len, unsigned flags, DWORD *error) {
    wchar_t temp[MAX_PATH];
    size_t n = path ? (size_t)lstrlenW(path) : 0;
    if (!n || n + sizeof(HLIB_WRITE_SUFFIX) > MAX_PATH) return done(ERROR_FILENAME_EXCED_RANGE, error);
    lstrcpyW(temp, path);
    lstrcatW(temp, L"" HLIB_WRITE_SUFFIX);
    HANDLE file = CreateFileW(temp, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (file == INVALID_HANDLE_VALUE) return done(GetLastError(), error);
    DWORD failed = fill(file, data, len, flags);
    DWORD move = MOVEFILE_REPLACE_EXISTING | ((flags & HLIB_WRITE_THROUGH) ? MOVEFILE_WRITE_THROUGH : 0);
    if (!failed && !MoveFileExW(temp, path, move)) failed = GetLastError();
    if (failed) DeleteFileW(temp);
    return done(failed, error);
}

int hlib_replace_file(const char *path, const void *data, size_t len, unsigned flags, DWORD *error) {
    wchar_t wide[MAX_PATH];
    if (!path || !MultiByteToWideChar(CP_ACP, 0, path, -1, wide, MAX_PATH)) return done(ERROR_FILENAME_EXCED_RANGE, error);
    return hlib_replace_file_w(wide, data, len, flags, error);
}
