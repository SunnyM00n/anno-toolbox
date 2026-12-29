/* The pool watch (poolwatch_logic.h). */
#include "poolwatch_logic.h"
#include <string.h>

void pw_reset(PoolWatch *w) { memset(w, 0, sizeof(*w)); }

static PWArea *find(PoolWatch *w, const void *area) {
    for (int i = 0; i < w->n; i++)
        if (w->a[i].area == area) return &w->a[i];
    return NULL;
}

static long long newest(const PWArea *e) {
    long long t = -1;
    for (int k = 0; k < e->n; k++)
        if (e->step[k] > t) t = e->step[k];
    return t;
}

/* a full table gives up the area whose newest report is the oldest */
static PWArea *take(PoolWatch *w, const void *area) {
    if (w->n < PW_AREAS) {
        PWArea *e = &w->a[w->n++];
        memset(e, 0, sizeof(*e));
        e->area = area;
        return e;
    }
    int old = 0;
    for (int i = 1; i < w->n; i++)
        if (newest(&w->a[i]) < newest(&w->a[old])) old = i;
    memset(&w->a[old], 0, sizeof(w->a[old]));
    w->a[old].area = area;
    return &w->a[old];
}

void pw_want(PoolWatch *w) { w->wanted = 1; }

void pw_report(PoolWatch *w, const void *area, const void *pool, long long step_ms, int empty) {
    if (!w->wanted) return;
    PWArea *e = find(w, area);
    if (!e) e = take(w, area);
    int k = -1;
    for (int i = 0; i < e->n; i++)
        if (e->pool[i] == pool) k = i;
    if (k < 0 && e->n < PW_POOLS) k = e->n++;
    if (k < 0) k = e->step[0] <= e->step[1] ? 0 : 1; /* a third pool pointer: the pool was rebuilt, the one reported longest ago goes */
    e->pool[k] = pool;
    e->step[k] = step_ms, e->empty[k] = empty != 0;
}

static int fresh(long long step, long long now) { return step <= now && now - step <= PW_FRESH_MS; }

int pw_empty(const PoolWatch *w, const void *area, long long now_ms) {
    for (int i = 0; i < w->n; i++) {
        const PWArea *e = &w->a[i];
        if (e->area != area) continue;
        for (int k = 0; k < e->n; k++)
            if (fresh(e->step[k], now_ms) && !e->empty[k]) return 0;
        if (e->n < PW_POOLS || !fresh(e->step[0], now_ms) || !fresh(e->step[1], now_ms) || e->step[0] != e->step[1]) return -1;
        return e->empty[0] && e->empty[1] ? 1 : -1;
    }
    return -1;
}

int pw_known(const PoolWatch *w, const void *area) {
    for (int i = 0; i < w->n; i++)
        if (w->a[i].area == area) return w->a[i].n;
    return 0;
}
