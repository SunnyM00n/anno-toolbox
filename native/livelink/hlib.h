/* Shared contract for the helper library: the core services every feature module uses and the module interface
   itself. This header names nothing from the game; concrete locations live only in targets.h. */
#ifndef HLIB_H
#define HLIB_H

#include <windows.h>
#include <stdint.h>
#include "game.h"

#define HLIB_VERSION "helper-library 0.1"
/* A public build names its release (HLIB_RELEASE, the build script's /D): the start log says it, and the build stamp
   carries it, so two releases never share a build number. */
#ifdef HLIB_RELEASE
#define HLIB_RELEASE_TEXT " release " HLIB_RELEASE
#else
#define HLIB_RELEASE_TEXT ""
#endif
/* The save format of the mod's saves, carried in the meta part's marker: raised when a release breaks a rule of save
   compatibility on purpose. The guard refuses a save of another format, a higher one (a newer build) and a lower one
   (no older save carries over), before any module reads it. 2: the restructure's renamed chunks and renumbered
   GUIDs. */
#define HLIB_SAVE_FORMAT 2
/* this build of the library, a stamp every peer of a game must share (it joins the settings digest) */
uint32_t hlib_library_build(void);

/* A printf-style format the analysers check against its arguments (MSVC /analyze reads the SAL, clang the attribute). */
#ifndef HLIB_FMT
#ifdef __clang__
#define HLIB_FMT
#define HLIB_PRINTF(fmt_at, args_at) __attribute__((format(printf, fmt_at, args_at)))
#else
#include <sal.h>
#define HLIB_FMT _In_z_ _Printf_format_string_
#define HLIB_PRINTF(fmt_at, args_at)
#endif
#endif

/* logging: one line each, formatted with the C library's rules (floats and %lld work), cut at ~1 KB */
void hlib_log(const char *msg);
void hlib_logf(HLIB_FMT const char *fmt, ...) HLIB_PRINTF(1, 2);
/* the same, but only the first cap lines counted by *counter (a few lines of a kind, not thousands) */
void hlib_log_n(int *counter, int cap, HLIB_FMT const char *fmt, ...) HLIB_PRINTF(3, 4);
/* the first line of a kind only (*done counts the calls) */
void hlib_log_once(volatile LONG *done, HLIB_FMT const char *fmt, ...) HLIB_PRINTF(2, 3);
/* from now on every line goes to the disk before the write returns (a process about to end or fault, the quit probe) */
void hlib_log_write_through(void);
/* at most one line per ms of wall time; the next line that passes says how many were held back */
typedef struct {
    volatile LONG64 next_ms;
    volatile LONG held;
} HlibLogRate;
void hlib_log_every(HlibLogRate *rate, int ms, HLIB_FMT const char *fmt, ...) HLIB_PRINTF(3, 4);
/* Every log line, as written (time and line end included), also handed to fn: one listener, the last one set, for a
   module that keeps the last lines in memory. It runs on the logging thread and must only copy. */
typedef void (*HlibLogTap)(const char *line, int len);
void hlib_log_tap(HlibLogTap fn);

/* configuration and feature switches */
/* Read once at start from the log folder's ini, and from a key held at start (safe mode).
   A feature is on only when enabled here AND its module resolved its targets. Without its key a feature takes its
   class's default (a module's class at its register, the framework's own switches in features_logic.c; an unknown
   name is off). Switch values: 1/0, on/off, true/false, yes/no; anything else keeps the default and is logged. */
int hlib_feature_on(const char *name); /* 1 if the named feature is enabled */
int hlib_config_int(const char *key, int dflt); /* "key=value" of the ini, decimal or a switch word */
int hlib_config_str(const char *key, char *out, int cap); /* its text, trimmed; 0 when absent */
/* A module that reads some keys only later (when an action runs) names them at its start, so the unused-key report
   does not flag them. A key stays unused when its module is off. */
void hlib_config_expect(const char *const *keys, int count);
/* A setting that changes the simulation: every peer of a game must use the same value. Read like
   hlib_config_int, and it goes into the settings digest the log, the save and the load compare; off is the
   module's dead flag, which the core sets when a game of several players loads a save made with another
   value (0: log only). */
int hlib_config_sim(const char *key, int dflt, volatile LONG *off);
uint32_t hlib_config_digest(char *text, int cap); /* the simulation settings as "key=value ..." and their hash */
/* The game's window (window.c): a top window of this process, its title read without a message to its thread.
   HLIB_WINDOW_TITLED: the first visible one without an owner and with a title; HLIB_WINDOW_LARGEST: the visible one
   with the largest client area. NULL none; width and height (either may be NULL) its client size, 0 for none. */
enum { HLIB_WINDOW_TITLED = 0, HLIB_WINDOW_LARGEST = 1 };
HWND hlib_game_window(int how, int *width, int *height);

/* files under the game's folder in Documents (game.h) */
int hlib_user_path(char *out, const char *rel);          /* out holds MAX_PATH; 0 if it does not fit */
/* The same as a wide path with '/' only, cap units; rel is in the code page cp (CP_ACP, or CP_UTF8, where an invalid
   sequence is refused). 0 if it does not fit. */
int hlib_user_wpath(wchar_t *out, int cap, const char *rel, unsigned cp);
int hlib_read_text(const char *path, char *buf, int cap); /* NUL-terminated; the length or -1 */

/* The mods as data (mods.c). The branch's data place (the mods folder) is indexed at start (assets.xml and every
   .json, the assets.xml texts kept while the modules come up); every file of that name ("*tail": ending so) is
   handed on whole, or by its path only. With the switch `lifecycle` on the index is built again after an asset
   reload and its generation moves: a module's load reads it anew. */
typedef void (*HlibFileFn)(const char *path, const char *text, size_t len, void *ctx);
typedef void (*HlibPathFn)(const char *path, void *ctx);
int hlib_mods_each(const char *file_name, HlibFileFn fn, void *ctx); /* files handed on */
int hlib_mods_paths(const char *file_name, HlibPathFn fn, void *ctx);
/* the branch's main documents (the edition's main_document unless the branch record names another) handed on */
int hlib_main_document_each(HlibFileFn fn, void *ctx);
uint32_t hlib_mods_generation(void); /* 0 before the first build; moves with each build */
void hlib_mods_index(void);   /* builds the index now (the core does, on its own thread) */
void hlib_mods_release(void); /* drops the kept texts once the modules are up */
/* a path the index handed on, read whole (a branch's table through the game, else from disk); hlib_file_free */
char *hlib_mods_read(const char *path, size_t *len);
char *hlib_file_read(const char *path, size_t *len);                  /* NUL-terminated, hlib_file_free */
void hlib_file_free(char *buf);
/* the running build and target resolution */
/* Resolve() checks the build identity, then validates each target. On an unknown build or a target
   that does not match, the whole library (or the owning module) stays inert and says why. */
unsigned char *hlib_image_base(void);  /* module base of the running game image, 0 until resolved */
int hlib_in_image(const void *p);
unsigned long long hlib_exe_addr(const void *p); /* p as the file's own address, else p itself */
void *hlib_target(int id);             /* runtime pointer for a target id (targets.h), 0 if unresolved */
int hlib_target_ok(int id);            /* 1 if that target validated against the running build */
int hlib_targets_ok(const int *ids, size_t n); /* 1 if every one of a module's needed targets did */

/* SEH-guarded module work */
/* Every module entry runs inside this; a fault logs the site, puts the thread's session scope back as it was
   and disables only that module. A C++ exception (the script engine's errors) and the debugger's notices pass
   through to their own handlers. */
typedef void (*HlibThunk)(void *ctx);
int hlib_guarded(const char *site, HlibThunk fn, void *ctx); /* 1 ok, 0 faulted */
int hlib_fault_filter(unsigned long code);                    /* the guard's filter, for an __except of its own */

/* A module's lock: its work runs under it, guarded; a fault switches the module off for the game (dead) and
   logs it. Recursive, so engine calls made inside may come back into the module. */
typedef int (*HlibScriptFn)(void *L);
typedef void (*HlibSessionFn)(void *key);
#define HLIB_LOCK_ENDS 8
typedef struct {
    CRITICAL_SECTION cs;
    volatile LONG ready, dead;
    const char *name;
    HlibSessionFn end_fn;            /* the module's session end, run under the lock */
    void *volatile ends[HLIB_LOCK_ENDS]; /* keys whose end waits for the lock */
    volatile LONG pending;            /* set after a key was stored in ends: the holder scans all slots */
    volatile LONG faults;             /* script readouts that faulted in a row (HLIB_SCRIPT_MUTE_AFTER mutes the module) */
    volatile LONG64 calls, inside, wait, max; /* the cost meter (performance counter ticks), the core reports it */
    int module; /* the registry index of the module whose install made it (the gate's), -1 none */
    int pause_owner; /* the pause arbiter's owner (HLIB_PAUSE_*) whose claims this lock's modules share: its death releases them; 0 none */
} HlibLock;
void hlib_lock_init(HlibLock *k, const char *name); /* once, before the module's hooks go in */
/* 1 ran clean; 0 not run (faulted before, or with the switch `lifecycle` on its module suspended or stopped) or
   faulted */
int hlib_locked(HlibLock *k, const char *site, HlibThunk fn, void *ctx);
/* A module's own test whether its work runs: the lock made, not faulted, and with the switch `lifecycle` on its
   module active. */
int hlib_running(const HlibLock *k);
/* 1 while the branch of this start is in force: its start mode's verdict, which the mod loader's late check can turn
   off (the modules stay placed and act as outside it); 1 for an edition without a start mode. A module of a branch
   asks it beside hlib_running until the switch stops such a module instead. */
int hlib_branch_on(void);
/* The hub's start picked a branch (hub-selector-design 6.3 HB5): from now the start's branch is this id (the modules'
   branch check and their loads see it), whatever the start mode names. For a pick only. */
void hlib_start_branch_set(const char *id);
/* The warm switch: the modules of branch that were off for this start's branch come up now (after hlib_start_branch_set);
   how many did. */
int hlib_branch_modules_up(const char *branch);
/* a module of a branch: running, and the branch in force or the module's force setting */
int hlib_running_in_branch(const HlibLock *k, int force);
/* While the branch is in force, what retires key there (its start mode's retired: the drops of its build cover the
   key's job); NULL otherwise. The core leaves a retired module off; a module asks it for a part of its own. */
const char *hlib_branch_retires(const char *key);
/* A module's own fault outside a guarded entry of its lock (a hook not placed, work outside the lock that faulted, a
   save block it cannot read): the module off for the game, logged once, its lifecycle state faulted. 1 when this call
   did it. */
int hlib_lock_fault(HlibLock *k, const char *why);
/* A save block newer than the module reads (version over max): logged, the module off for the game; 1 then. */
int hlib_chunk_newer(HlibLock *k, const char *name, int version, int max);
/* a script function under the lock: while the module is off, or when the call faults, it answers its type's
   "nothing" (the number 0 is true in Lua, so a flag answers false); HLIB_SCRIPT_MUTE_AFTER faults in a row mute the
   module (dead). The macro goes by the first type the function returns (its declaration in a *_decls_*.c; check_dll_tree.py). */
#define HLIB_SCRIPT_MUTE_AFTER 20
typedef enum { HLIB_OFF_NUMBER, HLIB_OFF_FLAG, HLIB_OFF_TEXT } HlibOffAnswer;
int hlib_locked_script(HlibLock *k, HlibScriptFn fn, void *L, HlibOffAnswer off);
#define HLIB_LOCKED_BINDING(lock, fn, off) \
    static int lua_##fn(void *L) { return hlib_locked_script(&(lock), fn, L, off); }
#define HLIB_LOCKED_SCRIPT(lock, fn) HLIB_LOCKED_BINDING(lock, fn, HLIB_OFF_NUMBER) /* 0 */
#define HLIB_LOCKED_FLAG(lock, fn) HLIB_LOCKED_BINDING(lock, fn, HLIB_OFF_FLAG)     /* false */
#define HLIB_LOCKED_TEXT(lock, fn) HLIB_LOCKED_BINDING(lock, fn, HLIB_OFF_TEXT)     /* "" */
/* A session end for the module (its hlib_on_session_end listener calls this): run now when the lock is free
   or already this thread's, else kept for the module's next locked entry. Never waits for another thread. */
void hlib_locked_end(HlibLock *k, HlibSessionFn fn, void *key);

/* module interface */
/* A branch as a module's load sees it: its id and the document its rules come from. */
typedef struct {
    const char *id;            /* the start mode's branch until the descriptor */
    const char *main_document; /* the branch's main document by name (hlib_main_document_each reads it) */
} HlibBranch;

/* A module's lifecycle. needs (the design's `requires`, a C++20 word, and the overlay's C++ includes this header):
   started before it, stopped after it, never in a circle; uses: started before it where that forms no circle (its
   calls into them answer "off" while they do not run). Keys are module names, each list ending in 0. A record whose
   load, start, stop and drop are all 0 keeps today's install (attaches, reads and starts in one); one with any is
   attached by its install, then loaded and started by the core, stopped and dropped at the title. load takes no
   lock. */
#define HLIB_NEEDS_MAX 4
#define HLIB_USES_MAX 8
typedef struct {
    const char *needs[HLIB_NEEDS_MAX + 1];
    const char *uses[HLIB_USES_MAX + 1];
    int (*load)(const HlibBranch *b); /* the branch's documents read: 1 ready, 0 nothing to run on (stays stopped) */
    void (*start)(void);              /* its gate is open: timers of its own, scene states for entry */
    void (*stop)(void);               /* at the title: its own work closed, widget pointers and handles forgotten */
    void (*drop)(void);               /* every table its load filled emptied */
    int early;                        /* 1: it joins the game's UI states, brought up before the slow installs */
} HlibLifecycle;
/* A step with nothing of its own: a record whose stop is this has steps, so the core may stop and start it at the
   title, and the core's withdraw, gate and table answer are the whole of it (.stop = hlib_step_none). */
void hlib_step_none(void);
/* A module and every active module that needs it stopped, dropped, loaded and started again at the title, the rest
   running on (a local profile's switch). The count of modules cycled; -1 with why when the switch `lifecycle` is
   off, a session runs, the module is unknown or not active, or the plan cannot be made. */
int hlib_modules_cycle(const char *name, const char **why);

/* A feature module fills one of these and registers it from its hlib_register_<name>() entry,
   which core calls from a fixed list (no static-init-order surprises across files). */
typedef struct {
    const char *name;         /* also the feature-switch key */
    int (*resolve)(void);     /* 1 = targets present, enable; 0 = disable this module, no crash */
    void (*install)(void);    /* install hooks; called once, after the guard and resolve */
    void (*on_lua)(void *L);  /* the game's script state became available (may be 0) */
    const char *also_key;     /* an older switch that turns it on too when its own key is absent (may be 0) */
    /* The marker of a module that replaces or skips 117's work (HLIB_REPLACES / HLIB_SKIPS, else 0) and the layer
       route planned instead; logged when it comes up. */
    int overrides;
    const char *route;
    /* An event-only module that the live link may switch while the game runs: the framework withdraws or gives back
       its subscriptions, then calls this with on 0 / 1 to put back what the module changed in the session (1 done, 0
       it could not, HLIB_TOGGLE_LATER its steps will). 0: not switchable at run time. lane: HLIB_SIM when it changes
       the simulation (never switched in a game of several players), HLIB_PRESENT when it only reads. */
    int (*toggle)(int on);
    int lane;
    /* its lifecycle (above); every record names one, set by designator (.lifecycle = &k_lifecycle), which
       check_build_numbers.py checks with its keys and that needs and uses form no circle */
    const HlibLifecycle *lifecycle;
    /* the branch whose start installs it ("anno1800", "anno2205"; 0 or "anno2070": a module of the base branch, installed as ever).
       The core leaves a module of another branch off ("off (another branch)") before its resolve and install. */
    const char *branch;
    /* the pause arbiter's owner bit (HLIB_PAUSE_*) of a module that claims pauses, 0 none: its stop or fault releases the
       claims, its start lets it claim again (hlib_pause_release_owner); modules that share one engine name the same owner */
    int pause_owner;
} HlibModule;

/* The feature class a module registers with: its default when the ini does not name its key. */
enum {
    HLIB_GAME = 1,     /* on; seen working in game, or a safety net the owner decided on; the ini can only turn it off */
    HLIB_DEV,          /* a developer's tool, debug or scaffold: off; the ini turns it on */
    HLIB_EXPERIMENTAL  /* built, not seen in game yet: off until verified; promoting it is the class at its register */
};
void hlib_register_module(const HlibModule *m, int feature_class);

/* The start mode of an edition: whether this start brings the modules up (the full start) or stays dormant, decided
   once after the ini is read. Safe mode always takes the full start, every module off. */
typedef struct {
    int (*decide)(int safe_mode);               /* 1 the full start, 0 the dormant one (safe mode: full anyway) */
    void (*dormant_reason)(char *out, int cap); /* why the start is dormant, for the log */
    int (*late_check)(int final);               /* a check after the start (final: the last try); 1 done; 0 none */
    const char *digest_key;                     /* the mode's key in the settings digest, 0 none */
    int (*active)(void);                        /* its value there: 1 while the mode runs */
    const char *branch;                         /* the branch a full start runs (the modules' loads see it), 0 anno117 */
    /* what retires a key (a module or a setting) in the branch of this start, NULL none or not a branch start; 0
       never */
    const char *(*retired)(const char *key);
} HlibStartMode;

/* A save chunk of the edition and the module keys whose install registers it: with the switch `lifecycle` on, the
   block of a chunk none of whose owners is active is kept as the save held it. */
typedef struct {
    const char *chunk;
    const char *owners[2]; /* the second 0 for a chunk of one module */
} HlibChunkOwner;

/* a framework switch that is no module (config.c): its name and the class of its default */
typedef struct {
    const char *name;
    int feature_class;
} HlibSwitch;
/* The game's data was replaced (an asset reload, a new index): the edition's caches over it are dropped */
void hlib_data_replaced(void);

/* A tool any mod can use: what a dormant start and the link start bring up beside the modules. The edition registers
   its tools in every start (register_tools), in the order they come up; the core names none of them. */
typedef struct {
    const char *module; /* the module key it runs as: the link start lists that module by it */
    /* its own part of such a start, on the watcher's thread: its switch asked, its targets resolved, installed; who
       names the start for the log, link_start is 1 in the link helper's; 1 when it runs */
    int (*start)(const char *who, int link_start);
    void (*link_report)(void); /* after the link start listed its modules; 0 none */
    void (*stop)(void);        /* at the process's end; 0 none */
} HlibTool;
void hlib_register_tool(const HlibTool *t);

/* The edition: what the core is linked into. The core asks it and never calls a module; the build provides it, the
   helper library in an edition file of its own, the link helper in link/linkonly.c. */
typedef struct {
    const char *name;               /* "full", "link": the log's word */
    int link_only;                  /* 1: no start mode, the start is the link start */
    void (*register_modules)(void); /* every module of the build, once (hlib_register_module) */
    void (*dormant)(void);          /* the dormant start's own part before the link (the title's switch button); 0 none */
    void (*before_report)(void);    /* the full start, the modules up, before the config report; 0 none */
    void (*after_report)(void);     /* the full start after the config report; 0 none */
    const HlibStartMode *mode;      /* 0: always the full start */
    /* right after the build guard, before either start and the mods index (the boot hooks that must be in place before
       the mod loader runs: the branch probes); 0 none */
    void (*early)(void);
    const HlibChunkOwner *chunk_owners; /* every module chunk of the build, ending in a row with chunk 0; 0 none */
    const HlibSwitch *switches; /* the edition's framework switches, ending in a row with name 0; 0 none */
    void (*data_replaced)(void); /* what hlib_data_replaced drops; 0 none */
    /* the mod's main document by file name, read when no branch record names another (mods.c); 0 none */
    const char *main_document;
    /* what its script sets' table names begin with, and its save blocks' names; a branch record may name others
       (lifecycle.c); 0 none */
    const char *table_prefix, *save_prefix;
    void (*attach)(void); /* at the process's attach, under the loader's lock: no shell, no waiting; 0 none */
    void (*register_tools)(void); /* every tool of the build, once, before either start (hlib_register_tool); 0 none */
} HlibEdition;
const HlibEdition *hlib_edition(void);
/* Poll these targets until they match (the image is finalised shortly after load), each that does not is logged; 1
   when all matched. For a start that brings up only a few parts (the dormant start's). */
int hlib_resolve_only(const int *ids, int n);
/* The same with its own pace: a pass every every_ms for at most total_ms (a boot hook cannot wait 2 s a pass). */
int hlib_resolve_within(const int *ids, int n, int every_ms, int total_ms);
/* Milliseconds since the library was loaded (its DllMain), for the probes' timelines. */
double hlib_load_ms(void);

/* The modules as the live link lists them, and the run-time switch (core.c). */
typedef struct {
    const char *name;
    int feature_class; /* HLIB_GAME / HLIB_DEV / HLIB_EXPERIMENTAL */
    int on;            /* 1 while it runs */
    int toggles;       /* 1 when it may be switched now; why not otherwise */
    int lane;          /* HLIB_SIM or HLIB_PRESENT (of a switchable module) */
    const char *why;
} HlibModuleState;
int hlib_module_count(void);
int hlib_module_state(int i, HlibModuleState *out); /* 1 when i is a module */
/* Switch a module at run time: 1 done; 0 and why (a sentence) when it is not switchable, not now, or failed. */
int hlib_module_set(const char *name, int on, const char **why);
/* toggle(0)'s answer when putting back needs simulation work (the toggle runs on the link's thread, which does no engine
   work): the module reads as off, its subscriptions stay called until its restore pass calls hlib_module_restored. */
#define HLIB_TOGGLE_LATER 2
void hlib_module_restored(const char *name);

/* Script binding: numbers and booleans, and a text the game itself made (the island's name). A script function is
   `int fn(void *L)`: it reads arguments with hlib_lua_arg (1 = first), pushes its results and returns how many. */
int hlib_lua_pushnumber(void *L, double v);
int hlib_lua_pushbool(void *L, int b);
int hlib_lua_pushstring(void *L, const char *s, int len);
/* The n-th argument (1 = first) of a call made with a colon or a dot: a leading table (self) is skipped. */
int hlib_lua_arg(void *L, int n, double *out);
double hlib_lua_num(void *L, int n); /* the same, 0 when it is no number */
int hlib_lua_argstring(void *L, int n, char *out, int cap);

/* Declared script functions (script_api.h, the source of the manifest script-api.json). A module binds its
   C function to a declared name in install(); the binding layer builds the module's table with Revision()
   and the bound functions when the engine creates its script state, only while the module runs. Each call
   is guarded: a fault mutes that function. Readouts return what the last tick left; actions queue a
   synced command. hlib_script_changed bumps the table's Revision(). */
int hlib_script_bind(const char *table, const char *name, HlibScriptFn fn);
/* A module's whole table of functions, one {"Name", fn} row each; returns how many were bound. */
typedef struct {
    const char *name;
    HlibScriptFn fn;
} HlibScriptRow;
int hlib_script_bind_rows(const char *table, const HlibScriptRow *rows, size_t n);
void hlib_script_changed(const char *table);
int hlib_module_active(const char *name); /* 1 while the module of that feature key runs */
/* The C side of a declared, bound function (0 when none or muted after a fault) and a table's Revision(), for the
   UI binding, which calls the readouts without the script engine. */
HlibScriptFn hlib_script_find(const char *table, const char *name);
long hlib_script_revision(const char *table);
/* A player's click: the UI binding sets this around its call of a script action, so the action tells a player's command
   from a script's (a quest's script runs on every peer). The previous setting returned; the answer is the thread's. */
int hlib_script_ui_call(int on);
int hlib_script_from_ui(void);

/* The UI's frame (uiframe.c): fn runs once per UI frame on the UI thread, after the game's UI states updated their
   scenes (ui: the engine's state controller), guarded. The first listener places the observer; 1 when it is in
   place. Display only: a listener reads, it never changes game state. */
typedef void (*HlibUiFrameFn)(void *ui);
int hlib_on_ui_frame(const char *owner, HlibUiFrameFn fn);
/* The live link reloaded the scenes of some UI states (uiframe.c): every widget is a new object, so a module that keeps
   widget pointers registers fn and forgets them on its next frame. fn runs under the module's lock k, so a fault in
   it switches the module off (hlib_locked). */
void hlib_on_scenes_reloaded(HlibLock *k, void (*fn)(void));
void hlib_scenes_reloaded(void);

/* central simulation tick */
/* Modules that need periodic work subscribe here. The dispatch runs on the simulation step for
   every session and island (looked at or not), never on frame or wall-clock time; it respects
   pause and speed because it rides the engine's own step. Work must be deterministic (see the
   participant and RNG helpers) so multiplayer peers stay in sync. */
typedef void (*HlibTickFn)(void *area);
void hlib_tick_register(const char *owner, HlibTickFn fn);
/* The dispatch runs at the engine's per-area step (100 ms of game time each) with the engine's own
   thread-local session context set, so the session accessors and hlib_rand are valid inside a
   subscriber. The core places it as soon as there is a subscriber and its target matched (tick.c). */
void hlib_tick_install(int final);
int hlib_tick_ms(void);                       /* game milliseconds one step stands for */

/* Session lifecycle. Per-session state is keyed by the session key (hlib_session_key), which can come back for
   another session once its game is over; the core's watch tells the listeners that a key's session is over before
   anything of the new one reaches a module. Listeners run guarded, on the thread that noticed it, and never wait for
   a lock (hlib_locked_end). */
void hlib_on_session_end(const char *owner, HlibSessionFn fn);
int hlib_session_listeners(void);
void hlib_session_note(int sid, void *key, void *ctx, long long now); /* the core's watch (engine_session.c, tick.c) */
void hlib_session_merge(int sid, void *key);                         /* an island merge (persist.c) */
void hlib_session_loaded(void *key);                                 /* a session read from a save (persist.c) */
void hlib_session_closed(int sid, void *key);                        /* the engine closed it (session.c) */
int hlib_lifecycle_install(int final); /* the observer on the engine's session close, once a listener exists */

/* shared events (events.c): hook points several modules listen to, observed once, every listener guarded */
/* A factory's production cycle starts (finish 0) or ends (finish 1); called before the engine's own work. */
typedef void (*HlibFactoryFn)(void *factory, int finish);
void hlib_on_factory(const char *owner, HlibFactoryFn fn);
/* The engine's upkeep pass over the buildings of one area pool [I: one call per area pool, as the area job runs it;
   not yet confirmed per island in the game], one Maintenance component per building (its object at +8), inside the
   session's context, on the simulation step, in the parallel area jobs. A call sees one area's buildings: it writes only
   that area's slot (areaslots_logic.h) and never game-wide state; game-wide work goes to hlib_on_game_step. */
typedef void (*HlibBuildingsFn)(void *const *components, int count);
void hlib_on_buildings(const char *owner, HlibBuildingsFn fn);
/* Whether the island area has no building in its upkeep pools: 1 when both Maintenance pools were seen empty in one recent
   step (the engine updates empty pools too), 0 when one holds buildings, -1 not known (not seen yet, a paused game). The
   first call starts the watch (the answer is -1 for about one window). The answer depends on how far the parallel area jobs
   have got on each peer: it is NOT for synced decisions, only for what each client may do for itself. */
int hlib_upkeep_area_empty(int area_id);
/* A new session's map is loaded (never a save's): the generator has run, every island and its areas exist, the
   simulation has not stepped. On the session loader's thread, inside the session's context; the map seed is the
   generator's (0 without settings), the session its asset. hlib_each_island_area walks the island areas there. */
typedef void (*HlibMapFn)(uint32_t map_seed, uint32_t session);
void hlib_on_map_loaded(const char *owner, HlibMapFn fn);
typedef void (*HlibAreaFn)(int area_id, void *area, void *ctx);
/* the session in the thread's context; each island area as its construction area (an id without one yet is skipped);
   how many were handed on */
int hlib_each_island_area(HlibAreaFn fn, void *ctx);
/* Synced actions: hlib_command_send queues (area, code, arg[4]) on the lockstep buffer; on every client, on
   the same step, each listener sees it and returns 1 when the code is its own (a module's codes carry its family
   in their top byte); keep the arguments small and non-negative (0..HLIB_CMD_ARG_MAX, util.h). */
#define HLIB_CMD_SLOT 0x2070        /* the brush slot the commands ride on; the real brush never uses it */
/* The meta step: the diplomacy manager's own tick, once per meta step (100 ms of game time) on every peer, on the lane
   the net commands run on; fn runs after the engine's work, guarded. Game-wide work that must not run in the parallel
   area jobs (treaties, trade prices) goes here; there is no session in the thread's context. */
typedef void (*HlibMetaFn)(void);
void hlib_on_meta_tick(const char *owner, HlibMetaFn fn);
typedef int (*HlibCommandFn)(short area, int32_t code, const int32_t arg[4]);
void hlib_on_command(const char *owner, HlibCommandFn fn);
int hlib_command_send(short area, int32_t code, const int32_t arg[4]);
int hlib_command_ready(void); /* 1 once the carrier is in place */
/* an object id in a command's four 12-bit arguments */
static inline void hlib_oid_args(long long oid, int32_t *arg) {
    for (int i = 0; i < 4; i++) arg[i] = (int32_t)(oid >> (12 * i) & 0xfff);
}
static inline long long hlib_oid_of(const int32_t *arg) {
    long long oid = 0;
    for (int i = 0; i < 4; i++) oid |= (long long)(arg[i] & 0xfff) << (12 * i);
    return oid;
}
/* a 32-bit id in three arguments of 12, 12 and 8 bits, in the argument slots i0, i1, i2 (the unused slots stay as they
   were: start the array at 0) */
static inline void hlib_u32_args(uint32_t v, int32_t *arg, int i0, int i1, int i2) {
    arg[i0] = (int32_t)(v & 0xfff), arg[i1] = (int32_t)(v >> 12 & 0xfff), arg[i2] = (int32_t)(v >> 24 & 0xff);
}
static inline uint32_t hlib_u32_from_args(const int32_t *arg, int i0, int i1, int i2) {
    return (uint32_t)(arg[i0] & 0xfff) | (uint32_t)(arg[i1] & 0xfff) << 12 | (uint32_t)(arg[i2] & 0xff) << 24;
}
/* The tree brush itself, for the one module that owns it: called with the engine's original. */
typedef void *(*HlibBrushOrig)(void *wm, short slot, int count, short area, int *rect);
typedef void *(*HlibBrushFn)(HlibBrushOrig orig, void *wm, short slot, int count, short area, int *rect);
void hlib_on_brush(HlibBrushFn fn);
void hlib_events_install(int final); /* the core calls it after every resolution pass */

/* game objects (engine_object.c): the few fields every module reads, through the target table */
uint32_t hlib_obj_guid(const void *obj);
uint32_t hlib_obj_owner(const void *obj);       /* the owning participant's GUID */
int hlib_obj_area(const void *obj);              /* the area id (session, island, kind bits) */
long long hlib_obj_id(const void *obj);          /* the engine's object id (scripts name objects by it) */
const float *hlib_obj_pos(const void *obj); float hlib_obj_rotation(const void *obj); /* x, y, z; the rotation word as a float (radians) */
void *hlib_obj_component(void *obj, int which);  /* HLIB_COMP_* of the object, 0 if it has none */
void *hlib_obj_property(void *obj, unsigned prop); /* the component of a property id (T_PROP_*), 0 if it has none */
void *hlib_obj_by_id(long long id);              /* the object of an id in the current session, 0 if gone */
/* A hit through the game's own damage path with a damage record of ours
   (health_logic.c), in the object's area scope; 1 when the engine took it. On the simulation. The fleet's area hit
   sets its strike flag around it; the ship's debug command calls it directly where the fleet does not run. */
typedef struct {
    float damage;     /* the hit points it takes, > 0 */
    uint32_t owner;   /* the participant it counts for (T_PARTICIPANT_NEUTRAL: nobody's) */
    long long actor;  /* the object that dealt it, 0 none */
    float x, z;       /* where it landed */
    uint16_t source;  /* the HitpointChangeSource (T_HP_SOURCE_*) */
} HlibHit;
int hlib_health_hit(void *obj, const HlibHit *hit);
void *hlib_selected_object(void);                /* the first object the player selected (UI thread), 0 none */
int hlib_selected_ids(unsigned long long *out, int max); /* the ids of every selected object, in the selection's order (UI thread); how many */
enum { HLIB_COMP_PAUSABLE, HLIB_COMP_BUFFABLE, HLIB_COMP_FACTORY, HLIB_COMP_RESIDENCE, HLIB_COMP_LOGISTIC,
       HLIB_COMP_WAREHOUSE, HLIB_COMP_ITEMS, HLIB_COMP_COUNT };
void *hlib_factory_object(void *factory);        /* the game object of a factory component */
int hlib_paused_bits(void *obj);                 /* the pause reasons set on a building, -1 if it has none */
int hlib_set_paused(void *obj, int bit, int on); /* one pause reason; 1 if it changed */
/* The shared pause reason (pauseclaim_logic.h): a module holds its own claim on a building's bit (HLIB_PAUSE_* owner) and the
   bit is set while any claim holds, cleared only when none does; every call re-asserts the bit. 1 if the owner's claim
   changed. hlib_pause_claims: every owner's claim now (0 none), for a module that must tell its own pause from another's. */
enum { HLIB_PAUSE_ENERGY = 1, HLIB_PAUSE_INFLUENCE = 2, HLIB_PAUSE_TREES = 4 };
int hlib_pause_claim(void *obj, int bit, int owner, int on);
int hlib_pause_claims(void *obj, int bit);
/* The pause reason (0..11) the energy shortage uses: the ini key balance_pause_bit, 11 by default, one reading for the
   balance module and the HUD (the balance module also registers the key as a simulation setting). */
int hlib_energy_pause_bit(void);
/* The table is not saved. A load, a game's end and a session's end empty it (the session's slot, -1 all). A claimant
   module names its owner in its record (HlibModule.pause_owner); when the module stops or faults the core calls
   hlib_pause_release_owner (any thread: the claims go, new ones are refused, the engine's bits follow in
   hlib_pause_flush at the game step, in each session's scope) and hlib_pause_owner_up when it runs again. A claimant
   asserts its claims on each pass and claims nothing while hlib_pause_owner_live is 0. */
void hlib_pause_reset(void);
void hlib_pause_session_over(int slot);
int hlib_pause_release_owner(int owner);
void hlib_pause_owner_up(int owner);
int hlib_pause_owner_live(int owner);
void hlib_pause_flush(void);
/* Buffs on a building through its own buff component, as the engine's effects put them there. A buff the
   library adds carries a source id of its own, so it never touches an effect's buff. */
int hlib_buff_has(void *obj, uint32_t buff);
int hlib_buff_carried(uint32_t buff, void *obj); /* hlib_buff_has == 1, in the form the logic files call back */
int hlib_buff_add(void *obj, uint32_t buff);
int hlib_buff_remove(void *obj, uint32_t buff);
float hlib_factory_productivity(void *obj);      /* the building's own productivity 0..n, -1 when not a factory */
uint32_t hlib_factory_fertility(void *factory);  /* the fertility a factory component needs, 0 none */
float hlib_residents(void *obj);                 /* residents of a home, -1 when not one */
float hlib_residents_max(void *obj);             /* the most residents a home holds now (a cap step lowers it), -1 when not one */
/* The object becomes the asset `to` its asset's upgrade list names: swapped in place (the object id stays) or rebuilt
   as that entry says, in the object's area; no price is taken. 1 when the engine's call was made. */
int hlib_obj_upgrade(void *obj, int area, uint32_t to);
long long hlib_session_time_ms(void);            /* game time of the session in the thread's context, -1 none */
long long hlib_meta_time_ms(void);               /* the game clock without a session (the meta step's), -1 none */
/* Work on an area of any session: the thread's session context and area scope switch to that area's, as
   the engine's own scope guard does, and come back on leave. */
typedef struct {
    void *ctx, *aux, *scope;
} HlibScope;
int hlib_scope_enter(HlibScope *s, int area_id); /* 1 when switched (leave it then) */
void hlib_scope_leave(const HlibScope *s);
int hlib_scope_save(HlibScope *s);               /* the thread's current scope, for a later leave; 0 none */
char *hlib_tls_block(void);                       /* the game's thread-local block of this thread, 0 none */
void *hlib_session_ctx(void);                     /* the session context the thread holds, 0 none */
void *hlib_session_ctx_of(int sid);               /* the context of a session index, 0 none */
void *hlib_meta_manager(void);                    /* the meta game manager (the session table's holder - 8), 0 none */
void *hlib_viewed_ctx(void);                      /* the session context the camera views (the meta manager's active one), 0 none */
void *hlib_session_key(void);                    /* the session in the thread's context (the save key), 0 none */
int hlib_game_speed(int *speed);                    /* the pause manager's applied speed (SL_SPEED_*): 1 read, 0 none */
int hlib_session_index(void);                    /* the slot of the session in the thread's context, -1 none */
/* the lowest slot that holds a session: game-wide work (a player's money, unlocks) runs in that session's pass
   only, so every peer does it in the same job of the same step */
int hlib_first_session(void);
/* The upkeep pass walks every session's buildings: fn runs once per session index that has an area in
   area_of (area_of[sid], 0 none), inside that session's scope. */
typedef void (*HlibSidFn)(int sid, void *ctx);
#define HLIB_SESSION_SLOTS 64 /* the session indexes an area id carries */
void hlib_each_session(const int area_of[HLIB_SESSION_SLOTS], HlibSidFn fn, void *ctx);
/* the game object of a component of an upkeep or walk list, 0 for none */
void *hlib_comp_object(const void *comp);
/* fn once per session that owns one of the n components' objects, inside that session's scope (hlib_each_session) */
void hlib_upkeep_sessions(void *const *comps, int n, HlibSidFn fn, void *ctx);
/* the object's area when it is a real island area of session sid, else 0 (no object, no area, another session): the check an
   upkeep callback makes on each component's object */
int hlib_session_area(const void *obj, int sid);

struct HlibSessTable;
/* a module's per-session record (util.h HlibSessTable: records, stride, count, cap, clock, reset, log counter, tag, what):
   found, or claimed and reset on first use. mode is an HLIB_SESS_ value of util.h (0 and 1, the old create flag, mean USE and
   CREATE): CREATE on a full table gives up its least recently used record (logged, 4 times), CREATE_NO_TAKEOVER answers -1,
   FIND leaves the use order alone. Returns its index (the caller takes &records[i], keeping the type), -1 when there is
   none. Callers lock as before: this only finds the record. */
int hlib_sess_get(const struct HlibSessTable *t, void *key, int mode);
/* Shared engine points (hookpoints.c): one layer each, placed by the first listener; 1 listening. Listeners run
   last-registered first, on the engine's thread, unguarded: a listener keeps its own gate, lock and guard.
   Placement: after the engine's verdict on building `building` at pos (x, z); a listener refuses by setting *result
   to T_PLACE_REFUSED while it is still 0 (result and pos may be NULL). */
typedef struct {
    int *result;
    uint32_t building;
    const float *pos;
} HlibPlacement;
typedef void (*HlibPlacementFn)(const HlibPlacement *p);
int hlib_on_placement(const char *owner, HlibPlacementFn fn);
/* after a session's unit step that was not paused; sys is the session's unit system */
typedef void (*HlibUnitsStepFn)(void *sys);
int hlib_on_units_stepped(const char *owner, HlibUnitsStepFn fn);
/* the unit system's list, at most max entries; an entry's unit may be NULL */
typedef struct {
    const char *entries;
    int n;
} HlibUnits;
HlibUnits hlib_units_of(const void *sys, int max);
const char *hlib_unit_at(HlibUnits u, int i);
/* Storages: a building's own (its logistic node's) and an island's shared one (its warehouses). An amount and
   capacity of a product (-1: not a storage the library knows); a change through the storage's own add or take
   (negative), as a delivery makes it: simulation only, on the area's own step. */
void *hlib_obj_storage(void *obj);
void *hlib_area_storage(int area_id);
int hlib_storage_amount(void *storage, uint32_t product, int *capacity); int hlib_storage_reserved(void *storage, uint32_t product); /* held by other orders, -1 unreadable */
int hlib_storage_change(void *storage, uint32_t product, int amount);
int hlib_transporters_free(void *obj); /* its logistic node's transporters not out now, -1 none */
int hlib_transporters_out(void *obj);  /* its logistic node's transporters out now, -1 none */
/* Every component of a property id in an area of the thread's session (fn per component); how many. */
typedef void (*HlibCompFn)(void *component, void *ctx);
int hlib_area_components(int area_id, uint16_t prop, HlibCompFn fn, void *ctx);
/* the same, but -1 when the area's component manager cannot be walked (not built yet, or being filled): the caller
   tries again later and does not take an empty answer for an island with no such component */
int hlib_area_components_ok(int area_id, uint16_t prop, HlibCompFn fn, void *ctx);
/* The island area of an id in the thread's session: the object the engine's area scope holds, with the
   component manager, the item storage and the incident manager. hlib_area gives the construction area of the same
   id (owner, economy, `LimitedLode` amounts): a different object. NULL when the session has no such area. */
void *hlib_island_area(int area_id);
/* the file stem of the island an island area belongs to (like my_island_01), 0 when unknown */
int hlib_island_stem(int area_id, char *out, int cap);
int hlib_lode_add(void *area, uint32_t fertility, int amount);    /* seed or refill, clamped to the maximum */
int hlib_lode_remove(void *area, uint32_t fertility, int amount); /* take, floor 0 */
/* The engine's own notifications (notify.c): one of our notification assets with an island as its "Area" context,
   for a participant (only that participant's client shows it). Queue it on the simulation path, the same on every
   peer; it is raised in the next upkeep pass. A module that raises any calls hlib_notify_use in install(). */
void hlib_notify_use(const char *owner);
int hlib_notify_ready(void);
int hlib_notify(uint32_t notification, int area_id, uint32_t participant); /* 1 when queued */
/* participants (players, human and AI) */
/* Every module applies to all participants, not just the local human. For an AI the rules module's own rules apply,
   its AI cheats included. */
/* The list is the game's own, one for the whole game (session is unused), sorted by GUID, so every
   peer sees the same order; identify a participant by its GUID, the index only iterates. */
typedef struct {
    int index;            /* 0..count-1 */
    uint32_t guid;        /* the participant's asset: its identity in areas, saves and commands */
    int kind;             /* HLIB_PK_* (util.h): human, rival, third party (traders, pirates), virtual; -1 unknown */
    int is_ai;            /* HLIB_PK_SECOND or HLIB_PK_THIRD */
    uint32_t profile;     /* AI: the character's asset (= guid); 0 for a human */
    int difficulty;       /* a rival's: 0 easy, 1 medium, 2 hard; -1 for everyone else */
    uint32_t ai_rules;    /* bitset of the AI exceptions that apply, from the rules hook */
} HlibParticipant;
int hlib_participant_count(void *session);
int hlib_participant_info(void *session, int index, HlibParticipant *out); /* 1 on success */
int hlib_human_count(void);             /* the human participants of the game (more than one: multiplayer); one that
                                            cannot be read counts as one */
uint32_t hlib_local_participant(void);  /* GUID of the participant this client plays, 0 if none */
/* The per-participant hook: the module that owns the AI rules (ark) answers ai_rules for a
   participant whose other fields are filled. One provider; without one ai_rules is 0. */
typedef uint32_t (*HlibAiRulesFn)(const HlibParticipant *p);
void hlib_participant_rules(HlibAiRulesFn fn);
/* synchronised randomness */
/* Deterministic across peers: draws from the game's own per-session/per-area generator, never from
   C rand(). Use for any simulation choice. A pure hash (util) is fine for a value that must be the
   same on every peer from the same inputs and is not drawn from the shared stream. */
uint32_t hlib_rand(void *session, uint32_t upper_exclusive);  /* session is unused: the context is thread-local */
/* The draws also carry the game's salt (util.h, rngsalt.c), so another game deals other numbers; no module changes.
   Work on one area draws from that area's own stream (util.h hlib_rng_draw, the session's game time), never from
   hlib_rand: the engine steps a session's areas as parallel jobs, so the session generator would hand its numbers
   out in thread order. hlib_rand stays for work on the session's own step. A stream has one id per purpose. */
int hlib_rand_ok(void);                       /* 1 if the synchronised generator can be reached right now */

/* engine access (the engine_*.c files) */
void *hlib_asset(uint32_t guid);                 /* asset by GUID, 0 if none; 0 while an asset reload is pending */
void *hlib_assets_of_template(uint16_t tmpl);    /* begin/end pair holder, 0 if none; 0 while an asset reload is pending */
/* The asset reload's guard: from the request to the engine's own end line the asset lookups answer 0, so every
   module that looks an asset up fresh each frame skips its work instead of reading a database the engine swaps; a
   module keeps no asset or property pointer across frames, and one that must (a table made from property data)
   remembers hlib_asset_generation() and builds it again when that moved. A pending state whose engine start line was
   not seen ends by itself after HLIB_RELOAD_PENDING_MAX_MS (the engine dropped the reload); once the engine began
   its rebuild only its end line ends it. */
#define HLIB_RELOAD_PENDING_MAX_MS 90000
void hlib_asset_reload_begin(void);   /* an asset reload was asked for or noticed */
void hlib_asset_reload_started(void); /* the engine's start line of it was seen */
void hlib_asset_reload_end(void);     /* the engine's end line: the registry is read again, the generation moves */
int hlib_asset_reload_pending(void);
uint32_t hlib_asset_generation(void); /* moves with every asset reload that ended */
void *hlib_prop(void *asset, uint16_t prop_id);  /* a property's value pointer, 0 if absent */
int hlib_narrow_wstr(const void *engine_wstring, char *out, int cap); /* UTF-16 std string -> ascii */
int hlib_narrow_str(const void *engine_string, char *out, int cap);   /* 8-bit std string -> ascii */
int hlib_lode_amount(void *area, uint32_t fertility); /* current deposit stock on an island area, -1 if unavailable */
void *hlib_area(int area_id);  /* an area of the session in the thread's context, 0 if none */
int hlib_area_at(float x, float z);     /* the area id at a world position of that session, -1 none */
int hlib_camera_look(float *x, float *z); /* the active session camera's look-at point; 0 none (UI thread) */
/* the session's playable rectangle in tiles (x0, z0, x1, z1: the minimap record's area, as the minimap painter reads
   it), of the thread's session; 0 none */
int hlib_session_map_rect(float rect[4]);
/* the engine's own move order for one unit of the thread's session, buffered on the simulation the way a recruited
   unit is sent to its rally point: every peer runs it the same, so no net command is sent. The order's id, -1 when
   the session has no unit command buffer */
long long hlib_unit_move_order(long long oid, float x, float z);
/* A 2D Wwise event on the sound engine's listener object (its camera position), as 117 posts a UI sound: the playing
   id, 0 when not posted (no event, the sound engine not up yet, or no loaded bank holds the event). */
uint32_t hlib_sound_post(uint32_t event);
/* An island's lakes (River components with the lake flag): each one's level (its object's y) and render water id; how
   many, at most max. A water body's height offset in the renderer (the one 117's seasons move rivers and lakes with:
   a render command of the thread's session); 1 sent. Render only: no simulation reads it. */
int hlib_area_lakes(int area_id, float *levels, int *ids, int max);
int hlib_inland_water_offset(int water_id, float offset);
int hlib_ground_height(float x, float z, float *h); /* the terrain's height there; 0 (h 0) when it cannot be read */
uint32_t hlib_area_owner(int area_id);  /* the participant owning an area, 0 none */
uint32_t hlib_current_participant(void); /* the participant the engine acts for on this thread (a command's sender) */
uint32_t hlib_set_participant(uint32_t p); /* the thread's acting participant, as the engine's own guard sets it; the old */
/* A player's meta storage (money and the other one-per-player stocks, the same in every session): the amount, -1
   unknown. Adding (negative takes, the engine clamps at 0 and the capacity) changes the simulation: only on the
   synced path (a command every client runs). */
const char *hlib_meta_why(uint32_t participant); /* why a player's meta economy was not found, for a log line */
int hlib_meta_amount(uint32_t participant, uint32_t product, int *capacity);
int hlib_meta_add(uint32_t participant, uint32_t product, int amount);
int hlib_asset_unlocked(uint32_t participant, uint32_t guid); /* 1, 0, -1 unknown */
int hlib_unlock_thread(void); /* 1 on the thread the engine's unlocks run on (elsewhere the engine defers them) */
int hlib_lead_peer(void); /* 1 when this client plays the first human participant: it sends the game-wide commands */
void *hlib_participant_manager(void);   /* the game's participant manager (its holder minus the holder's offset), 0 none */
uint32_t hlib_lead_participant(void); /* the lead peer's participant (the first human), 0 none: a command's check */

/* persistence (persist.c) */
/* Each module stores its state as a versioned chunk inside the game's own save, through the engine's
   serializers. Old saves without the chunk load with defaults; a save written with this library and
   loaded without it keeps the chunk untouched and drops it on the next vanilla save. See the recipe. */
typedef struct HlibSaver HlibSaver;   /* opaque: a node in the engine's serializer */
typedef void (*HlibSaveFn)(HlibSaver *s, int version);
typedef void (*HlibLoadFn)(HlibSaver *s, int version);
/* 1 when registered; 0 (and a log line) when the chunk table is full */
int hlib_persist_register(const char *chunk, int version, HlibSaveFn save, HlibLoadFn load);
/* A chunk an older library wrote under another name: read only, never written (the module registers the new name too). */
int hlib_persist_register_legacy(const char *chunk, int version, HlibLoadFn load);
/* A chunk of game-wide state, written into every session's block: the save's game time leads each block and a load
   hands the newest of them on, the others as absent, so the module's load must keep its state on an absent block.
   hlib_persist_load_begins starts a new load's choice (the save marker's read and the game's end). */
int hlib_persist_register_global(const char *chunk, int version, HlibSaveFn save, HlibLoadFn load);
void hlib_persist_load_begins(void);
/* A guard for the chunk loads: needed() says a verdict on the save is required (a branch mode that needs the save
   check is on); the guard gives it by hlib_persist_guard_verdict(1) when it has read the meta part and takes it back
   with (0) when it stops. A load with none given reads every chunk as absent, once logged. */
void hlib_persist_guard(int (*needed)(void));
void hlib_persist_guard_verdict(int given);
/* The guard says its check runs (1, once its hook is installed) or does not (0, after a fault). A save needs only this:
   the meta part is written after the chunks. A load needs the verdict of its generation as well. */
void hlib_persist_guard_running(int running);
/* 1 from the moment the guard is down (needed and not running: it stays down until a restart) and once a save skipped
   its chunks or a load read them as absent: the UI shows its notice that saves are unsafe until a restart. */
int hlib_persist_guard_tripped(void);
/* Inside a save callback: hlib_saver_put stores the chunk's one byte block; inside a load callback:
   hlib_saver_get returns it (valid until the callback returns), 0 if the save has none.
   hlib_persist_session is the session whose state is being written or read (its regrowth manager),
   so a module keeps one state per session. The core places the carrier once a chunk is registered. */
/* An island arriving in a running session (the engine merges it at a placement): the session and the
   engine's placement record, valid for the call. Up to four listeners, each guarding its own work. */
typedef void (*HlibIslandFn)(void *session, void *placement);
void hlib_persist_on_island(HlibIslandFn fn);
int hlib_saver_put(HlibSaver *s, const void *data, uint32_t len);
/* The same block format in any open serializer stream (the save's meta part carries the mode marker):
   put while writing, find while reading; the payload stays valid while the stream does. */
int hlib_stream_reading(void *stream);
int hlib_block_put(void *stream, const char *chunk, int version, const void *data, uint32_t len);
int hlib_block_find(void *stream, const char *chunk, int *version, const unsigned char **data, uint32_t *len);
int hlib_stream_name_id(void *stream, const char *name);           /* a field name's id there, -1 if none */
int hlib_stream_get_int(void *stream, const char *name, int *out); /* a 4-byte field of a stream being read */
uint32_t hlib_stream_offset(void *stream);   /* write side: where the next field goes in the stream's bytes */
unsigned char *hlib_stream_bytes(void *stream);
int hlib_saver_get(HlibSaver *s, const void **data, uint32_t *len);
/* In a game-wide chunk's load (hlib_persist_register_global): 1 on the first call of this load, whatever its block (0, no
   block, then means the save has none: reset the state); 0 on a later call, whose absent block is a session passed over for
   a newer one and must keep what was read. 1 always for a per-session chunk. */
int hlib_saver_first(const HlibSaver *s);
/* The load generation of the savegame being read (its meta part began it), 0 when the game's current generation is not a
   savegame's (a new game, a session loaded at run time after a game's end). */
long hlib_persist_savegame_gen(void);
void hlib_persist_savegame_begins(void); /* the save marker's read: a savegame's load begins (a game's end uses hlib_persist_load_begins) */
void *hlib_persist_session(void);
void hlib_persist_install(int final);

/* Layers around engine calls and the last-resort patches, then the dispatch at the safe points, the engine events and
   the game setup's readouts: the same contract, in files of their own (they use the types above). */
#include "hlib_layers.h"
#include "hlib_dispatch.h"

#endif
