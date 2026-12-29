/* The module lifecycle's pure parts: the states and which transitions are allowed, the per-call gate, the line of
   what a module owns, the start order from the hard and soft dependencies, the plan of a branch switch between two
   module sets, and the steps a record's module goes through (attach, load, start, stop, drop) over the core's
   operations, and which script tables a state gets late. No engine call; lifecycle_test.c covers it. The engine side
   is lifecycle.c and luaapi.c (behind the switch `lifecycle`). */
#ifndef HLIB_LIFECYCLE_LOGIC_H
#define HLIB_LIFECYCLE_LOGIC_H

enum { MLC_REGISTERED = 0, MLC_CONFIGURED, MLC_ACTIVE, MLC_SUSPENDED, MLC_STOPPED, MLC_FAULTED, MLC_STATE_COUNT };

const char *mlc_state_name(int state); /* "registered" ... "faulted", "?" for another value */
int mlc_transition_ok(int from, int to); /* 1 when the lifecycle allows from -> to */

/* The per-call gate: 1 when the work of that module may run. Always 1 with the switch off (enabled 0), so the game
   behaves as before; 1 for no module (-1, the framework's own) and an index outside the registry (count modules);
   otherwise only for an active module. */
int mlc_gate_open(int enabled, int module, int count, int state);
/* The lock's gate (hlib_locked): as mlc_gate_open, but a faulted module's other locks stay open, since a layer may
   call its original inside the locked work; the lock that faulted closes itself (dead). */
int mlc_lock_open(int enabled, int module, int count, int state);
/* What a module's move to ``to`` does to the pause arbiter's owner it names (HlibModule.pause_owner; 0 none): release its
   claims when it stops or faults, let it claim again when it is active and no module that names the same owner is stopped
   or faulted (``owners`` and ``states`` hold every module's owner and state, the move already made). */
enum { MLC_OWNER_NONE, MLC_OWNER_RELEASE, MLC_OWNER_UP };
int mlc_owner_follow(int owner, int to, const int *owners, const int *states, int count);

/* The branch check of a module (HlibModule.branch): 1 when the module may be installed in a start of start_branch. A
   module that names no branch, or "anno2070", is a base-branch module and installs as it always did; any other branch's module
   installs only in a start of that branch (compared exactly, case-sensitive). */
int mlc_branch_allows(const char *module_branch, const char *start_branch);

/* What a module registered at its install, by the registrations' owners: one count per kind. */
enum { MLC_OWN_SUBSCRIPTIONS, MLC_OWN_EVENTS, MLC_OWN_ISLANDS, MLC_OWN_SCENES, MLC_OWN_BRUSH, MLC_OWN_CHUNKS, MLC_OWN_COUNT };
/* "6 subscriptions, 1 island listener, the brush" ("nothing" when every count is 0) into out; its length. */
int mlc_owned_text(const int *counts, char *out, int cap);

#define MLC_MAX 160 /* modules a plan or an order handles; the registry holds 160 (MAX_MODULES) */

/* One module as the order sees it: its key and its dependencies by key, each list ending in 0 (or 0 for none).
   needs (the design's requires): started before it, stopped after it, a circle refused; uses: honoured where it forms
   no circle, a key that names no node ignored. */
typedef struct {
    const char *name;
    const char *const *needs;
    const char *const *uses;
} MlcNode;

enum { MLC_ORDER_CIRCLE = -1, MLC_ORDER_UNKNOWN = -2, MLC_ORDER_TOO_MANY = -3 };
/* The start order: out receives the node indexes (n of them). The count, or MLC_ORDER_CIRCLE with *bad a node in a
   needs circle, MLC_ORDER_UNKNOWN with *bad the node that needs an unknown key, MLC_ORDER_TOO_MANY. Ties follow
   the registration order, so every peer of one build computes the same order. */
int mlc_start_order(const MlcNode *nodes, int n, int *out, int *bad);

/* The bring-up's order: with the switch off (enabled 0) the registration order, as before; on, the start order of
   the nodes that can be placed, then the refused ones in registration order, refused[i] saying why
   (MLC_REFUSED_UNKNOWN: it needs a key no node has; MLC_REFUSED_CIRCLE: it hangs in a needs circle or needs a
   refused one). Always n entries in out (0 when n is out of range); the count placed is returned. */
enum { MLC_REFUSED_NONE = 0, MLC_REFUSED_UNKNOWN, MLC_REFUSED_CIRCLE };
int mlc_bring_up_order(int enabled, const MlcNode *nodes, int n, int *out, unsigned char *refused);

/* The nodes with first[i] set moved to the front of the first count entries of an order, each with the placed nodes it
   needs or uses (those come before it already): the relative order inside both parts stays, so every edge that held
   still holds. How many nodes moved. */
int mlc_hoist(const MlcNode *nodes, int n, int *order, int count, const unsigned char *first);

/* The soft edges an order cuts: a use whose module comes after its user (a circle of uses, cut at the first of its
   ready nodes in registration order). How many; the first cap go into out. */
typedef struct {
    int user, used; /* node indexes */
} MlcEdge;
int mlc_order_cuts(const MlcNode *nodes, int n, const int *order, int count, MlcEdge *out, int cap);

enum { MLC_STEP_STOP = 1, MLC_STEP_DROP, MLC_STEP_ATTACH, MLC_STEP_LOAD, MLC_STEP_START, MLC_STEP_SKIP };
typedef struct {
    int kind;   /* MLC_STEP_* */
    int module; /* the node index */
} MlcStep;

/* What a switch knows of each module (arrays of n, 1 / 0). */
typedef struct {
    const unsigned char *active;   /* runs in the branch being left */
    const unsigned char *wanted;   /* named by the target branch */
    const unsigned char *attached; /* its layers and subscriptions are in place in this start */
    const unsigned char *faulted;  /* off for the process after a fault */
    int late_attach;               /* 1: a module not attached may be attached at the title */
} MlcSwitchFacts;

/* The library's steps of a switch: every active module that has not faulted stopped in the reverse start order and
   dropped, then each wanted one attached where needed, loaded and started in the start order. A wanted module that
   is faulted, or whose needs is not wanted or skipped, is skipped (MLC_STEP_SKIP). The step count, or -1 with *why
   when the switch must take the restart instead (a circle, a full plan, an unattached module without late attach). */
int mlc_switch_plan(const MlcNode *nodes, int n, const MlcSwitchFacts *f, MlcStep *out, int cap, const char **why);

/* A cycle of one module inside the branch (a local profile's switch): root and every active module whose needs reach
   it stopped in the reverse start order and dropped, then loaded and started in the start order; the modules outside
   the set keep running. The step count; 0 when root is not active; -1 with *why when the order cannot be made or the
   table is too short. */
int mlc_cycle_plan(const MlcNode *nodes, int n, int root, const unsigned char *active, MlcStep *out, int cap,
                   const char **why);

/* A module's steps over what the core does for it. A step answers MLC_DONE, MLC_NOTHING (a load with nothing to run
   on) or MLC_FAULT (it faulted, guarded); a record without the step answers MLC_DONE. */
enum { MLC_FAULT = -1, MLC_NOTHING = 0, MLC_DONE = 1 };
typedef struct {
    void *ctx;
    int (*state)(void *ctx, int module);
    int (*set)(void *ctx, int module, int to); /* the state moved (1), or the move refused (0) */
    int (*steps)(void *ctx, int module);       /* 1: its record has a load, start, stop or drop of its own */
    int (*attach)(void *ctx, int module);      /* its install: layers placed, subscriptions made */
    int (*load)(void *ctx, int module);
    int (*start)(void *ctx, int module);
    int (*stop)(void *ctx, int module);
    int (*drop)(void *ctx, int module);
    /* its subscriptions given back (1) or withdrawn (0); the table slots another hook holds, left as they are */
    int (*subscribed)(void *ctx, int module, int on);
} MlcOps;

/* Each answers 0 when done, else why; a fault leaves the module faulted for the process. What each step may and must
   not do, and from which state. A load with nothing to run on drops the module and leaves it stopped; a stop needs a
   record with steps (one without keeps its install: active for the process) and every table slot back (one another
   hook holds keeps the module active). */
const char *mlc_attach(const MlcOps *o, int m);
const char *mlc_load(const MlcOps *o, int m);
/* nodes 0: its needs are not asked (the bring-up with the switch off, which never asked them) */
const char *mlc_start(const MlcOps *o, const MlcNode *nodes, int n, int m);
const char *mlc_stop(const MlcOps *o, int m);
const char *mlc_drop(const MlcOps *o, int m);
/* A switch plan run (mlc_switch_plan's steps): a start whose load did not finish is left out. note (0 none) hears each
   step that did not finish with why; the count of those. */
typedef void (*MlcNote)(void *ctx, const MlcStep *step, const char *why);
int mlc_run_plan(const MlcOps *o, const MlcNode *nodes, int n, const MlcStep *steps, int count, MlcNote note);

/* The late table add: one module's script table as the binding sees it. A table of the core's own (no module) is
   never late: it goes in at every state's creation. */
typedef struct {
    unsigned char announced; /* its module came up after the state got the tables, its functions bound */
    unsigned char active;    /* its module is active now */
    unsigned char present;   /* the table is in the current state */
} MlcScriptTable;
typedef struct {
    int enabled;   /* the switch lifecycle; off, nothing is ever added late */
    int has_state; /* the binding holds a state; without one the state's creation adds every active table */
    int session;   /* a session runs: the add waits for the title */
    int lock;      /* the engine's script lock and its state's lookup are resolved: never added without them */
} MlcLateFacts;
enum { MLC_LATE_NONE = 0, MLC_LATE_ADD, MLC_LATE_WAIT };
/* Which tables go into the state now: add[i] 1 for an announced, active table the state lacks. MLC_LATE_ADD when
   there are some; MLC_LATE_WAIT with *why and every add[i] 0 when a fact holds them back; *count of them either way.
   MLC_LATE_NONE when none is missing (always with the switch off or without a state). */
int mlc_late_tables(const MlcLateFacts *f, const MlcScriptTable *tables, int n, unsigned char *add, int *count,
                    const char **why);
/* At a state's creation: 1 when the table goes in now. The core's own always, a module's while it is active; with the
   switch on only once its module was announced, so a module in its install or start (active, functions not yet
   bound) gets its table late, at the title, instead of a half-bound one. */
int mlc_creation_takes(int enabled, int core_table, const MlcScriptTable *table);
/* A script engine that was up before the library: 1 when a UI frame takes its state over now, because no call has handed it
   over (the four validity checks run only when a script of their classes does) and nothing took it yet. 0 otherwise. */
int mlc_takeover(int have_state, int engine_has_state, int claimed);
/* The frame that takes the state over, over its environment (luaapi.c supplies the engine's, the host test fakes): the lock
   is held while the state is read and registered, a poisoned runner or unresolved lock targets end it without registering, and
   a registration that faulted gives the claim back so a later frame retries (MLC_TAKE_TRIES times, then the claim stays). */
#define MLC_TAKE_TRIES 3
enum { MLC_TAKE_IDLE = 0, MLC_TAKE_DONE, MLC_TAKE_POISONED, MLC_TAKE_NOLOCK, MLC_TAKE_FAULT, MLC_TAKE_GAVE_UP };
typedef struct {
    int (*poisoned)(void);          /* the command runner faulted before: nothing more is run in the script engine */
    int locks_ok;                   /* the engine's script lock and its two calls are resolved */
    void (*lock)(void);
    void (*unlock)(void);
    void *(*state)(void);           /* the engine's state now, read under the lock; NULL when it has none */
    int (*have_state)(void);        /* the tables are in a state already */
    int (*try_claim)(void);         /* 1 when this caller got the one claim */
    void (*release_claim)(void);
    int (*register_state)(void *L); /* 1 registered, 0 it faulted */
} MlcTakeEnv;
int mlc_takeover_run(const MlcTakeEnv *e, int *tries);

#endif
