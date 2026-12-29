/* What the core's files share (core.c: the build guard, targets, the SEH guard, the module and tick registries, the
   start-up; locks.c: the module locks and their cost meter; logging.c: the log and the user folder; config.c: the
   ini, the start mode, the settings every peer must share, their digest and the Config chunk; session.c: the session
   lifecycle; rngsalt.c: the game salt; lifecycle.c: the module states and their gate). */
#ifndef HLIB_CORE_INT_H
#define HLIB_CORE_INT_H

#include "hlib.h"
#include "util.h"

#define MAX_INI 160
#define MAX_MODULES 160 /* check_build_numbers.py fails when the registration sites outgrow it */

void core_resolve_documents(void); /* logging.c: the shell's Documents folder, once, from the watcher */
extern int s_safe_mode;
HlibIniPair *cfg_pair(const char *key);
void cfg_report_unused(void);
void load_config(void);
void core_decide_start(void);
extern const HlibModule *s_modules[MAX_MODULES];
extern int s_module_count;
extern int s_module_active[MAX_MODULES];
extern int s_module_settled[MAX_MODULES];
int core_feature_class(const char *name); /* the class a module registered with, 0 when no module has that name */
void log_digest(const char *when);
void config_check_pending(void);
int hlib_dormant(void);                         /* 1: the start mode said dormant, nothing comes up */
void config_dormant_reason(char *out, int cap); /* why, for the log */
int config_late_check(int final);               /* the start mode's check after the start: 1 done */
int cfg_unused_count(void);
/* the module states (lifecycle.c): the switch read once, a transition (1 moved; refused ones logged with the switch
   on), a fault, a module's state line once it settled, and the start's totals */
void core_lc_begin(void);
const char *core_lc_start_branch(void); /* the branch of this start: the start mode's, else "anno117" */
int core_lc_lock_open(const HlibLock *k); /* hlib_locked's gate: ready, not dead, its module not stopped */
int core_lc_set(int module, int to);
void core_lc_fault(int module, const char *site);
void core_lc_settled(int module);
void core_lc_report(void);
/* the bring-up's order from the records (the registration order with the switch off), the module at a position of
   it, whether a module waits for its needs (1), goes (0) or stays off (-1, logged), whether its record has steps of
   its own, and the steps' bring-up (attach, load, start: 0 active, else why it stays off) */
void core_lc_order(void);
int core_lc_at(int position);
int core_lc_needs_wait(int module);
int core_lc_has_steps(int module);
const char *core_lc_bring_up(int module);
int core_install(int module); /* core.c: its install, guarded, its subscriptions its own; 1 ran clean */
/* core.c: a target's bytes looked for once more, 1 resolved; a module's resolve run with the targets it asks for
   marked in asked[T_COUNT]; why a module is off in this start (NULL: it would come up) */
int core_poll_target(int id);
int core_module_asks(int module, unsigned char *asked);
const char *core_module_off(int module);
/* a check that takes a start over when the ini asks for it: no early hooks, no module, then the dormant start */
typedef struct {
    int (*wanted)(void);
    void (*run)(void);
    const char *reason; /* the dormant line's */
    void (*tick)(void); /* optional: called every watcher turn, for the live check's snapshots (target_check=live), NULL none */
} CoreStartCheck;
void core_start_check_set(const CoreStartCheck *check);
void core_force_dormant(const char *reason); /* config.c: this start is dormant whatever the start mode said */
void core_perf_report(int seconds); /* locks.c: the busiest locks of the period in one log line, the dispatch budget */
void hlib_config_persist(void);   /* config.c: the simulation settings ride every save that carries a chunk */
void hlib_rngsalt_register(void); /* rngsalt.c: so does the game salt of the draws */
int hlib_sessions_live(void);     /* session.c: how many session slots hold a session now */
void hlib_rngsalt_game_over(void); /* session.c: the engine closed the last session */

#endif
