/* What the live link's files share (mod_livelink.c, livelink_reload.c, livelink_requests.c): the request in flight on
   the UI frame and its answer, and what the module calls of the other two. UI thread only, but for the watchdog's
   time. */
#ifndef HLIB_LIVELINK_MODULE_H
#define HLIB_LIVELINK_MODULE_H

#include "hlib.h"
#include "livelink_logic.h"
#include "stability_logic.h"

#define LNK_JSON_MAX (128 * 1024)
#define LNK_TEXT_MAX (16 * 1024)

enum { FL_NONE, FL_PASS, FL_FILES, FL_SCENES, FL_BANKS, FL_SAVE, FL_EXT, FL_CONFIRM, FL_PAUSE };

/* what the UI frame has in flight */
typedef struct {
    int kind;
    uint32_t id, epoch, batch;
    char type[24];
    ULONGLONG started;
    uint64_t off; /* a pass: the loader log read so far (its size at the start), after the last whole line */
    LLPass pass;  /* and what those lines came to */
    int seen_busy;
    ULONGLONG zero_at; /* a scene reload: when its countdown was first seen ended */
    char names[LL_NAMES_MAX][LL_NAME_LEN];
    int known[LL_NAMES_MAX], nnames;
    FILETIME asked; /* a session reload: when its save was asked for, less two seconds */
    LLSaveWatch watch;
    SLConfirm confirm; /* an asset reload waiting for the engine's own end line */
    int paused_from;   /* an asset request: the speed the link paused the game from (0: it did not) */
    int rebuild_only;  /* an asset request waiting for its pause: what to run then */
    char what[16];
    char msg[240];     /* what the answer says once the engine confirmed */
    char data[1024];
} LLFlight;

/* mod_livelink.c */
extern LLFlight lnk_fl;
extern volatile LONG64 lnk_asset_since_ms; /* when the asset request in flight began, 0 none: the watchdog reads it */
extern uint64_t lnk_log_off;               /* how far the loader's log was read for the log topic */
extern void *lnk_ui;                       /* the UI controller the frame listener was called with */
/* what the pollers (livelink_poll.c) share with the module's pipe and install: topics a client subscribed to, the
   intervals, the edit key (0 none) and the companion's request for it */
extern volatile LONG lnk_topics, lnk_edit_asked, lnk_scene_reset;
extern int lnk_kinds, lnk_edit_key, lnk_sel_ms, lnk_log_ms, lnk_scene_ms;
void lnk_post_event(const char *event, const char *data);
void lnk_poll(ULONGLONG now); /* livelink_poll.c: once a UI frame */
/* the request in flight is answered and over (a paused game gets its speed back first) */
void lnk_answer(const char *status, const char *message, const char *data);

/* livelink_reload.c: the requests that take several frames (each starts, llr_progress carries it on) */
void llr_start_pass(ULONGLONG now, int rebuild_only, const char *what);
void llr_start_files(const LLRequest *r, ULONGLONG now, const char *want);
void llr_start_scenes(const LLRequest *r, ULONGLONG now);
void llr_start_banks(const LLRequest *r, ULONGLONG now);
void llr_banks_progress(ULONGLONG now); /* livelink_banks.c: one step of the open bank reload */
void llr_start_session(ULONGLONG now);
void llr_progress(ULONGLONG now);
void llr_pause_release(const char *status, const char *message, const char *data, char *msg, size_t mcap, char *dat, size_t dcap);
void llr_engine_watch(ULONGLONG now);
uint64_t llr_log_size(void);           /* the loader's log */
size_t llr_log_from(uint64_t from, char *buf, size_t cap, uint64_t *size);
int llr_glog_sync(void);               /* the game's own log found and read to its end; 0 none */

/* livelink_requests.c: the requests answered in their frame */
void llq_run_simple(const char *cmd, const char *ok_message);
/* answers a run that gave no value: "error" with the script's message when the script raised one, else "unavailable" */
void lnk_answer_run_failed(const char *unavailable);
void llq_start_values(const LLRequest *r);
void llq_select_guid(int64_t guid);
void llq_start_read(const LLRequest *r);
void llq_start_debug_list(void);
void llq_start_debug_run(const LLRequest *r);
void llq_start_debug_cheat(const LLRequest *r);
void llq_start_modules_list(void);
void llq_start_modules_set(const LLRequest *r);
/* the families of requests modules serve (hlib_live_link_serve): their kind bits, whether a request waits for a quiet
   game, its start (0 when no family has it) and the held request's step (FL_EXT) */
int llq_ext_kinds(void);
int llq_ext_quiet(const LLRequest *r);
int llq_ext_start(const LLRequest *r, ULONGLONG now);
void llq_ext_progress(ULONGLONG now);

#endif
