/* The live target check's counting, pure parts: the stub that counts a call and goes on, the verdict on a placed
   jump, and the layer report as JSON. layer.c places the stubs (only with target_check=live) and gathers the rows;
   layercount_test.c covers these. */
#ifndef HLIB_LAYERCOUNT_LOGIC_H
#define HLIB_LAYERCOUNT_LOGIC_H

#include <stddef.h>
#include <stdint.h>

#define LCNT_MAX_ROWS 192  /* the layer registry's size */
#define LCNT_STUB_BYTES 32 /* one stub: lock inc qword [rip+rel32]; jmp [rip+0]; dq target (22 bytes, padded) */

/* Writes the stub into out[LCNT_STUB_BYTES]. 1 done; 0 when the counter is not within a signed 32-bit offset of the
   stub's end (the caller keeps stubs and counters in one allocation, so it always is). */
int lcnt_stub(unsigned char *out, const void *counter, const void *target);

/* the verdict on a site that should hold our absolute jump (`jmp [rip+0]` and the qword) */
enum { LCNT_OURS, LCNT_TAKEN, LCNT_CHANGED, LCNT_UNCHECKED, LCNT_UNREADABLE };
/* site: the bytes read at the site (n of them); LCNT_TAKEN with the landing of another jump, LCNT_CHANGED otherwise */
int lcnt_judge_jump(const unsigned char *site, size_t n, const void *expected, uint64_t *landing);
const char *lcnt_state_name(int state);

/* one placed layer, patch or slot as the registry holds it */
typedef struct {
    const char *owner, *target, *how, *kind;
    int state;
    uint64_t landing; /* LCNT_TAKEN: where the site goes now */
    int is_counted;   /* the entry has a counting stub */
    int is_first;     /* it placed its target's site: its forwarded count is what reaches the original */
    uint64_t entered, forwarded;
} LcntRow;

/* layer.c: every row of the registry; returns how many were written (at most cap) */
int hlib_layers_snapshot(LcntRow *out, int cap);
/* layer.c: the cumulative hlib_hit counts by target id; returns how many ids were written */
int hlib_hits_read(uint64_t *out, int cap);

typedef struct {
    const char *game, *milestone;
    uint32_t pid;
    uint32_t ms; /* since the library loaded */
} LcntHeader;

/* the cumulative counters: hlib_hit by target and the dispatch points' runs, each named by its index */
typedef struct {
    const uint64_t *hits;
    const char *const *hit_names;
    int hit_count;
    const uint64_t *points;
    const char *const *point_names;
    int point_count;
} LcntCounts;

/* The report as JSON text in a buffer that malloc made (the caller frees it); NULL when memory ran out. The counters go in
   as the objects "hits" and "points", the ones with a count only. */
char *lcnt_report(const LcntHeader *h, const LcntRow *rows, int count, const LcntCounts *counts, size_t *len);
/* the allocator the report grows with (realloc by default): a seam for the host test of an allocation that fails */
void lcnt_set_realloc(void *(*fn)(void *, size_t));

#endif
