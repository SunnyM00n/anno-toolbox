/* The save chunks' owners and the raw keep: a chunk whose module is not active is never read or written by the
   module, its block is kept as the save held it and written back byte for byte. The routes, the store of kept blocks
   and a load's and a save's pass over the chunks, over the core's operations. No engine call; persist_test.c covers
   it. The engine side is persist.c (switch `lifecycle`). */
#ifndef HLIB_PERSIST_LOGIC_H
#define HLIB_PERSIST_LOGIC_H

#include <stddef.h>
#include <stdint.h>

#define PSL_NAME_CAP 64                  /* a chunk's name, as persist.c's block names cut it */
/* the name of a chunk's block in a save: the branch's save prefix and the chunk, 62 characters at most */
#define PSL_BLOCK_CAP 72
void psl_block_name(char *out, const char *prefix, const char *chunk);
#define PSL_KEEP_MAX_BYTES (64u << 20)   /* [I] all kept blocks together; a block past it is dropped, as today */
#define PSL_OWNERS 2                     /* owner modules of one chunk (HlibChunkOwner's, hlib.h) */
#define PSL_NO_MODULE (-2)               /* an owner key no module of this build has: never active */

/* One chunk a pass handles: a registered one (its module's install ran) or one the edition's owner table names whose
   module never installed. modules: the owners' registry indexes, -1 the framework's, PSL_NO_MODULE unused or unknown. */
typedef struct {
    const char *chunk;
    int modules[PSL_OWNERS];
    int registered;
} PslChunk;

/* How a pass treats one chunk: the module's own load or save; the block kept raw or written back; none. */
enum { PSL_ROUTE_MODULE = 0, PSL_ROUTE_KEEP, PSL_ROUTE_NONE };
/* With the switch off every registered chunk is the module's and an unregistered one has no reader, as before. On: a
   registered chunk is its module's while that module is active, else kept; an unregistered one is kept while none of
   its owners is active, else it has no reader (an active module that did not register it, as before). */
int psl_route(int enabled, int registered, int any_owner_open);

/* 1 when a chunk must load as absent (its module keeps its defaults): a guard is needed for this load (a mode that refuses
   saves of another kind) and has given no verdict on this load: the verdict is the load generation it was given for
   (0 none), so one load's verdict never covers the next, and none is given when its check is not running. */
int psl_load_unguarded(int guard_needed, int verdict_gen, int load_gen);
/* The same for a save: the meta part is written after the chunks, so a save needs no verdict of its own, only the check
   running (hook installed and not dead). A new game's first save is guarded the same as any other. */
int psl_save_unguarded(int guard_needed, int check_running);
/* Whether the UI shows its notice: from the moment the check is down (needed, not running: it stays down until a restart),
   and once a save or load lost the library's data (tripped). */
int psl_guard_notice(int guard_needed, int check_running, int tripped);

/* A game-wide chunk's choice among the sessions' blocks of one load. Every session of a save carries the block; the load
   hands each session's call here: the call that is the first of this load generation takes its block (found or not; stamp
   -1 for none) and is told so (*first: a module resets its state on that call when it has no block), a later call takes its
   block only when it is newer than the best so far; an absent block is never newer. */
typedef struct {
    long long best; /* the newest stamp delivered in this load */
    long gen;       /* the load generation it belongs to, 0 none */
} PslGlobal;
int psl_global_take(PslGlobal *g, long gen, long long stamp, int *first);

/* The load generation of a savegame's load: the generation the save marker's read began (save_gen), while it is still the
   current one (load_gen); 0 after any game's end moved load_gen on (a new game, a session loaded at run time). */
long psl_savegame_gen(long load_gen, long save_gen);

/* The kept blocks: one per chunk and session, each a copy of the attribute the save held (its size and bytes). */
typedef struct {
    char chunk[PSL_NAME_CAP];
    const void *session;
    unsigned char *bytes;
    uint32_t size;
} PslKept;
typedef struct {
    PslKept *rows;
    int count, cap;
    size_t total_bytes;
} PslStore;

/* 1 kept (an older copy of that chunk and session replaced), 0 refused (no memory, or over PSL_KEEP_MAX_BYTES). */
int psl_keep(PslStore *s, const char *chunk, const void *session, const unsigned char *bytes, uint32_t size);
const PslKept *psl_kept(const PslStore *s, const char *chunk, const void *session); /* 0 none */
int psl_forget_session(PslStore *s, const void *session); /* the session is over: its blocks go; how many */
void psl_clear(PslStore *s);                               /* a new game: every block goes, the store's memory too */

/* The core's side of a pass. is_open: the module's gate (persist.c maps PSL_NO_MODULE to 0). find: the attribute a
   save being read holds under the chunk's block name, 0 none. write: the attribute put into a save being written.
   module_load / module_save: the chunk's own callback, as before, guarded by the core. lock / unlock (0 for none):
   the store's lock, exclusive for a change, shared for a write-back. */
typedef struct {
    void *ctx;
    int (*is_open)(void *ctx, int module);
    int (*find)(void *ctx, const char *chunk, const unsigned char **bytes, uint32_t *size);
    int (*write)(void *ctx, const char *chunk, const unsigned char *bytes, uint32_t size);
    void (*module_load)(void *ctx, int index);
    void (*module_save)(void *ctx, int index);
    void (*lock)(void *ctx, int exclusive);
    void (*unlock)(void *ctx, int exclusive);
} PslOps;

/* What a pass did, for the log: the module's own calls, the blocks kept or written back, the refused ones and the
   first chunk kept or written back. */
typedef struct {
    int module_calls, kept, written, refused;
    size_t bytes;
    const char *first;
} PslCounts;

/* A save being read, for one session: each chunk by its route; a registered chunk whose module is not active after
   its own load (it faulted there, a block too new) is kept as well, so the next save writes it back unchanged. */
void psl_load_pass(PslStore *s, const PslOps *ops, const PslChunk *chunks, int n, const void *session, PslCounts *out);
/* A save being written, for one session: a kept chunk's block written back as it was read, nothing for one without. */
void psl_save_pass(PslStore *s, const PslOps *ops, const PslChunk *chunks, int n, const void *session, PslCounts *out);

#endif
