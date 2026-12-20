/* The account core (account_logic.h): scope, registry, accounts and transfers, the three supplies, modifiers, the
   curves and the composer. Pure C; account_test.c covers it, and the energy and eco balance rules of economy/ run on it. */
#include "account_logic.h"
#include "util.h"
#include <math.h>
#include <stdlib.h>
#include <string.h>

/* scope */

AcScope ac_scope(int kind, uint32_t a, uint32_t b) {
    AcScope s = {(uint8_t)kind, a, b};
    return s;
}

int ac_scope_eq(AcScope x, AcScope y) { return x.kind == y.kind && x.a == y.a && x.b == y.b; }

/* registry */

static AcObj *rec_at(const AcSlab *s, int i) { return (AcObj *)((char *)*s->items + (size_t)i * s->stride); }

void *ac_obj(const AcSlab *s, long long oid, int create) {
    if (s->stride < sizeof(AcObj)) return NULL; /* a record smaller than its AcObj head would be overrun */
    for (int i = 0; i < *s->n; i++)
        if (rec_at(s, i)->oid == oid) return rec_at(s, i);
    if (!create) return NULL;
    if (*s->n == *s->cap) {
        int cap = *s->cap ? *s->cap * 2 : 64;
        void *items = realloc(*s->items, s->stride * (size_t)cap);
        if (!items) return NULL;
        *s->items = items;
        *s->cap = cap;
    }
    AcObj *o = rec_at(s, (*s->n)++);
    memset(o, 0, s->stride);
    o->oid = oid;
    o->productivity = -1;
    o->fresh = 1;
    return o;
}

void ac_obj_begin(const AcSlab *s) {
    if (s->stride < sizeof(AcObj)) return;
    for (int i = 0; i < *s->n; i++) rec_at(s, i)->seen = 0;
}

int ac_obj_prune(const AcSlab *s, int (*keep)(const void *rec)) {
    if (s->stride < sizeof(AcObj)) return 0;
    int k = 0;
    for (int i = 0; i < *s->n; i++) {
        AcObj *o = rec_at(s, i);
        if (!o->seen || (keep && !keep(o))) continue;
        if (k != i) memcpy(rec_at(s, k), o, s->stride);
        k++;
    }
    int went = k != *s->n;
    *s->n = k;
    return went;
}

int ac_obj_active(const AcObj *o) { return !o->off_by_others && !o->off_by_us; }

/* accounts */

AcAccount *ac_account(AcBook *b, uint32_t owner, int create) {
    for (int i = 0; i < b->nacc; i++)
        if (b->acc[i].owner == owner) return &b->acc[i];
    if (!create || b->nacc >= AC_MAX_OWNERS) return NULL;
    AcAccount *c = &b->acc[b->nacc++];
    memset(c, 0, sizeof(*c));
    c->owner = owner;
    c->factor = 100;
    c->short_since = -1;
    return c;
}

void ac_book_zero_sums(AcBook *b) {
    for (int i = 0; i < b->nacc; i++) b->acc[i].produced = b->acc[i].consumed = b->acc[i].sent = b->acc[i].received = 0;
}

double ac_net(const AcAccount *c) { return c->produced + c->received - c->sent; }

double ac_fill(double net, double consumed) { return net > 0 && net > consumed ? (net - consumed) * 100 / net : 0; }

int ac_warned(const AcAccount *c, int warning_pct) { return c->consumed > 0 && ac_net(c) * 100 < c->consumed * warning_pct; }

void ac_link_step(AcBook *from, int link, AcBook *to) {
    const AcLink *k = &from->link[link];
    AcAccount *f = ac_account(from, k->owner, 0), *t = ac_account(to, k->owner, 1);
    double amount = 0;
    if (f && t && k->percent > 0) {
        double surplus = floor(f->produced + f->received - f->sent - f->consumed); /* whole units */
        if (surplus > 0) amount = floor(surplus * (k->percent > 100 ? 100 : k->percent) / 100.0);
    }
    if (f) f->sent += amount;
    if (t) t->received += amount - from->moved[link];
    from->moved[link] = amount;
}

void ac_link_receive(AcBook *to, int to_id, const AcBook *from) {
    for (int i = 0; i < from->nlink; i++) {
        AcAccount *t = from->link[i].to == to_id && from != to ? ac_account(to, from->link[i].owner, 1) : NULL;
        if (t) t->received += from->moved[i];
    }
}

int ac_link_set(AcBook *b, uint32_t owner, int to, int percent) {
    for (int i = 0; i < b->nlink; i++)
        if (b->link[i].owner == owner && b->link[i].to == to) {
            if (percent <= 0) {
                b->link[i] = b->link[--b->nlink];
                b->moved[i] = b->moved[b->nlink];
            } else {
                b->link[i].percent = percent > 100 ? 100 : percent;
            }
            return 1;
        }
    if (percent <= 0 || b->nlink >= AC_MAX_LINKS) return 0;
    b->link[b->nlink].owner = owner;
    b->link[b->nlink].to = to;
    b->link[b->nlink].percent = percent > 100 ? 100 : percent;
    b->moved[b->nlink] = 0;
    b->nlink++;
    return 1;
}

/* supply by balance */

double ac_supply_pct(double net, double demand) { return demand > 0 ? net * 100 / demand : 100; }

int ac_shortage_factor(double net, double demand, const AcShortage *s) {
    if (demand <= 0) return 100;
    double supply = net * 100 / demand;
    if (supply >= s->full_at) return 100;
    int span = s->full_at - s->floor_at;
    int t = 100;
    if (span) {
        double q = (supply - s->floor_at) * 100 / span;
        t = q < 0 ? 0 : q > 100 ? 100 : (int)q;
    }
    return s->low + (s->high - s->low) * t / 100;
}

int ac_account_turn(AcAccount *c, int factor, long long now_ms, int cooldown_ms) {
    if (factor < 100) {
        if (c->short_since < 0) c->short_since = now_ms;
        if (now_ms - c->short_since < cooldown_ms) factor = 100;
    } else {
        c->short_since = -1;
    }
    int changed = factor != c->factor;
    c->factor = factor;
    return changed;
}

int ac_band(double pct, const int *edges, int n) {
    int i = 0;
    while (i < n && pct >= edges[i]) i++;
    return i;
}

/* supply by range */

int ac_range_index(double v, const int (*ranges)[2], int n) {
    if (n <= 0 || !ranges) return 0; /* no states: the first, never ranges[-1] */
    if (v > ranges[0][1]) return 0;
    if (v < ranges[n - 1][0]) return n - 1;
    for (int s = 0; s < n; s++)
        if (ranges[s][0] <= v && v <= ranges[s][1]) return s;
    return n / 2;
}

int ac_range_has(double v, int lo, int hi) { return lo <= v && v <= hi; }

double ac_normalized(double v, double lo, double hi) {
    if (hi == lo) return 0;
    double e = v < lo ? lo : v > hi ? hi : v;
    return (e - lo) * 200 / (hi - lo) - 100;
}

double ac_aggregate(long long sum, int count, int lo, int hi, double span_factor, int cap) {
    if (count <= 0) return 0;
    double l = (double)lo * count * span_factor, h = (double)hi * count * span_factor;
    double s = (double)(sum > cap ? cap : sum < -cap ? -cap : sum);
    if (h <= l) return 0;
    return ac_normalized(s, l, h);
}

/* supply by sum */

double ac_sum(const double *buckets, int n) {
    double total = 0;
    for (int i = 0; i < n; i++) total += buckets[i];
    return total;
}

int ac_floor_clamp(double v, int lo, int hi) {
    double f = floor(v);
    return f < lo ? lo : f > hi ? hi : (int)f;
}

/* island modifiers */

static int mod_live(const AcMod *m, long long now_ms) { return !m->until_ms || m->until_ms > now_ms; }

int ac_mod_post(AcMods *l, uint32_t source, int bucket, double flat, double pct, long long until_ms) {
    if (l->n >= AC_MAX_MODS) return 0;
    AcMod m = {source, bucket, flat, pct, until_ms};
    l->m[l->n++] = m;
    return 1;
}

static int mod_drop(AcMods *l, int (*gone)(const AcMod *, long long), long long arg) {
    int k = 0;
    for (int i = 0; i < l->n; i++)
        if (!gone(&l->m[i], arg)) l->m[k++] = l->m[i];
    int went = l->n - k;
    l->n = k;
    return went;
}

static int mod_is_source(const AcMod *m, long long source) { return m->source == (uint32_t)source; }
static int mod_ended(const AcMod *m, long long now_ms) { return !mod_live(m, now_ms); }

int ac_mod_withdraw(AcMods *l, uint32_t source) { return mod_drop(l, mod_is_source, source); }
int ac_mod_expire(AcMods *l, long long now_ms) { return mod_drop(l, mod_ended, now_ms); }

void ac_mod_apply(const AcMods *l, double *buckets, int n, long long now_ms) {
    for (int b = 0; b < n; b++) {
        double flat = 0, pct = 0;
        int any = 0;
        for (int i = 0; i < l->n; i++)
            if (l->m[i].bucket == b && mod_live(&l->m[i], now_ms)) {
                flat += l->m[i].flat;
                pct += l->m[i].pct;
                any = 1;
            }
        if (!any) continue;
        double v = buckets[b] + flat;
        buckets[b] = v + v * pct / 100.0;
    }
}

/* curves */

double ac_curve(const AcPoint *p, int n, double x) {
    if (n <= 0) return 100;
    if (x <= p[0].x) return p[0].y;
    for (int i = 0; i + 1 < n; i++)
        if (x <= p[i + 1].x)
            return p[i + 1].x == p[i].x ? p[i].y : p[i].y + (p[i + 1].y - p[i].y) * (x - p[i].x) / (p[i + 1].x - p[i].x);
    return p[n - 1].y;
}

double ac_approach(double now, double target, double step) {
    if (now < target) return now + step > target ? target : now + step;
    return now - step < target ? target : now - step;
}

static double lens(double r1, double r2, double d) {
    const double pi = 3.14159265358979323846;
    if (r2 <= 0 || d >= r1 + r2) return 0;
    if (d <= fabs(r1 - r2)) {
        double m = r1 < r2 ? r1 : r2;
        return pi * m * m;
    }
    double a1 = hlib_acos((d * d + r1 * r1 - r2 * r2) / (2 * d * r1));
    double a2 = hlib_acos((d * d + r2 * r2 - r1 * r1) / (2 * d * r2));
    return r1 * r1 * a1 + r2 * r2 * a2 - 0.5 * sqrt((-d + r1 + r2) * (d + r1 - r2) * (d - r1 + r2) * (d + r1 + r2));
}

int ac_overlap(float radius, const float *radii, const float *dist, int n, int floor_pct) {
    const double pi = 3.14159265358979323846;
    if (radius <= 0) return 100;
    double own = pi * radius * radius, keep = 1.0;
    for (int i = 0; i < n; i++) keep *= 1 - lens(radius, radii[i], dist[i]) / own;
    int v = (int)(keep * 100);
    return v < floor_pct ? floor_pct : v > 100 ? 100 : v;
}

/* composer */

void ac_compose_init(AcCompose *c) {
    c->pct = 100;
    c->inputs = 0;
}

void ac_compose_base(AcCompose *c, double pct) {
    c->pct = pct;
    c->inputs++;
}

void ac_compose_mul(AcCompose *c, double pct) {
    c->pct = c->pct * pct / 100.0;
    c->inputs++;
}

int ac_step(double pct, int unit, int lo, int hi) {
    if (unit <= 0) return 0; /* no unit, no step: never a division by zero cast to int */
    double q = (pct - 100) / unit;
    if (!(q == q)) return 0; /* not a number */
    double delta = floor(fabs(q) + 0.5) * unit; /* in double: clamped before it becomes an int */
    if (q < 0) delta = -delta;
    return delta < lo ? lo : delta > hi ? hi : (int)delta;
}
