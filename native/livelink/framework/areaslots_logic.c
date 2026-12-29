/* Per-area slots (areaslots_logic.h): who owns which index, which payload a combine reads, in what order, when one lapses. */
#include "areaslots_logic.h"
#include "build117.h"
#include <string.h>

long long asl_second(long long ms) {
    return ms < 0 ? -1 : ms / ASL_PERIOD_MS;
}

static void claim(ASlot *s, int area, void *key, unsigned gen) {
    memset(s, 0, sizeof(*s));
    s->used = 1;
    s->area = area;
    s->key = key;
    s->gen = gen;
    s->sec[0] = s->sec[1] = -1;
}

int asl_slot(ASlots *t, int area, void *key) {
    int free_at = -1, highest = -1;
    for (int i = 0; i < ASL_MAX; i++) {
        if (t->s[i].used && t->s[i].area == area) {
            t->s[i].key = key;
            t->s[i].gen = t->gen;
            return i;
        }
        if (!t->s[i].used) {
            if (free_at < 0) free_at = i;
        } else if (highest < 0 || t->s[i].area > t->s[highest].area) {
            highest = i;
        }
    }
    if (free_at < 0) {
        if (highest < 0 || t->s[highest].area <= area) return -1;
        free_at = highest; /* every peer keeps the lowest ASL_MAX area ids, whichever came first */
    }
    claim(&t->s[free_at], area, key, t->gen);
    return free_at;
}

int asl_due(const ASlots *t, int at, long long now) {
    long long s = asl_second(now);
    return s >= 0 && at >= 0 && at < ASL_MAX && t->s[at].used && t->s[at].sec[0] != s && t->s[at].sec[1] != s;
}

int asl_begin(ASlots *t, int at) {
    ASlot *s = &t->s[at];
    int b = s->sec[0] <= s->sec[1] ? 0 : 1; /* the older one (an empty one is -1: first) */
    s->sec[b] = -1;
    return b;
}

void asl_end(ASlots *t, int at, int buffer, long long second) {
    t->s[at].sec[buffer] = second;
}

static int read_buffer(const ASlot *s, long long second) {
    int best = -1;
    for (int b = 0; b < 2; b++) {
        long long w = s->sec[b];
        if (w < 0 || w >= second || second - w > ASL_MAX_AGE) continue;
        if (best < 0 || w > s->sec[best]) best = b;
    }
    return best;
}

int asl_order(const ASlots *t, int *out, int max) {
    int n = 0;
    for (int i = 0; i < ASL_MAX && n < max; i++) {
        if (!t->s[i].used) continue;
        int at = n++;
        /* insertion by area id: the order is the data's, not the arrival's */
        while (at > 0 && t->s[out[at - 1]].area > t->s[i].area) {
            out[at] = out[at - 1];
            at--;
        }
        out[at] = i;
    }
    return n;
}

int asl_readable(const ASlots *t, long long second, int *out, int max) {
    int order[ASL_MAX], n = asl_order(t, order, ASL_MAX), got = 0;
    for (int i = 0; i < n && got < max; i++) {
        int b = read_buffer(&t->s[order[i]], second);
        if (b >= 0) out[got++] = asl_payload(order[i], b);
    }
    return got;
}

int asl_step(ASlots *t) {
    int gone = 0;
    t->gen++;
    for (int i = 0; i < ASL_MAX; i++)
        if (t->s[i].used && t->gen - t->s[i].gen > ASL_STALE) {
            t->s[i].used = 0;
            gone++;
        }
    return gone;
}

int asl_drop_key(ASlots *t, void *key) {
    int gone = 0;
    for (int i = 0; i < ASL_MAX; i++)
        if (t->s[i].used && t->s[i].key == key) {
            t->s[i].used = 0;
            gone++;
        }
    return gone;
}

void asl_clear(ASlots *t) {
    memset(t, 0, sizeof(*t));
}

int asl_areas_of(int n, int (*area_of)(const void *ctx, int i), const void *ctx, int *out, int max, int *cut) {
    int got = 0;
    *cut = 0;
    for (int i = 0; i < n; i++) {
        int a = area_of(ctx, i), seen = a < 0;
        for (int j = 0; j < got && !seen; j++) seen = out[j] == a;
        if (seen) continue;
        if (got < max) out[got++] = a;
        else (*cut)++; /* counted once per component, not per area: a cut-off is the sign, not the count */
    }
    return got;
}

int asl_in_session(int area, int sid) { return area > 0 && (area & T_AREA_SESSION_MASK) == sid; }
