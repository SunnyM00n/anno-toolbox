#include "pauseclaim_logic.h"

static int find(const PcTable *t, long long oid, int bit) {
    for (int i = 0; i < t->n; i++)
        if (t->e[i].oid == oid && t->e[i].bit == bit) return i;
    return -1;
}

int pc_claim(PcTable *t, long long oid, int bit, int owner, int on) {
    int i = find(t, oid, bit);
    if (i < 0) {
        if (!on) return PC_UNCHANGED;
        if (t->n >= PC_MAX) return PC_FULL;
        i = t->n++;
        t->e[i].oid = oid, t->e[i].bit = (uint8_t)bit, t->e[i].mask = 0;
    }
    uint8_t was = t->e[i].mask;
    t->e[i].mask = on ? (uint8_t)(was | owner) : (uint8_t)(was & ~owner);
    int changed = t->e[i].mask != was;
    if (!t->e[i].mask) t->e[i] = t->e[--t->n];
    return changed ? PC_CHANGED : PC_UNCHANGED;
}

int pc_mask(const PcTable *t, long long oid, int bit) {
    int i = find(t, oid, bit);
    return i < 0 ? 0 : t->e[i].mask;
}

void pc_reset(PcTable *t) { t->n = 0; }

int pc_orphan_wait_ms(int period_ms) {
    int two = period_ms > 0 ? 2 * period_ms : 0;
    return two > PC_ORPHAN_MIN_MS ? two : PC_ORPHAN_MIN_MS;
}

int pc_view_action(long long *orphan, long long now, int wait_ms, int bit_set, int claims, int owner, int fresh,
                   int held_by_owner) {
    if (held_by_owner && !(claims & owner)) {
        *orphan = 0;
        return PC_VIEW_REASSERT;
    }
    if (!bit_set || claims) {
        *orphan = 0;
        return PC_VIEW_NONE;
    }
    if (!*orphan && fresh) *orphan = now > 0 ? now : 1;
    if (*orphan && now - *orphan >= wait_ms) {
        *orphan = 0;
        return PC_VIEW_RELEASE;
    }
    return PC_VIEW_NONE;
}

int pc_write_for(int r, int mask) { return r == PC_FULL ? PC_WRITE_NONE : mask ? PC_WRITE_ON : PC_WRITE_OFF; }

int pc_judged_here(long long oid, int current) { return current >= 0 && PC_SLOT(oid) == current; }

int pc_pending_add(PcPending *p, long long oid, int bit) {
    for (int i = 0; i < p->n; i++)
        if (p->oid[i] == oid && p->bit[i] == bit) return 0;
    if (p->n >= PC_MAX) return 0;
    p->oid[p->n] = oid, p->bit[p->n] = (uint8_t)bit, p->n++;
    return 1;
}

int pc_pending_drop_slot(PcPending *p, int slot) {
    int dropped = 0;
    for (int i = 0; i < p->n;) {
        if (PC_SLOT(p->oid[i]) == slot) {
            p->n--;
            p->oid[i] = p->oid[p->n], p->bit[i] = p->bit[p->n];
            dropped++;
        } else {
            i++;
        }
    }
    return dropped;
}

void pc_pending_areas(const PcPending *p, int area_of[64]) {
    for (int i = 0; i < 64; i++) area_of[i] = 0;
    for (int i = 0; i < p->n; i++) area_of[PC_SLOT(p->oid[i])] = (int)((p->oid[i] >> PC_SLOT_SHIFT) & 0xffff);
}

int pc_drop_slot(PcTable *t, int slot) {
    int dropped = 0;
    for (int i = 0; i < t->n;) {
        if (PC_SLOT(t->e[i].oid) == slot) {
            t->e[i] = t->e[--t->n];
            dropped++;
        } else {
            i++;
        }
    }
    return dropped;
}

int pc_release_owner(PcTable *t, int owner, PcApply apply, void *ctx) {
    int n = 0;
    for (int i = 0; i < t->n;) {
        PcEntry e = t->e[i];
        if (!(e.mask & owner)) {
            i++;
            continue;
        }
        n++;
        e.mask = (uint8_t)(e.mask & ~owner);
        if (apply) apply(e.oid, e.bit, e.mask, ctx);
        if (e.mask) t->e[i++] = e;
        else t->e[i] = t->e[--t->n];
    }
    return n;
}

int pc_prune(PcTable *t, int (*gone)(long long oid)) {
    int dropped = 0;
    for (int i = 0; i < t->n;) {
        if (gone(t->e[i].oid)) {
            t->e[i] = t->e[--t->n];
            dropped++;
        } else {
            i++;
        }
    }
    return dropped;
}
