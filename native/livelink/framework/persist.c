/* Persistence: each module registers a versioned chunk, written as one extra named block into the game's own save
   through the engine's serializer (no side file). The engine looks fields up by name, so a vanilla game never asks
   for the block: an old save loads with defaults, a vanilla game drops the block on its next save. (The carrier, the
   block format and the meta part's marker.) With the switch `lifecycle` on, a chunk whose module is not active keeps
   its block as read (persist_logic.c); off, every chunk is its module's, as before. Start at hlib_persist_register,
   then hlib_persist_install. */
#include "core_int.h"
#include "framework.h"
#include "persist_logic.h"
#include "targets.h"
#include "util.h"
#include <string.h>

#define MAX_CHUNKS 64 /* 25 registration sites on 2026-11-06; check_build_numbers.py fails when they outgrow it */
#define BLOCK_MAGIC 0x4B433241u /* "A2CK" */

#define GLOBAL_MAGIC 0x4C473241u /* "A2GL": a game-wide chunk's stamp leads its payload */
#define GLOBAL_HEAD 12

static struct {
    const char *chunk;
    int version, global;
    HlibSaveFn save;
    HlibLoadFn load;
    PslGlobal gl;    /* a game-wide chunk: the newest stamp delivered in this load, and which load (persist_logic.h) */
    int module;      /* the installing module, -1 the framework's: its gate decides the chunk's route */
} s_chunks[MAX_CHUNKS];
static volatile LONG s_chunk_count;
static volatile LONG s_load_gen = 1; /* a new load starts a new choice of the game-wide blocks */
static volatile LONG s_save_gen;     /* the generation a savegame's meta read began; a game's end moves s_load_gen past it */
static SRWLOCK s_global_lock = SRWLOCK_INIT;

/* the blocks kept as read, per chunk and session, while their module is not active (switch `lifecycle`) */
static PslStore s_kept;
static SRWLOCK s_kept_lock = SRWLOCK_INIT;

static const HlibChunkOwner *owner_row(const char *chunk) {
    const HlibChunkOwner *t = hlib_edition()->chunk_owners;
    for (; t && t->chunk; t++)
        if (!strcmp(t->chunk, chunk)) return t;
    return NULL;
}

/* a registration whose module the edition's owner table does not name: its block's route would follow the wrong
   module while that module is off, so the line names both */
static void owner_check(const char *chunk, int module) {
    const HlibChunkOwner *row = owner_row(chunk);
    const char *key = module >= 0 && module < s_module_count ? s_modules[module]->name : NULL;
    if (!hlib_lifecycle_enabled() || !key) return;
    if (!row)
        hlib_logf("persist: chunk '%s' of module %s is not in the edition's owner table: while %s is not installed its "
                  "block is dropped at a save (lifecycle)",
                  chunk, key, key);
    else if (strcmp(row->owners[0], key) && (!row->owners[1] || strcmp(row->owners[1], key)))
        hlib_logf("persist: chunk '%s' registered by module %s, the owner table names %s (lifecycle)", chunk, key,
                  row->owners[0]);
}

#define MAX_ISLAND_FNS 8 /* trees and the harbor reach on 2026-11-14; the dive mask makes five registrars (2026-12-14) */
static HlibIslandFn s_island_fn[MAX_ISLAND_FNS];
static int s_island_module[MAX_ISLAND_FNS]; /* the installing module (the lifecycle's gate), -1 the framework's */
static volatile LONG s_island_fns;
/* the session whose state is being written or read, per thread: the engine runs session work as scheduler jobs, each
   with its own thread-local session context, so two sessions may serialise at once */
static __declspec(thread) void *s_session;

static int chunk_add(const char *chunk, int version, HlibSaveFn save, HlibLoadFn load, int global) {
    if (s_chunk_count >= MAX_CHUNKS) {
        hlib_logf("persist: chunk '%s' NOT registered: the table holds %d (MAX_CHUNKS), its state is not saved", chunk, MAX_CHUNKS);
        return 0;
    }
    s_chunks[s_chunk_count].chunk = chunk;
    s_chunks[s_chunk_count].version = version;
    s_chunks[s_chunk_count].global = global;
    s_chunks[s_chunk_count].save = save;
    s_chunks[s_chunk_count].load = load;
    s_chunks[s_chunk_count].module = hlib_installing_module();
    owner_check(chunk, s_chunks[s_chunk_count].module);
    InterlockedIncrement(&s_chunk_count); /* a save running meanwhile sees the entry whole */
    hlib_logf("persist: chunk '%s' v%d registered%s", chunk, version, global ? " (game-wide: the newest block wins)" : "");
    return 1;
}

int hlib_persist_register(const char *chunk, int version, HlibSaveFn save, HlibLoadFn load) {
    return chunk_add(chunk, version, save, load, 0);
}
int hlib_persist_register_legacy(const char *chunk, int version, HlibLoadFn load) {
    return chunk_add(chunk, version, NULL, load, 0);
}
int hlib_persist_register_global(const char *chunk, int version, HlibSaveFn save, HlibLoadFn load) {
    return chunk_add(chunk, version, save, load, 1);
}
void hlib_persist_load_begins(void) { InterlockedIncrement(&s_load_gen); }
void hlib_persist_savegame_begins(void) { s_save_gen = InterlockedIncrement(&s_load_gen); }
long hlib_persist_savegame_gen(void) { return psl_savegame_gen((long)s_load_gen, (long)s_save_gen); }

static int (*volatile s_guard_needed)(void);
static volatile LONG s_guard_verdict; /* the load generation a verdict was given for, 0 none */
static volatile LONG s_guard_logged, s_guard_tripped, s_guard_running; /* running: the check's hook is installed and alive */
void hlib_persist_guard(int (*needed)(void)) { s_guard_needed = needed; }
void hlib_persist_guard_running(int running) { s_guard_running = running != 0; }
void hlib_persist_guard_verdict(int given) { s_guard_verdict = given ? s_load_gen : 0; }

/* not at the meta part's read: whether the load menu reads a save's meta part during a game is not known */
void hlib_persist_game_over(void) {
    InterlockedIncrement(&s_load_gen); /* a verdict of an earlier load does not cover the next one */
    s_guard_logged = s_guard_tripped = 0; /* the notice and the log line are once a game */
    AcquireSRWLockExclusive(&s_kept_lock); /* no kept block of this game may reach the next one's saves */
    psl_clear(&s_kept);
    ReleaseSRWLockExclusive(&s_kept_lock);
}

void hlib_persist_session_over(void *key) {
    AcquireSRWLockExclusive(&s_kept_lock);
    psl_forget_session(&s_kept, key);
    ReleaseSRWLockExclusive(&s_kept_lock);
}

void hlib_persist_on_island(HlibIslandFn fn) {
    if (s_island_fns >= MAX_ISLAND_FNS) {
        hlib_logf("persist: an island listener NOT registered: the table holds %d (MAX_ISLAND_FNS)", MAX_ISLAND_FNS);
        return;
    }
    s_island_fn[s_island_fns] = fn;
    s_island_module[s_island_fns] = hlib_installing_module();
    InterlockedIncrement(&s_island_fns);
}

void hlib_persist_owned(int module, int *chunks, int *islands) {
    *chunks = *islands = 0;
    for (int i = 0; i < s_chunk_count; i++) *chunks += s_chunks[i].module == module;
    for (int i = 0; i < s_island_fns; i++) *islands += s_island_module[i] == module;
}
void *hlib_persist_session(void) { return s_session; }

/* the engine's name key: FNV-1a hash, padding, text pointer, length */
typedef struct {
    uint32_t hash;
    uint32_t pad;
    const char *text;
    unsigned long long len;
} NameKey;

static void make_key(NameKey *k, const char *text) {
    unsigned long long n = strlen(text);
    k->hash = hlib_fnv1a_bytes(HLIB_FNV_OFFSET, text, (size_t)n);
    k->pad = 0;
    k->text = text;
    k->len = n;
}

struct HlibSaver {
    void *stream;
    int writing;
    int version;
    int global;
    const char *chunk;
    uint32_t wrote;
    const unsigned char *payload;
    uint32_t payload_len;
    int first; /* a load: the first call of this load for the chunk (always 1 for a per-session chunk) */
};

int hlib_saver_first(const HlibSaver *s) { return s && s->first; }

typedef unsigned long long (*NameFn)(void *table, NameKey *key);
typedef long long (*WriteFn)(void *stream, short id, int size, const void *data);
typedef unsigned int *(*FindFn)(void *stream, short id);

/* the save prefix of the data set in use, "" the edition's (it is written into saves) */
static char s_save_prefix[MDS_SAVE_PREFIX_CAP];

void hlib_persist_prefix(const char *prefix) { lstrcpynA(s_save_prefix, prefix ? prefix : "", sizeof(s_save_prefix)); }

static void block_name(char *out, const char *chunk) {
    psl_block_name(out, s_save_prefix[0] ? s_save_prefix : hlib_edition()->save_prefix, chunk);
}

int hlib_stream_reading(void *stream) { return *((unsigned char *)stream + T_OFF_STREAM_READ) != 0; }

/* the chunk's block name added to a stream being written, its id in *id; 0 when the stream or the targets are not
   there */
static int block_id(void *stream, const char *chunk, short *id) {
    NameFn add = (NameFn)hlib_target(T_SER_NAME_ADD);
    if (!stream || hlib_stream_reading(stream) || !add || !hlib_target(T_SER_WRITE_ATTRIB)) return 0;
    char name[72];
    NameKey key;
    block_name(name, chunk);
    make_key(&key, name);
    void *table = *(void **)((char *)stream + T_OFF_STREAM_NAMES);
    *id = (short)add(table, &key);
    return 1;
}

static void attribute_write(void *stream, short id, uint32_t size, const void *bytes) {
    WriteFn write = (WriteFn)hlib_target(T_SER_WRITE_ATTRIB);
    write(stream, id, (int)size, bytes);
    *(int *)((char *)stream + T_OFF_STREAM_ATTRS) += 1;
}

int hlib_block_put(void *stream, const char *chunk, int version, const void *data, uint32_t len) {
    short id;
    if (!block_id(stream, chunk, &id) || len > UINT32_MAX - 12) return 0; /* the header must not wrap the size */
    uint32_t total = 12 + len;
    unsigned char *buf = (unsigned char *)HeapAlloc(GetProcessHeap(), 0, total);
    if (!buf) return 0;
    ((uint32_t *)buf)[0] = BLOCK_MAGIC;
    ((uint32_t *)buf)[1] = (uint32_t)version;
    ((uint32_t *)buf)[2] = len;
    if (len) memcpy(buf + 12, data, len);
    attribute_write(stream, id, total, buf);
    HeapFree(GetProcessHeap(), 0, buf);
    return (int)total;
}

/* a kept block written back: the attribute's bytes exactly as the save held them */
static int attribute_put(void *stream, const char *chunk, const unsigned char *bytes, uint32_t size) {
    short id;
    if (!block_id(stream, chunk, &id)) return 0;
    attribute_write(stream, id, size, bytes);
    return 1;
}

int hlib_saver_put(HlibSaver *s, const void *data, uint32_t len) {
    if (!s || !s->writing || s->wrote) return 0;
    if (!s->global) {
        int total = hlib_block_put(s->stream, s->chunk, s->version, data, len);
        s->wrote = (uint32_t)total;
        return total > 0;
    }
    /* a game-wide chunk: the game time of the save leads it, so a load takes the newest of the sessions' blocks */
    unsigned char *buf = (unsigned char *)HeapAlloc(GetProcessHeap(), 0, GLOBAL_HEAD + len);
    if (!buf) return 0;
    long long stamp = hlib_meta_time_ms();
    uint32_t head[3] = {GLOBAL_MAGIC, (uint32_t)(stamp < 0 ? 0 : stamp), (uint32_t)((stamp < 0 ? 0 : stamp) >> 32)};
    memcpy(buf, head, GLOBAL_HEAD);
    if (len) memcpy(buf + GLOBAL_HEAD, data, len);
    int total = hlib_block_put(s->stream, s->chunk, s->version, buf, GLOBAL_HEAD + len);
    HeapFree(GetProcessHeap(), 0, buf);
    s->wrote = (uint32_t)total;
    return total > 0;
}

/* A game-wide block read: its stamp stripped (an older block has none: stamp 0); 1 when the module should load it, the
   first of this load or a newer one than delivered so far. An absent block (stamp -1) counts only as the first. */
static int global_take(int i, HlibSaver *sv, int found) {
    long long stamp = -1;
    if (found) {
        stamp = 0;
        if (sv->payload_len >= GLOBAL_HEAD && ((const uint32_t *)sv->payload)[0] == GLOBAL_MAGIC) {
            const uint32_t *h = (const uint32_t *)sv->payload;
            stamp = (long long)h[1] | (long long)h[2] << 32;
            sv->payload += GLOBAL_HEAD;
            sv->payload_len -= GLOBAL_HEAD;
        }
    }
    int take, first;
    AcquireSRWLockExclusive(&s_global_lock);
    take = psl_global_take(&s_chunks[i].gl, (long)s_load_gen, stamp, &first);
    ReleaseSRWLockExclusive(&s_global_lock);
    sv->first = first;
    return take;
}

int hlib_saver_get(HlibSaver *s, const void **data, uint32_t *len) {
    if (!s || s->writing || !s->payload) return 0;
    *data = s->payload;
    *len = s->payload_len;
    return 1;
}

/* The attribute under one chunk's block name in a save being read, whatever it holds: its size and bytes; 0 none. */
static int attribute_find(void *stream, const char *chunk, const unsigned int **bytes, uint32_t *size) {
    NameFn find = (NameFn)hlib_target(T_SER_NAME_FIND);
    FindFn attrib = (FindFn)hlib_target(T_SER_FIND_ATTRIB);
    if (!find || !attrib) return 0;
    char name[72];
    NameKey key;
    block_name(name, chunk);
    make_key(&key, name);
    unsigned long long id = find(*(void **)((char *)stream + T_OFF_STREAM_NAMES), &key);
    if ((unsigned)id == 0xffffffffu) return 0;
    unsigned int *a = attrib(stream, (short)id);
    if (!a) return 0;
    *size = a[0];
    *bytes = a + 2;
    return 1;
}

/* The block of one chunk in a save being read: its stored version and payload, 0 if absent or damaged. */
int hlib_block_find(void *stream, const char *chunk, int *version, const unsigned char **payload, uint32_t *len) {
    const unsigned int *d;
    uint32_t size;
    if (!attribute_find(stream, chunk, &d, &size)) return 0;
    if (size < 12 || d[0] != BLOCK_MAGIC || d[2] > size - 12) return 0;
    *version = (int)d[1];
    *payload = (const unsigned char *)(d + 3);
    *len = d[2];
    return 1;
}

int hlib_stream_name_id(void *stream, const char *name) {
    NameFn find = (NameFn)hlib_target(T_SER_NAME_FIND);
    NameKey key;
    if (!stream || !find) return -1;
    make_key(&key, name);
    unsigned long long id = find(*(void **)((char *)stream + T_OFF_STREAM_NAMES), &key);
    return (unsigned)id == 0xffffffffu ? -1 : (int)(unsigned short)id;
}

int hlib_stream_get_int(void *stream, const char *name, int *out) {
    FindFn attrib = (FindFn)hlib_target(T_SER_FIND_ATTRIB);
    int id = hlib_stream_name_id(stream, name);
    if (id < 0 || !attrib || !hlib_stream_reading(stream)) return 0;
    unsigned int *a = attrib(stream, (short)id);
    if (!a || a[0] != 4) return 0;
    *out = (int)a[2];
    return 1;
}

uint32_t hlib_stream_offset(void *stream) { return *(uint32_t *)((char *)stream + T_OFF_STREAM_WOFF); }

unsigned char *hlib_stream_bytes(void *stream) {
    unsigned char **v = *(unsigned char ***)((char *)stream + T_OFF_STREAM_BUF);
    return v ? v[0] : NULL;
}

typedef struct {
    void *rm;
    void *stream;
    void *ctx;
} SerCall;

/* 1 while the mode's save check is down: a load reads every chunk as absent and a save writes none (the engine's own
   save still runs). A load is guarded by its generation's verdict (the meta part is read just before its chunks), a save
   only by the check running at all (the meta part is written after the chunks, so no per-save verdict exists yet).
   Logged loudly once a game; hlib_persist_guard_tripped tells the UI (the script readout) to show its notice. */
static int guard_down(int reading) {
    int (*needed)(void) = s_guard_needed;
    int on = needed && needed();
    if (!(reading ? psl_load_unguarded(on, (int)s_guard_verdict, (int)s_load_gen) : psl_save_unguarded(on, (int)s_guard_running)))
        return 0;
    s_guard_tripped = 1;
    if (!InterlockedExchange(&s_guard_logged, 1))
        hlib_log("persist: ERROR the mode's save check is not running: saves carry none of the library's data and its "
                 "chunks load as absent until the game is restarted");
    return 1;
}
int hlib_persist_guard_tripped(void) {
    int (*needed)(void) = s_guard_needed;
    return psl_guard_notice(needed && needed(), (int)s_guard_running, (int)s_guard_tripped);
}

/* one chunk's save or load; a fault in a module's callback is its own, the other chunks go on */
typedef struct {
    void *rm, *stream;
    int i, reading;
} ChunkCall;

static void chunk_work(void *p) {
    ChunkCall *c = (ChunkCall *)p;
    int i = c->i;
    HlibSaver sv = {0};
    sv.stream = c->stream;
    sv.writing = !c->reading;
    sv.chunk = s_chunks[i].chunk;
    sv.version = s_chunks[i].version;
    sv.global = s_chunks[i].global;
    sv.first = 1;
    if (!c->reading) {
        if (s_chunks[i].save) s_chunks[i].save(&sv, s_chunks[i].version);
        return;
    }
    int found = hlib_block_find(c->stream, s_chunks[i].chunk, &sv.version, &sv.payload, &sv.payload_len);
    if (!s_chunks[i].load) return;
    if (guard_down(1)) { /* the mode's save check is not running: no save is read as valid */
        int m = s_chunks[i].module; /* as a normal load, only an open module is reached */
        if (!hlib_lifecycle_enabled() || (m != PSL_NO_MODULE && hlib_module_open(m))) s_chunks[i].load(&sv, 0);
        return;
    }
    if (sv.global && !global_take(i, &sv, found)) { /* passed over for a newer block: handed on as absent */
        found = 0;
        sv.payload = NULL;
        sv.payload_len = 0;
    }
    if (found)
        s_chunks[i].load(&sv, sv.version);
    else
        s_chunks[i].load(&sv, 0); /* no block: an older save, the module keeps its defaults */
}

static void chunk_guarded(SerCall *c, int i, int reading) {
    ChunkCall cc = {c->rm, c->stream, i, reading};
    char site[64];
    hlib_format(site, sizeof(site), "persist %s %s", reading ? "load" : "save", s_chunks[i].chunk);
    hlib_guarded(site, chunk_work, &cc);
}

/* The core's side of a pass with the switch `lifecycle` on (persist_logic.h PslOps); ctx is the serializer call. */
static int op_open(void *ctx, int module) {
    (void)ctx;
    return module != PSL_NO_MODULE && hlib_module_open(module);
}
static int op_find(void *ctx, const char *chunk, const unsigned char **bytes, uint32_t *size) {
    const unsigned int *d;
    if (!attribute_find(((SerCall *)ctx)->stream, chunk, &d, size)) return 0;
    *bytes = (const unsigned char *)d;
    return 1;
}
static int op_write(void *ctx, const char *chunk, const unsigned char *bytes, uint32_t size) {
    return attribute_put(((SerCall *)ctx)->stream, chunk, bytes, size);
}
static void op_load(void *ctx, int i) { chunk_guarded((SerCall *)ctx, i, 1); }
static void op_save(void *ctx, int i) { chunk_guarded((SerCall *)ctx, i, 0); }
static void op_lock(void *ctx, int exclusive) {
    (void)ctx;
    if (exclusive) AcquireSRWLockExclusive(&s_kept_lock);
    else AcquireSRWLockShared(&s_kept_lock);
}
static void op_unlock(void *ctx, int exclusive) {
    (void)ctx;
    if (exclusive) ReleaseSRWLockExclusive(&s_kept_lock);
    else ReleaseSRWLockShared(&s_kept_lock);
}

/* the registered chunks at their own indexes, then the owner table's chunks no install registered */
static int pass_chunks(PslChunk *out, int cap) {
    int n = 0;
    for (int i = 0; i < s_chunk_count && n < cap; i++, n++) {
        out[n].chunk = s_chunks[i].chunk;
        out[n].modules[0] = s_chunks[i].module;
        out[n].modules[1] = PSL_NO_MODULE;
        out[n].registered = 1;
    }
    for (const HlibChunkOwner *t = hlib_edition()->chunk_owners; t && t->chunk && n < cap; t++) {
        int known = 0;
        for (int i = 0; i < s_chunk_count && !known; i++) known = !strcmp(s_chunks[i].chunk, t->chunk);
        if (known) continue;
        out[n].chunk = t->chunk;
        for (int k = 0; k < PSL_OWNERS; k++) {
            int m = t->owners[k] ? hlib_module_index(t->owners[k]) : -1;
            out[n].modules[k] = m < 0 ? PSL_NO_MODULE : m;
        }
        out[n].registered = 0;
        n++;
    }
    return n;
}

static void run_owned(SerCall *c, int reading) {
    static int n_kept, n_written, n_refused;
    PslChunk chunks[MAX_CHUNKS * 2];
    PslCounts k;
    const PslOps ops = {c, op_open, op_find, op_write, op_load, op_save, op_lock, op_unlock};
    int n = pass_chunks(chunks, MAX_CHUNKS * 2);
    if (reading) psl_load_pass(&s_kept, &ops, chunks, n, c->rm, &k);
    else psl_save_pass(&s_kept, &ops, chunks, n, c->rm, &k);
    if (k.kept)
        hlib_log_n(&n_kept, 16, "persist: session %p read: %d block(s) of modules not active kept as the save held them "
                   "(%s first, %u bytes), written back unchanged at its saves (lifecycle)",
                   c->rm, k.kept, k.first, (unsigned)k.bytes);
    if (k.written)
        hlib_log_n(&n_written, 16, "persist: session %p written: %d kept block(s) written back unchanged (%s first, %u "
                   "bytes; lifecycle)",
                   c->rm, k.written, k.first, (unsigned)k.bytes);
    if (k.refused)
        hlib_log_n(&n_refused, 8, "persist: session %p read: %d block(s) of modules not active NOT kept (over %u MB "
                   "kept, or no memory): dropped at its next save, as before (lifecycle)",
                   c->rm, k.refused, (unsigned)(PSL_KEEP_MAX_BYTES >> 20));
}

static void run_chunks(SerCall *c, int reading) {
    int down = guard_down(reading);
    if (down && !reading) return; /* a save without the library's data, never an empty state over a good one */
    if (hlib_lifecycle_enabled() && !down) {
        run_owned(c, reading);
        return;
    }
    for (int i = 0; i < s_chunk_count; i++) chunk_guarded(c, i, reading);
}

static void serialize_work(void *p) {
    SerCall *c = (SerCall *)p;
    int mode = *(int *)((char *)c->ctx + T_OFF_SERCTX_MODE);
    if (mode == T_SER_MODE_PLACE_A || mode == T_SER_MODE_PLACE_B) {
        char *placement = *(char **)((char *)c->ctx + T_OFF_SERCTX_PLACEMENT);
        /* the session watch first: a key back from an earlier game ends before the island reaches a module */
        if (placement) hlib_session_merge(*(short *)(placement + T_OFF_PLACE_SESSION) & T_AREA_SESSION_MASK, c->rm);
        for (int i = 0; i < s_island_fns; i++) /* the gate is open for all with the switch lifecycle off */
            if (hlib_module_open(s_island_module[i])) s_island_fn[i](c->rm, placement);
        return;
    }
    if (mode != T_SER_MODE_STATE_A && mode != T_SER_MODE_STATE_B) return;
    int reading = *((unsigned char *)c->stream + T_OFF_STREAM_READ) != 0;
    if (reading) hlib_session_loaded(c->rm);
    s_session = c->rm;
    __try {
        run_chunks(c, reading);
    } __finally {
        s_session = NULL;
    }
}

static void (*o_serialize)(void *, void *, void *);

static void serialize_observer(void *rm, void *stream, void *ctx) {
    o_serialize(rm, stream, ctx);
    SerCall c = {rm, stream, ctx};
    hlib_guarded("persist", serialize_work, &c);
}

/* placed on the first pass with a chunk or an island listener and the serializer's targets matched; a chunk
   registered later rides it as well */
void hlib_persist_install(int final) {
    static int done, config;
    if (done) return;
    if (!hlib_target_ok(T_REGROW_SERIALIZE) || !hlib_target_ok(T_SER_NAME_ADD) || !hlib_target_ok(T_SER_NAME_FIND) ||
        !hlib_target_ok(T_SER_FIND_ATTRIB) || !hlib_target_ok(T_SER_WRITE_ATTRIB)) {
        if (final) {
            done = 1;
            hlib_logf("persist: %d chunk(s) registered; the session serializer is not available, save I/O idle",
                       (int)s_chunk_count);
        }
        return;
    }
    done = 1;
    if (!config++) { /* the settings and the random salt ride every game the serializer can save, whatever else registered */
        hlib_config_persist();
        hlib_rngsalt_register();
    }
    HlibLayer l = {T_REGROW_SERIALIZE, HLIB_AFTER, (void *)serialize_observer, (void **)&o_serialize, 0};
    if (hlib_layers("persist", &l, 1)) {
        hlib_logf("persist: %d chunk(s) ride the session state serializer", (int)s_chunk_count);
        int owned = 0;
        for (const HlibChunkOwner *t = hlib_edition()->chunk_owners; t && t->chunk; t++) owned++;
        if (hlib_lifecycle_enabled())
            hlib_logf("persist: the owner table names %d chunk(s); a block whose module is not active is kept as the "
                      "save held it and written back unchanged (lifecycle)",
                      owned);
    }
}
