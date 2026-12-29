/* The pause arbiter's table (engine_object.c hlib_pause_claim): the pause reason of a building is shared by modules (the
   energy shortage, the influence range, a sawmill waiting for trees). Each holds its own claim per building and bit; the
   engine's bit is set while any claim holds and cleared only when none does, so one module's clear never ends another's
   pause. The table is not saved: it is emptied at a load and at a game's end, a session's ids go with it, and every
   claimant asserts its claims again on each pass. Pure; the engine side takes the lock and sets the bit. */
#ifndef HLIB_PAUSECLAIM_LOGIC_H
#define HLIB_PAUSECLAIM_LOGIC_H

#include <stdint.h>

#define PC_MAX 2048
#define PC_SLOT_SHIFT 32 /* an object id holds its area id in bits 32..47 (T_OID_AREA_SHIFT) */
#define PC_SLOT_MASK 0x3f /* the area id's low six bits name the session slot (T_AREA_SESSION_MASK) */
#define PC_SLOT(oid) ((int)(((oid) >> PC_SLOT_SHIFT) & PC_SLOT_MASK))
enum { PC_ENERGY = 1, PC_INFLUENCE = 2, PC_TREES = 4 }; /* the claimants: one bit each */
enum { PC_UNCHANGED, PC_CHANGED, PC_FULL };             /* pc_claim: the owner's claim changed / was already so / no room */

typedef struct {
    long long oid;
    uint8_t bit, mask;
} PcEntry;

typedef struct {
    PcEntry e[PC_MAX];
    int n;
} PcTable;

/* The energy shortage's pause reason out of its ini value: 0..11 as given, anything else the engine's own 11. */
static inline int pc_energy_bit(int configured) { return configured < 0 || configured > 11 ? 11 : configured; }

/* Sets or drops ``owner``'s claim on (oid, bit). PC_FULL only when a new claim finds the table full (nothing was recorded). */
int pc_claim(PcTable *t, long long oid, int bit, int owner, int on);
int pc_mask(const PcTable *t, long long oid, int bit); /* every owner's claim, 0 none */
/* Drops the entries ``gone`` says no longer have a building; returns how many. */
int pc_prune(PcTable *t, int (*gone)(long long oid));
/* What a claimant's pass does about a building's bit: nothing; release a bit a save brought back that nobody claims on a
   building's first sight (never adopted as the claimant's own); or claim again what the claimant's own state says it holds. */
enum { PC_VIEW_NONE, PC_VIEW_RELEASE, PC_VIEW_REASSERT };
/* A bit nobody claims is marked on a building's first sight (``orphan``: the game time of the mark, 0 none) and released
   only when it is still unclaimed pc_orphan_wait_ms later: the claimants have had their turns by then. A claim or a clear
   bit ends it. */
#define PC_ORPHAN_MIN_MS 2000
int pc_orphan_wait_ms(int period_ms); /* at least PC_ORPHAN_MIN_MS and two of the pass's periods: never under an influence turn */
int pc_view_action(long long *orphan, long long now, int wait_ms, int bit_set, int claims, int owner, int fresh,
                   int held_by_owner);
/* The engine's bit after a pc_claim answered ``r`` with ``mask`` left: a full table writes nothing (never the old direct set). */
enum { PC_WRITE_NONE, PC_WRITE_OFF, PC_WRITE_ON };
int pc_write_for(int r, int mask);
/* 1 when the claim of ``oid`` can be judged by the session of slot ``current`` (only its own objects are found from there) */
int pc_judged_here(long long oid, int current);
/* Writes waiting for the simulation thread: (oid, bit) pairs whose engine bit is set again from the table's mask there. */
typedef struct {
    long long oid[PC_MAX];
    uint8_t bit[PC_MAX];
    int n;
} PcPending;
int pc_pending_add(PcPending *p, long long oid, int bit); /* 1 added, 0 already there or full */
int pc_pending_drop_slot(PcPending *p, int slot); /* a session's end: its waiting writes go with its claims; how many */
void pc_pending_areas(const PcPending *p, int area_of[64]); /* the area id of one object per session slot, 0 none */
void pc_reset(PcTable *t);                /* every claim gone (a load, a game's end) */
int pc_drop_slot(PcTable *t, int slot);   /* the claims of the objects of a session slot; returns how many */
/* Drops ``owner``'s claim everywhere; apply(oid, bit, mask left, ctx) runs for each entry it was in. Returns how many. */
typedef void (*PcApply)(long long oid, int bit, int mask, void *ctx);
int pc_release_owner(PcTable *t, int owner, PcApply apply, void *ctx);

#endif
