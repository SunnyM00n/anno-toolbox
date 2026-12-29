/* Which upkeep pools of an island area were empty in a step (poolwatch_logic.c; poolwatch_test.c). The engine updates every
   Maintenance pool on every area step, empty or not, and an area has two of them: an area has no building of the library's
   interest only when both were seen empty in the same step. The key is the area object (the scope an area job runs in). */
#ifndef HLIB_POOLWATCH_LOGIC_H
#define HLIB_POOLWATCH_LOGIC_H

#define PW_AREAS 128
#define PW_POOLS 2          /* the two Maintenance pools of an area (the area updatable's two component pool managers) */
#define PW_FRESH_MS 3000LL  /* [T] a report older than this (or from a later game time) says nothing; the area step is a fraction of it */

typedef struct {
    const void *area;
    const void *pool[PW_POOLS];
    long long step[PW_POOLS]; /* the game time of the pool's last report */
    unsigned char empty[PW_POOLS];
    int n; /* pools known */
} PWArea;

typedef struct {
    PWArea a[PW_AREAS];
    int n;
    int wanted; /* someone asked (pw_want): until then pw_report keeps nothing, so a pass nobody asks about costs nothing */
} PoolWatch;

void pw_reset(PoolWatch *w);
void pw_want(PoolWatch *w); /* the first question: reports are kept from now on (the answer is known one window later) */
/* a pool's update was called in the area's job: empty (no building in its list) or not, at game time step_ms */
void pw_report(PoolWatch *w, const void *area, const void *pool, long long step_ms, int empty);
/* 1: both pools of the area were seen empty in the same step, a fresh one; 0: a fresh report of a pool with buildings;
   -1: not known (a pool not seen yet, the two reports of different steps, or stale) */
int pw_empty(const PoolWatch *w, const void *area, long long now_ms);
int pw_known(const PoolWatch *w, const void *area); /* how many of the area's pools were reported (2 once both calls arrive) */

#endif
