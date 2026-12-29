/* The framework's own interface, not for modules (they use hlib.h only): the hook primitives the layer registry
   places its sites with, the dispatch the hook sources call, and the start-up reports. */
#ifndef HLIB_FRAMEWORK_H
#define HLIB_FRAMEWORK_H

#include "hlib.h"
#include "listeners_logic.h"
#include "mods_logic.h"
#include "slotchain_logic.h"
#include "util.h"

/* Hook primitives (hooks.c). install_entry_observers places a redirect at each entry's function that runs the
   observer and lets it forward to the original; a batch is all or nothing, ordinary code only. patch_bytes: n bytes
   at offset into each validated target, all or none; patch_jump: an absolute jump to our code over the target's
   recorded run (whole instructions), back = the first byte after. redirect_slot swaps a loader-filled or vtable
   pointer for our own and changes no code bytes. The layer registry is their one user, but for tick.c's step slots
   on a live manager's vtable (redirect_slot_at). */
typedef struct {
    int target;      /* targets.h id */
    void *observer;  /* our function with the target's signature */
    void **original; /* receives a callable that runs the original */
} HlibEntry;
int hlib_install_entry_observers(const HlibEntry *entries, int count);
int hlib_patch_bytes(const HlibPatch *patches, int count);
int hlib_patch_jump(int target, void *to, void **back);
/* An inline layer on a function outside the game (a system export), placed by its address: mine runs for every call
   and calls *next once. fits: its opening can be moved; both answer 0 otherwise and nothing changes. */
int hlib_system_layer_fits(const void *site);
int hlib_system_layer(void *site, void *mine, void **next, const char *what);
int hlib_redirect_slot_at(void **slot, void *replacement, void **previous); /* a slot read at run time */
/* A class table's slot that other hooks may wrap too (slotchain_logic.h): mine goes in once; the owner's own function
   is the slot's value when it lies in the code of the module that holds the slot, else the value the module's file
   holds there. A slot whose owner's function is patched in place to jump into another module is left alone, logged with
   that module. 1 wrapped or ours already, 0 left alone (logged with what). The wrapper calls through
   hlib_slot_chain_enter and hlib_slot_chain_leave with a thread-local depth of its own. */
int hlib_slot_chain_wrap(HlibSlotChain *c, void **slot, void *mine, const char *what);
/* The slot layers (layer.c, hlib.h): original is the table's own function of a slot one of them sits on, else NULL;
   the registry hands it to the slot chain with knows. withdraw puts a module's originals back (off 1) or ours again
   (off 0) and answers how many slots it had to leave (another hook holds them); restore puts every original back (the
   library's unload) and answers how many changed. */
void *hlib_slot_layer_original(void *const *slot);
void hlib_slot_chain_knows(void *(*original_of)(void *const *slot));
int hlib_slot_layers_withdraw(int module, int off);
int hlib_slot_layers_restore(void);
/* A 5-byte `jmp rel32` thunk re-pointed at fn through a relay near it; next = the thunk's old target. restore puts
   every old rel32 back (the library's unload); how many went back. */
int hlib_thunk_retarget(int target, void *fn, void **next);
int hlib_thunks_restore(void);

/* Dispatch (dispatch.c), for the sources that observe a point: run calls one subscriber's fn with the source's ctx
   and returns nonzero to stop there (a synced command's first taker). Each call is guarded; a subscriber that faults
   is muted where the point says so. The number of subscribers decides whether a source places its hook. */
typedef int (*HlibRunner)(void *fn, void *ctx);
int hlib_dispatch(HlibPoint at, HlibRunner run, void *ctx);
int hlib_subscribers(HlibPoint at);
const char *hlib_point_name(HlibPoint at);
int hlib_dispatch_totals(uint64_t *out, int cap); /* dispatch.c: runs of each point since the start (target_check=live) */
void hlib_point_set_live(HlibPoint at); /* a source whose layer is in place says so (hlib_point_live) */
/* the measured cost against the cost budget, one line per report and a line per module over its line (no cut) */
void hlib_dispatch_budget(int seconds);
/* The run-time switch: the core names the module whose install runs on this thread (-1 after it), so its
   subscriptions are its own; withdraw keeps them in place uncalled (off 1) or calls them again (off 0), how many;
   ready is 0 (and the point) when one of them sits on a point whose source is not live. */
void hlib_dispatch_module(int module);
int hlib_installing_module(void); /* the module whose install runs on this thread, -1 none */
int hlib_dispatch_withdraw(int module, int off);
int hlib_dispatch_module_ready(int module, HlibPoint *missing);

/* The module lifecycle (lifecycle.c). Each registration of the five kinds that had no owner (engine events, island
   and scene-reload listeners, the brush, save chunks) keeps the installing module, and its caller asks the gate;
   with the switch `lifecycle` off the gate always answers 1. */
int hlib_lifecycle_enabled(void);
int hlib_module_open(int module);         /* the per-call gate: 1 when that module's work may run (-1: none) */
int hlib_module_index(const char *name);  /* core.c: the registry index of a module key, -1 none */
int hlib_dispatch_owned(int module);      /* how many subscriptions the module made (-1: the framework's) */
int hlib_bus_owned(int module);           /* engine-event subscriptions */
int hlib_scenes_owned(int module);        /* scene-reload listeners */
int hlib_brush_owner(void);               /* the brush's module, -1 none or the framework */
void hlib_persist_owned(int module, int *chunks, int *islands); /* save chunks and island listeners */
/* persist.c: the blocks kept for a session whose state is over, and for every session at the game's end */
void hlib_persist_session_over(void *key);
void hlib_persist_game_over(void);
int hlib_layer_on(int target);            /* layer.c: 1 when a layer of anyone's sits on the target */
void hlib_layers_counting(int on);        /* layer.c: counting stubs for the layers placed from now on (layercount_logic.h) */
/* core.c: fn runs after every resolution pass, once the shared hooks went in, so a unit above the core places a layer
   of its own among them (it does its own once-only check). The same fn is kept once. */
void hlib_on_shared_install(void (*fn)(void));
void hlib_tools_stop(void); /* core.c: every registered tool's stop, at the process's end */
/* luaapi.c: the core says a module came up, its functions bound, so its table goes into a state made before it, at
   the title; and the UI frame that adds it, placed once (final: the last pass). Both do nothing with the switch
   `lifecycle` off. */
void hlib_script_module_started(int module);
void hlib_luaapi_late_install(int final);

/* The branch's data: its data place and settings overlay from its record, and the points they are taken again at.
   Each refuses (0) with the switch `lifecycle` off, so nothing changes then. */
/* the record's library.documents and library.settings taken (lifecycle.c): at the fork or at the title (a switch's
   step 3b), never in a session; 1 taken */
int hlib_lifecycle_branch_data(const char *record, size_t len, const char *branch);
/* config.c: a value of this start that peers must share and no ini line sets, added to the settings digest */
void hlib_config_fact(const char *key, int value);
/* core.c: the running executable is the build the targets are for; known from before the mode decision */
int hlib_build_matched(void);
/* config.c: whether Shift was held at the process's attach, when something sampled it there: safe mode takes that
   sample instead of asking again */
void hlib_config_shift_sampled(int held);
/* logging.c: hlib_user_path and hlib_user_wpath answer `to` for `from` and what lies below it (both under the user
   folder, `/`), from now on; one pair, from "" none */
void hlib_user_remap(const char *from, const char *to);
/* persist.c: the prefix the save blocks are named with from now on; 0 or "" the edition's */
void hlib_persist_prefix(const char *prefix);
/* mods.c: the place the next build walks (1 the same as now, 2 another); the place in use */
int hlib_mods_place_set(const MdsPlace *p);
void hlib_mods_place(MdsPlace *out);
/* mods.c: a branch's tables in its archives, indexed before the mods folder and read through the game: label the
   path prefix the modules see, root the game folder they lie below, read the bytes (NUL-terminated, hlib_file_free;
   NULL not read). Set before the index is built; NULL none. */
typedef struct {
    const char *label, *root;
    int (*count)(void);
    const char *(*path)(int i);
    char *(*read)(const char *game_path, size_t *len);
} HlibModsTables;
void hlib_mods_tables_set(const HlibModsTables *t);
/* mods.c: the index built again on a thread of its own (the asset reload's end asks; a switch's step 5), the registry
   read again after it; 0 when the switch is off or nothing was built yet. Pending until the new index is in place. */
int hlib_mods_reindex_later(const char *why);
int hlib_mods_reindex_pending(void);
/* config.c: the branch's settings laid over the ini (the player's lines win), the simulation settings read again and
   their digest logged; at the title only (0 in a session) */
int hlib_config_overlay_set(const HlibIniPair *pairs, int n, const char *branch);

/* The deferred meta storage changes (ledger.c): how many modules pay through it, and the post-session step's flush of
   one session's changes (tick.c, after that session's areas). */
int hlib_meta_later_users(void);
void hlib_meta_later_flush(int sid);
void hlib_game_step_reset(void); /* no session is live, or a save is read: the next step is a first one (tick.c) */
int hlib_game_step_claim(void); /* 1 when the game step is due for this simulation step: once per step, whichever carrier asks first (tick.c) */
void hlib_meta_later_drop(void *key, int sid); /* a session's unpaid sums (by its key) are discarded at its end; sid -1: every session's, at a load */
void hlib_bus_install(int final); /* bus.c: the engine events' listener adds, once their targets resolve */

/* The core's own start, which proxy.c's DllMain calls (core.c). */
void hlib_core_start(void);
/* logging.c: from hold to release the log's lines are kept in memory (16 KB; what is over is left out), then written
   in one piece: before the Documents folder is known they would land in another file than the rest. */
void hlib_log_hold(void);
void hlib_log_release(void);
/* luaapi.c: observes the script state's creation; 1 once done (placed or given up). core.c: the tables are
   registered into the state L. */
int hlib_luaapi_install(int final);
void hlib_dispatch_lua(void *L);

/* A shared point's one layer (hookpoints.c; a module may keep one of its own): placed by the first listener, later ones ride it; a
   failed placement fails them all. Installs run one after another. 1 listening. */
typedef struct {
    HlibListeners list;
    volatile LONG placed; /* 0 not yet, 1 in place, 2 failed */
} HlibSharedPoint;
int hlib_shared_add(HlibSharedPoint *p, const char *owner, void *fn, const HlibLayer *layer);

/* start-up reports, once every module settled: the layers and patches by kind and every declared replace or skip
   (layer.c), the subscribers per point (dispatch.c), the targets by update stability (core.c) */
void hlib_layers_report(void);
void hlib_dispatch_report(void);
void hlib_targets_report(void);

#endif
