/* The log of a session key's moves between slots, so a move is told once per pair of slots (session.c): a ring of
   HLIB_MOVELOG_N pairs with its own write cursor, so the oldest pair goes first and a full ring never rewrites slot 0
   only. Pure; framework_test.c covers it. */
#ifndef HLIB_MOVELOG_LOGIC_H
#define HLIB_MOVELOG_LOGIC_H

#define HLIB_MOVELOG_N 16

typedef struct {
    struct {
        void *key;
        int a, b;
    } m[HLIB_MOVELOG_N];
    int n;    /* pairs held, at most HLIB_MOVELOG_N */
    int next; /* the slot the next new pair goes into */
} HlibMoveLog;

/* 1 the first time a key moves between this pair of slots (either direction), 0 after */
static __inline int hlib_movelog_new(HlibMoveLog *log, void *key, int a, int b) {
    for (int i = 0; i < log->n; i++)
        if (log->m[i].key == key && ((log->m[i].a == a && log->m[i].b == b) || (log->m[i].a == b && log->m[i].b == a))) return 0;
    log->m[log->next].key = key;
    log->m[log->next].a = a;
    log->m[log->next].b = b;
    log->next = (log->next + 1) % HLIB_MOVELOG_N;
    if (log->n < HLIB_MOVELOG_N) log->n++;
    return 1;
}

#endif
