/* Host test of the whole-file replacement (filewrite.c) on real files in the folder it runs in. build.cmd test. */
#include "filewrite.h"
#include <stdio.h>
#include <string.h>
#include "hosttest.h"

#define NAME "filewrite_test.txt"
#define TEMP NAME HLIB_WRITE_SUFFIX

static int reads(const char *path, const char *want) {
    char got[64] = {0};
    DWORD n = 0;
    HANDLE h = CreateFileA(path, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, 0, NULL);
    if (h == INVALID_HANDLE_VALUE) return 0;
    BOOL ok = ReadFile(h, got, sizeof(got) - 1, &n, NULL);
    CloseHandle(h);
    return ok && n == strlen(want) && !memcmp(got, want, n);
}

static int absent(const char *path) { return GetFileAttributesA(path) == INVALID_FILE_ATTRIBUTES; }

static void replaces(void) {
    DWORD error = 99;
    CHECK(hlib_replace_file(NAME, "first, longer", 13, 0, &error) && error == 0 && reads(NAME, "first, longer"));
    CHECK(hlib_replace_file(NAME, "second", 6, HLIB_WRITE_DURABLE, &error) && reads(NAME, "second") && absent(TEMP));
    CHECK(hlib_replace_file_w(L"" NAME, "third", 5, HLIB_WRITE_FLUSH, NULL) && reads(NAME, "third") && absent(TEMP));
    CHECK(hlib_replace_file(NAME, "", 0, HLIB_WRITE_THROUGH, NULL) && reads(NAME, ""));
}

/* the old file stays and no temporary file is left when the move fails or the temporary file cannot be made */
static void failures_keep_the_old_file(void) {
    DWORD error = 0;
    CHECK(hlib_replace_file(NAME, "kept", 4, HLIB_WRITE_DURABLE, NULL));
    CHECK(SetFileAttributesA(NAME, FILE_ATTRIBUTE_READONLY));
    CHECK(!hlib_replace_file(NAME, "lost", 4, HLIB_WRITE_DURABLE, &error) && error != 0);
    CHECK(reads(NAME, "kept") && absent(TEMP));
    SetFileAttributesA(NAME, FILE_ATTRIBUTE_NORMAL);
    CHECK(!hlib_replace_file("no-such-folder/x.txt", "lost", 4, 0, &error) && error != 0);
}

static void a_long_path_is_refused_not_cut(void) {
    char path[MAX_PATH + 40];
    DWORD error = 0;
    memset(path, 'x', sizeof(path));
    path[MAX_PATH - 4] = 0; /* the path fits, the temporary name does not */
    CHECK(!hlib_replace_file(path, "x", 1, 0, &error) && error == ERROR_FILENAME_EXCED_RANGE);
    path[MAX_PATH - 4] = 'x';
    path[sizeof(path) - 1] = 0;
    CHECK(!hlib_replace_file(path, "x", 1, 0, &error) && error == ERROR_FILENAME_EXCED_RANGE);
    CHECK(!hlib_replace_file("", "x", 1, 0, &error) && !hlib_replace_file(NULL, "x", 1, 0, &error));
}

int main(void) {
    replaces();
    failures_keep_the_old_file();
    a_long_path_is_refused_not_cut();
    DeleteFileA(NAME);
    HOSTTEST_END("filewrite_test");
}
