/* Host test of the byte-block save chunk (blockchunk.c): the lock and the running gate, the newer-version refusal, the
   session key note, an absent block, a damaged block, and the before and after steps. build.cmd test. */
#include <stdarg.h>
#include <stdlib.h>
#include <string.h>
#include "hlib.h"
#include "blockchunk.h"
#include "hosttest.h"

static int s_locked, s_newer, s_found, s_puts, s_notes, s_loads, s_before, s_after, s_load_result, s_running = 1;
static char s_log[256];
static uint8_t s_put[8];
static uint32_t s_put_len;
static const uint8_t s_block[3] = {1, 2, 3};

int hlib_locked(HlibLock *k, const char *site, HlibThunk fn, void *ctx) {
    (void)k, (void)site;
    s_locked++;
    fn(ctx);
    return 1;
}
int hlib_chunk_newer(HlibLock *k, const char *name, int version, int max) {
    (void)k, (void)name;
    return s_newer = version > max;
}
int hlib_saver_put(HlibSaver *s, const void *data, uint32_t len) {
    (void)s;
    s_puts++, s_put_len = len;
    memcpy(s_put, data, len);
    return 1;
}
int hlib_saver_get(HlibSaver *s, const void **data, uint32_t *len) {
    (void)s;
    *data = s_block, *len = sizeof s_block;
    return s_found;
}
void *hlib_persist_session(void) { return (void *)0x10; }
void hlib_keys_note(void **keys, int max, void *key) { (void)max, keys[0] = key, s_notes++; }
void hlib_logf(const char *fmt, ...) {
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(s_log, sizeof s_log, fmt, ap);
    va_end(ap);
}

static int running(void) { return s_running; }
static uint8_t *save(size_t *len) {
    uint8_t *b = (uint8_t *)malloc(2);
    b[0] = 7, b[1] = 9, *len = 2;
    return b;
}
static int load(const uint8_t *d, uint32_t len) { return s_loads++, (int)len == 3 && d[2] == 3 ? s_load_result : -1; }
static void before(void) { s_before++; }
static void after(void) { s_after++; }

static void *g_keys[2];
static HlibLock g_lock;
static const HlibBlock g_b = {"chunk_x", "modx", "thing(s)", "the state stays", "x save", "x load", 3, &g_lock,
                              running,   save,   load,       before,           after,    g_keys, 2};

int main(void) {
    /* save: the block is written under the lock, only while running */
    hlib_block_save(&g_b, NULL);
    CHECK(s_locked == 1 && s_puts == 1 && s_put_len == 2 && s_put[0] == 7 && s_put[1] == 9);
    s_running = 0;
    hlib_block_save(&g_b, NULL);
    CHECK(s_locked == 1 && s_puts == 1);
    /* load: a newer chunk is refused; an absent block notes the key and changes nothing; a block loads between before and after */
    s_running = 1;
    hlib_block_load(&g_b, NULL, 4);
    CHECK(s_newer && s_locked == 1 && s_loads == 0);
    hlib_block_load(&g_b, NULL, 3);
    CHECK(!s_newer && s_locked == 2 && s_notes == 1 && g_keys[0] == (void *)0x10 && s_loads == 0 && s_before == 0);
    s_found = 1, s_load_result = 5;
    hlib_block_load(&g_b, NULL, 3);
    CHECK(s_loads == 1 && s_before == 1 && s_after == 1 && !strcmp(s_log, "modx: 5 thing(s) loaded from the save"));
    s_load_result = -1;
    hlib_block_load(&g_b, NULL, 3);
    CHECK(!strcmp(s_log, "modx: the saved block is damaged, the state stays") && s_after == 2);
    HOSTTEST_END("blockchunk_test");
}
