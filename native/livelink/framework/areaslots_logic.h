/* Per-area slots for a module's upkeep work. Each upkeep call writes only its own area's slot, once a game second,
   into the older of two payloads stamped with the game second; the game step combines the newest payloads of
   finished seconds (not older than ASL_MAX_AGE) in ascending area id, so a write beside the step never counts.
   Payloads live in the module's array of 2 x ASL_MAX (asl_payload). A slot lapses after ASL_STALE steps or with its
   session; a full table keeps the lowest area ids, the same on every peer. */
#ifndef AREASLOTS_LOGIC_H
#define AREASLOTS_LOGIC_H

#define ASL_MAX 128       /* island areas of a game at once (the session mask times the islands of a map) */
#define ASL_STALE 100     /* game steps (100 ms each) without a write after which a slot is dropped */
#define ASL_PERIOD_MS 1000 /* a slot is written once per game second */
#define ASL_MAX_AGE 2     /* seconds: an older payload no longer counts (its buildings may be gone) */
#define ASL_CALL_AREAS 8  /* the areas one upkeep call may hold */

typedef struct {
    void *key;        /* the session key of the write, for the session's end */
    long long sec[2]; /* the game second each payload was written in, -1 none or being written */
    int area;         /* the area id the slot belongs to */
    unsigned gen;     /* the table's generation at the last write */
    int used;
    int reserved; /* keeps the struct's size a multiple of its alignment */
} ASlot;

typedef struct {
    ASlot s[ASL_MAX];
    unsigned gen;
} ASlots;

/* 1 when the area id is a real island area of session sid (area > 0 and its session bits are sid): the test every upkeep
   callback makes on a component's object before it works for the session */
int asl_in_session(int area, int sid);

#define asl_payload(slot, buffer) ((slot) * 2 + (buffer))
long long asl_second(long long ms); /* the game second of a game time, -1 when the time is not readable */

/* the slot of the area, claimed when it has none, its write time taken; -1 when the table is full of lower area ids
   (a lower newcomer takes the highest area id's slot, whose payloads are cleared) */
int asl_slot(ASlots *t, int area, void *key);
/* 1 when the slot has no payload of this game second yet (written once per second); 0 for a time not readable */
int asl_due(const ASlots *t, int at, long long now);
/* the payload (0 or 1) to fill: the older one, marked as being written; asl_end stamps it with the game second */
int asl_begin(ASlots *t, int at);
void asl_end(ASlots *t, int at, int buffer, long long second);
/* the payload indexes (asl_payload) a combine at `second` reads, one per slot, in ascending area id; how many */
int asl_readable(const ASlots *t, long long second, int *out, int max);
/* the live slots' indexes in ascending area id; how many, at most max */
int asl_order(const ASlots *t, int *out, int max);
/* one game step: the generation moves on and a slot nobody wrote for ASL_STALE steps is dropped; how many were dropped */
int asl_step(ASlots *t);
/* the session is over: its slots go; how many */
int asl_drop_key(ASlots *t, void *key);
void asl_clear(ASlots *t);

/* the distinct area ids of an upkeep call's n components (area_of(ctx, i), < 0 for none), at most max; *cut is not 0
   when the call held more distinct areas than fit (they are left out) */
int asl_areas_of(int n, int (*area_of)(const void *ctx, int i), const void *ctx, int *out, int max, int *cut);

#endif
