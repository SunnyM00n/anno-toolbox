/* Host test of the log's hold (logging.c): the lines from before the Documents folder is known are written once it is,
   in their order, and nothing is written before. build.cmd test. */
#define _CRT_SECURE_NO_WARNINGS
#include "framework.h"
#include "hlib.h"
#include "hosttest.h"

#include <stdio.h>
#include <string.h>

static char s_log[MAX_PATH * 2];

static int log_text(char *out, int cap) {
    FILE *f = fopen(s_log, "rb");
    if (!f) return -1;
    int n = (int)fread(out, 1, (size_t)cap - 1, f);
    fclose(f);
    out[n] = 0;
    return n;
}

int main(void) {
    char temp[MAX_PATH], home[MAX_PATH], path[MAX_PATH * 2], text[4096];
    GetTempPathA(MAX_PATH, temp);
    snprintf(home, sizeof home, "%shlib-log-%lu", temp, GetCurrentProcessId());
    CreateDirectoryA(home, NULL);
    SetEnvironmentVariableA("USERPROFILE", home); /* the documents folder while the shell was not asked */
    snprintf(path, sizeof path, "%s\\Documents", home);
    CreateDirectoryA(path, NULL);
    CHECK(hlib_user_path(s_log, ""));
    CreateDirectoryA(s_log, NULL);
    CHECK(hlib_user_path(path, "log"));
    CreateDirectoryA(path, NULL);
    CHECK(hlib_user_path(s_log, G_LOG_FILE));

    hlib_log_hold();
    hlib_log("early one");
    hlib_logf("early %s", "two");
    CHECK(log_text(text, sizeof text) < 0); /* nothing written yet */
    hlib_log_release();
    hlib_log("later");
    CHECK(log_text(text, sizeof text) > 0);
    const char *one = strstr(text, "early one"), *two = strstr(text, "early two"), *later = strstr(text, "later");
    CHECK(one && two && later && one < two && two < later);
    hlib_log_release(); /* a second release writes nothing again */
    CHECK(log_text(text, sizeof text) > 0 && !strstr(strstr(text, "early one") + 1, "early one"));

    DeleteFileA(s_log);
    CHECK(hlib_user_path(path, "log"));
    RemoveDirectoryA(path);
    CHECK(hlib_user_path(path, ""));
    RemoveDirectoryA(path);
    snprintf(path, sizeof path, "%s\\Documents", home);
    RemoveDirectoryA(path);
    RemoveDirectoryA(home);
    HOSTTEST_END("logging_test");
}
