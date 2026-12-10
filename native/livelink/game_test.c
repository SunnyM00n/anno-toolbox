/* The game headers (game.h, build<game>.h) of the edition this is compiled for (-DHLIB_GAME_1800, -DHLIB_GAME_2205, none for Anno 117): the names agree with each other, the build guard has values and is not the subscription build's, and
   a game without an engine side has no target row at all. build.cmd test builds it once per game. */
#define _CRT_SECURE_NO_WARNINGS
#include "hlib.h"
#include "targets.h"
#include "hosttest.h"

#include <stdio.h>
#include <string.h>

static int starts_with(const char *s, const char *prefix) { return !strncmp(s, prefix, strlen(prefix)); }
static int ends_with(const char *s, const char *suffix) {
    size_t n = strlen(s), m = strlen(suffix);
    return n >= m && !strcmp(s + n - m, suffix);
}

/* "log/helper-library.ini" -> "log/" (in a static buffer); the whole text when it has no folder */
static const char *folder_of(const char *path) {
    static char buf[64];
    const char *slash = strrchr(path, '/');
    size_t n = slash ? (size_t)(slash - path) + 1 : strlen(path);
    if (n >= sizeof(buf)) n = sizeof(buf) - 1;
    memcpy(buf, path, n);
    buf[n] = 0;
    return buf;
}

int main(void) {
    int rows = 0;
    /* the id is the Toolbox's game key and every name that carries it agrees */
    CHECK(starts_with(G_ID, "anno") && strlen(G_ID) >= 7);
    CHECK(starts_with(G_USER_FOLDER, "/") && ends_with(G_USER_FOLDER, "/") && strlen(G_USER_FOLDER) > 2);
    CHECK(strcmp(G_SESSION_FILE, G_SESSION_DIR "/session.json") == 0);
    CHECK(strncmp(G_SESSION_DIR, "anno-live-link/", 15) == 0 && strcmp(G_SESSION_DIR + 15, G_ID) == 0);
    /* a game has its own pipe or none, and the helper's three files share one folder under the user folder */
    CHECK(!G_PIPE_BASE[0] || starts_with(G_PIPE_BASE, "\\\\.\\pipe\\" G_ID "-live-link-"));
    CHECK(G_LOG_UNSET_TARGETS == 0 || G_LOG_UNSET_TARGETS == 1);
    CHECK(strchr(G_SETTINGS_FILE, '/') && starts_with(G_LOG_FILE, folder_of(G_SETTINGS_FILE)));
    CHECK(starts_with(G_LOG_OLD_FILE, folder_of(G_SETTINGS_FILE)));
    /* the build guard names a real image, and none of the subscription builds' */
    CHECK(T_BUILD_FILESIZE > 20000000ULL && T_BUILD_TIMESTAMP != 0 && T_BUILD_SIZEOFIMAGE != 0);
    CHECK(T_BUILD_FILESIZE != 413154808ULL && T_BUILD_FILESIZE != 462464024ULL && T_BUILD_FILESIZE != 287982936ULL);
    for (int i = 0; i < T_COUNT; i++) rows += g_targets[i].rva != 0;
#if defined(HLIB_GAME_1800)
    CHECK(strcmp(G_ID, "anno1800") == 0 && strcmp(G_USER_FOLDER, "/Anno 1800/") == 0);
    CHECK(T_BUILD_FILESIZE == 430828056ULL && T_BUILD_TIMESTAMP == 0x673210E1u);
    CHECK(G_HAS_ENGINE == 0 && rows == 0);
#elif defined(HLIB_GAME_2205)
    CHECK(strcmp(G_ID, "anno2205") == 0 && strcmp(G_USER_FOLDER, "/Anno 2205/") == 0);
    CHECK(T_BUILD_FILESIZE == 172685744ULL && T_BUILD_TIMESTAMP == 0x5BAA3655u);
    CHECK(G_HAS_ENGINE == 0 && rows == 0);
#else
    CHECK(strcmp(G_ID, "anno117") == 0 && strcmp(G_USER_FOLDER, "/Anno 117 - Pax Romana/") == 0);
    /* 117's build header, not another game's: no build pinned, so an update's retarget passes */
    CHECK(T_BUILD_FILESIZE > 100000000ULL && T_BUILD_TIMESTAMP != 0 && T_BUILD_SIZEOFIMAGE > 0x10000000u);
    CHECK(G_HAS_ENGINE == 1 && rows > 100 && g_targets[T_UI_FRAME].rva != 0);
    CHECK(starts_with(G_GAME_LOG_PREFIX, "Anno117_") && starts_with(G_LOADER_LOG, "mods/"));
#endif
    if (fails) {
        printf("game_test: FAILED %d\n", fails);
        return 1;
    }
    printf("game_test: all passed (%s, %d target rows)\n", G_ID, rows);
    return 0;
}
