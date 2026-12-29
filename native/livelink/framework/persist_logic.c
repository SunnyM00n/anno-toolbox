/* The save chunks' routes, the store of kept blocks and the passes of a load and a save (persist_logic.h). */
#include "persist_logic.h"
#include <stdlib.h>
#include <string.h>

void psl_block_name(char *out, const char *prefix, const char *chunk) {
    int n = 0;
    while (prefix && *prefix && n < 62) out[n++] = *prefix++;
    while (*chunk && n < 62) out[n++] = *chunk++;
    out[n] = 0;
}

int psl_route(int enabled, int registered, int any_owner_open) {
    if (!enabled) return registered ? PSL_ROUTE_MODULE : PSL_ROUTE_NONE;
    if (registered) return any_owner_open ? PSL_ROUTE_MODULE : PSL_ROUTE_KEEP;
    return any_owner_open ? PSL_ROUTE_NONE : PSL_ROUTE_KEEP;
}

int psl_guard_notice(int guard_needed, int check_running, int tripped) { return (guard_needed && !check_running) || tripped; }

long psl_savegame_gen(long load_gen, long save_gen) { return save_gen && save_gen == load_gen ? load_gen : 0; }

int psl_global_take(PslGlobal *g, long gen, long long stamp, int *first) {
    *first = g->gen != gen;
    if (*first) {
        g->gen = gen, g->best = stamp;
        return 1;
    }
    if (stamp <= g->best) return 0;
    g->best = stamp;
    return 1;
}

int psl_save_unguarded(int guard_needed, int check_running) { return guard_needed && !check_running; }

int psl_load_unguarded(int guard_needed, int verdict_gen, int load_gen) {
    return guard_needed && (verdict_gen == 0 || verdict_gen != load_gen);
}

static int same_name(const char *a, const char *b) { return strncmp(a, b, PSL_NAME_CAP - 1) == 0; }

static int row_of(const PslStore *s, const char *chunk, const void *session) {
    for (int i = 0; i < s->count; i++)
        if (s->rows[i].session == session && same_name(s->rows[i].chunk, chunk)) return i;
    return -1;
}

static void remove_row(PslStore *s, int i) {
    s->total_bytes -= s->rows[i].size;
    free(s->rows[i].bytes);
    s->rows[i] = s->rows[--s->count];
}

static int grow(PslStore *s) {
    if (s->count < s->cap) return 1;
    int cap = s->cap ? s->cap * 2 : 16;
    PslKept *rows = (PslKept *)realloc(s->rows, (size_t)cap * sizeof(PslKept));
    if (!rows) return 0;
    s->rows = rows;
    s->cap = cap;
    return 1;
}

int psl_keep(PslStore *s, const char *chunk, const void *session, const unsigned char *bytes, uint32_t size) {
    int old = row_of(s, chunk, session);
    if (old >= 0) remove_row(s, old); /* a refused copy must not leave an older one to be written back */
    if (size > PSL_KEEP_MAX_BYTES || s->total_bytes + size > PSL_KEEP_MAX_BYTES || !grow(s)) return 0;
    unsigned char *copy = (unsigned char *)malloc((size_t)size + 1); /* + 1: an empty block is a copy too */
    if (!copy) return 0;
    if (size) memcpy(copy, bytes, size);
    PslKept *k = &s->rows[s->count++];
    memset(k->chunk, 0, sizeof(k->chunk));
    for (int c = 0; c < PSL_NAME_CAP - 1 && chunk[c]; c++) k->chunk[c] = chunk[c];
    k->session = session;
    k->bytes = copy;
    k->size = size;
    s->total_bytes += size;
    return 1;
}

const PslKept *psl_kept(const PslStore *s, const char *chunk, const void *session) {
    int i = row_of(s, chunk, session);
    return i < 0 ? 0 : &s->rows[i];
}

int psl_forget_session(PslStore *s, const void *session) {
    int gone = 0;
    for (int i = s->count - 1; i >= 0; i--)
        if (s->rows[i].session == session) {
            remove_row(s, i);
            gone++;
        }
    return gone;
}

void psl_clear(PslStore *s) {
    while (s->count) remove_row(s, s->count - 1);
    free(s->rows);
    s->rows = 0;
    s->cap = 0;
    s->total_bytes = 0;
}

static int any_open(const PslOps *ops, const PslChunk *c) {
    for (int k = 0; k < PSL_OWNERS; k++)
        if (c->modules[k] != PSL_NO_MODULE && ops->is_open(ops->ctx, c->modules[k])) return 1;
    return 0;
}

static void lock(const PslOps *ops, int exclusive) {
    if (ops->lock) ops->lock(ops->ctx, exclusive);
}
static void unlock(const PslOps *ops, int exclusive) {
    if (ops->unlock) ops->unlock(ops->ctx, exclusive);
}

static void keep_one(PslStore *s, const PslOps *ops, const PslChunk *c, const void *session, PslCounts *out) {
    const unsigned char *bytes = 0;
    uint32_t size = 0;
    if (!ops->find(ops->ctx, c->chunk, &bytes, &size)) return; /* the save has none: nothing to keep */
    lock(ops, 1);
    int kept = psl_keep(s, c->chunk, session, bytes, size);
    unlock(ops, 1);
    if (!kept) {
        out->refused++;
        return;
    }
    out->kept++;
    out->bytes += size;
    if (!out->first) out->first = c->chunk;
}

void psl_load_pass(PslStore *s, const PslOps *ops, const PslChunk *chunks, int n, const void *session, PslCounts *out) {
    memset(out, 0, sizeof(*out));
    for (int i = 0; i < n; i++) {
        int route = psl_route(1, chunks[i].registered, any_open(ops, &chunks[i]));
        if (route == PSL_ROUTE_MODULE) {
            ops->module_load(ops->ctx, i);
            out->module_calls++;
            if (any_open(ops, &chunks[i])) continue;
            route = PSL_ROUTE_KEEP; /* its own load closed its gate: the block goes back as it came */
        }
        if (route == PSL_ROUTE_KEEP) keep_one(s, ops, &chunks[i], session, out);
    }
}

void psl_save_pass(PslStore *s, const PslOps *ops, const PslChunk *chunks, int n, const void *session, PslCounts *out) {
    memset(out, 0, sizeof(*out));
    for (int i = 0; i < n; i++) {
        int route = psl_route(1, chunks[i].registered, any_open(ops, &chunks[i]));
        if (route == PSL_ROUTE_MODULE) {
            ops->module_save(ops->ctx, i);
            out->module_calls++;
        } else if (route == PSL_ROUTE_KEEP) {
            lock(ops, 0);
            const PslKept *k = psl_kept(s, chunks[i].chunk, session);
            int wrote = k && ops->write(ops->ctx, chunks[i].chunk, k->bytes, k->size);
            if (wrote) {
                out->written++;
                out->bytes += k->size;
                if (!out->first) out->first = chunks[i].chunk;
            }
            unlock(ops, 0);
        }
    }
}
