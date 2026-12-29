/* The save chunk most modules write: one byte block of the module's state. The module hands a descriptor (HlibBlock in
   hlib.h) and calls hlib_block_save / hlib_block_load from its two chunk callbacks; the lock, the newer-version check,
   the session key note, the absent block and the log lines are here once. Start at hlib_block_load. */
#include <stdlib.h>
#include "hlib.h"
#include "blockchunk.h"
#include "util.h"

typedef struct {
    const HlibBlock *b;
    HlibSaver *sv;
} BlockCall;

static void save_work(void *p) {
    const BlockCall *k = (const BlockCall *)p;
    size_t len = 0;
    uint8_t *data = k->b->save(&len);
    if (data) hlib_saver_put(k->sv, data, (uint32_t)len);
    free(data);
}

static void load_work(void *p) {
    const BlockCall *k = (const BlockCall *)p;
    const HlibBlock *b = k->b;
    const void *data;
    uint32_t len;
    hlib_keys_note(b->keys, b->nkeys, hlib_persist_session());
    if (!hlib_saver_get(k->sv, &data, &len)) return; /* absent: an older save, the state stays */
    if (b->before) b->before();
    int n = b->load((const uint8_t *)data, len);
    if (n < 0) hlib_logf("%s: the saved block is damaged, %s", b->name, b->damaged);
    else hlib_logf("%s: %d %s loaded from the save", b->name, n, b->noun);
    if (b->after) b->after();
}

void hlib_block_save(const HlibBlock *b, HlibSaver *sv) {
    BlockCall k = {b, sv};
    if (b->running()) hlib_locked(b->lock, b->save_site, save_work, &k);
}

void hlib_block_load(const HlibBlock *b, HlibSaver *sv, int version) {
    BlockCall k = {b, sv};
    if (hlib_chunk_newer(b->lock, b->chunk, version, b->version)) return;
    if (b->running()) hlib_locked(b->lock, b->load_site, load_work, &k);
}
