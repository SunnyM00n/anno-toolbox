/* Per-session records, pure (util.h): the record slots and the game's session keys, the areas' turns and notes, the
   session watch's records and the game time a context gives. Start at hlib_sess_slot. */
#include "util.h"
#include "build117.h"

/* per-session records */
int hlib_sess_slot(const HlibSessTable *t, void *key, int create, int *reused) {
    unsigned char *r = (unsigned char *)t->records;
    size_t stride = t->stride;
    int *n = t->n, max = t->max;
    uint32_t *clock = t->clock;
    int lru = -1;
    if (reused) *reused = 0;
    if (!key) return -1;
    for (int i = 0; i < *n; i++) {
        HlibSessHead *h = (HlibSessHead *)(r + (size_t)i * stride);
        if (h->key == key) {
            h->used = ++*clock;
            return i;
        }
        if (lru < 0 || h->used < ((HlibSessHead *)(r + (size_t)lru * stride))->used) lru = i;
    }
    if (!create || max < 1) return -1;
    if (*n < max) return (*n)++;
    if (reused) *reused = 1;
    return lru;
}

void hlib_keys_note(void **keys, int max, void *key) {
    int free_at = -1;
    for (int i = 0; key && i < max; i++) {
        if (keys[i] == key) return;
        if (!keys[i] && free_at < 0) free_at = i;
    }
    if (key && free_at >= 0) keys[free_at] = key;
}

int hlib_keys_drop(void **keys, int max, void *key) {
    int live = 0;
    for (int i = 0; i < max; i++) {
        if (keys[i] == key) keys[i] = NULL;
        live += keys[i] != NULL;
    }
    return live;
}

/* per-island turns of a pass */
int hlib_area_due(HlibAreaClocks *k, int area, long long now, long long period, long long *dt) {
    int i = 0, oldest = 0;
    if (dt) *dt = 0;
    while (i < k->n && k->c[i].area != area) {
        if (k->c[i].last_ms < k->c[oldest].last_ms) oldest = i;
        i++;
    }
    if (i == k->n) { /* a new area: its first turn */
        i = k->n < HLIB_AREA_CLOCKS ? k->n++ : oldest;
        k->c[i].area = area;
        k->c[i].last_ms = now;
        return 1;
    }
    HlibAreaClock *c = &k->c[i];
    if (now >= c->last_ms && now - c->last_ms < period) return 0;
    if (dt && now > c->last_ms) *dt = now - c->last_ms;
    c->last_ms = now;
    return 1;
}

int hlib_call_due(HlibCallAreas *c, HlibAreaClocks *k, int area, long long now, long long period) {
    for (int i = 0; i < c->n; i++)
        if (c->area[i] == area) return c->due[i];
    if (c->n >= HLIB_CALL_AREAS) return 0; /* not remembered, it could take its turn twice: a later call has it */
    long long dt = 0;
    int due = hlib_area_due(k, area, now, period, &dt);
    c->area[c->n] = area;
    c->due[c->n] = (signed char)due;
    c->dt[c->n++] = dt;
    return due;
}

int hlib_call_took(const HlibCallAreas *c, int area, long long *dt) {
    for (int i = 0; i < c->n; i++)
        if (c->area[i] == area) {
            if (dt) *dt = c->dt[i];
            return c->due[i];
        }
    return 0;
}

long long hlib_turn_ms(long long dt, long long first, long long max) {
    long long t = dt > 0 ? dt : first;
    return t > max ? max : t;
}

unsigned hlib_hash_ints(const int *v, int n) {
    unsigned h = HLIB_FNV_OFFSET;
    for (int i = 0; i < n; i++) h = hlib_fnv1a_word(h, (uint32_t)v[i]);
    return h;
}

int hlib_note_changed(HlibNotes *t, int area, const int *v, int nv) {
    unsigned h = hlib_hash_ints(v, nv);
    int i = 0;
    while (i < t->n && t->area[i] != area) i++;
    if (i == t->n) {
        if (t->n >= HLIB_NOTES) return 1;
        t->n++;
        t->area[i] = area;
    } else if (t->hash[i] == h) {
        return 0;
    }
    t->hash[i] = h;
    return 1;
}

/* the session watch's records (util.h) */
void hlib_life_note(HlibLifeSlot *slots, int sid, void *key, void *ctx, long long now, HlibLifeEvent *ev) {
    ev->ended = NULL;
    ev->moved_from = -1;
    ev->fresh = 0;
    if (sid < 0 || sid >= HLIB_LIFE_SLOTS || !key) return;
    int was = -1;
    for (int i = 0; i < HLIB_LIFE_SLOTS && was < 0; i++)
        if (slots[i].key == key) was = i;
    if (slots[sid].key && slots[sid].key != key) ev->ended = slots[sid].key; /* another session took the slot */
    if (was >= 0 && was != sid) { /* the same session at another slot: its record moves */
        slots[sid] = slots[was];
        slots[was].key = slots[was].ctx = NULL;
        ev->moved_from = was;
    }
    ev->fresh = was < 0;
    slots[sid].key = key;
    if (ctx) slots[sid].ctx = ctx;
    slots[sid].last = now;
}

void *hlib_life_close(HlibLifeSlot *slots, int sid, void *key) {
    if (!key && sid >= 0 && sid < HLIB_LIFE_SLOTS) key = slots[sid].key;
    for (int i = 0; i < HLIB_LIFE_SLOTS; i++)
        if ((i == sid && (!key || slots[i].key == key)) || (key && slots[i].key == key)) slots[i].key = slots[i].ctx = NULL;
    return key;
}

long long hlib_game_time_pick(int has_ctx, int state, long long ctx_ms, long long global_ms) {
    if (!has_ctx || state == T_CTX_STATE_NONE) return -1;
    if (state == T_CTX_STATE_PLAYED_A || state == T_CTX_STATE_PLAYED_B) return global_ms >= 0 ? global_ms : -1;
    return ctx_ms;
}
