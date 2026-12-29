/* The live link module's entry points (mod_livelink.c, switch live_link): what the core's dormant start calls to bring
   the link up in a dormant start, and what the library's unload calls. */
#ifndef LIVELINK_H
#define LIVELINK_H

#include "livelink_logic.h"
#include "livevalues_logic.h"
#include <stddef.h>
#include <stdint.h>

/* A family of requests a module serves through the link (docs/guides/live-link.md section 19): the kind the welcome lists, the
   names (each with at most the typed `values`), which of them wait for a quiet game (bit i: names[i], busy otherwise as
   the debug changes), start on the UI frame (answer with hlib_live_link_answer, or hlib_live_link_hold and answer
   from progress, called each UI frame while held; the link answers error after LLX_HOLD_MAX_MS). 1 when it took them. */
#define LLX_HOLD_MAX_MS 120000
typedef struct {
    const char *kind;
    const char *const *names;
    int n, quiet_mask;
    void (*start)(const LLRequest *r, uint64_t now_ms);
    void (*progress)(uint64_t now_ms);
} HlibLinkRequests;
int hlib_live_link_serve(const HlibLinkRequests *family);
void hlib_live_link_answer(const char *status, const char *message, const char *data);
void hlib_live_link_hold(void);

/* the link and the reload as tools of a start without modules (livelink_start.c); the link's also binds the script
   table HelperLink */
void hlib_tool_live_link(void);
void hlib_tool_live_reload(void);

/* the targets the link needs (the dormant start resolves them first), whether the switch live_link is on, the install
   (1 when the pipe is open), and the end: the session file is deleted */
const int *hlib_live_link_targets(int *n);
const int *hlib_live_link_scene_targets(int *n); /* optional: the scene reload is served when these match too */
const int *hlib_live_link_bank_targets(int *n);  /* optional: the bank reload is served when these match too */
const int *hlib_live_link_guard_targets(int *n); /* the guards' reads: a start that resolves its own lists needs these */
int hlib_live_link_wanted(void);
int hlib_live_link_install(void);
void hlib_live_link_shutdown(void);
/* the script table HelperLink: 1 while a client is connected; 1 when the selected object was queued as an
   edit request (sent on the next UI frame), 0 when no client is connected */
int hlib_live_link_connected(void);
int hlib_live_link_edit_selected(void);
/* The guards' reads (any thread; also the live reload's queue): NULL when the game is quiet, else the sentence of a busy
   answer: a session loads, a save is written, the session changes, an asset reload holds; needs_assets adds a pending
   scenario action (a request that replaces the asset database would overwrite it). */
const char *hlib_live_link_busy(int needs_assets);
/* The engine's scene reload without the link's request flight (the warm switch; livelink_reload.c): begin hands the
   named states (their names, as a request gives them) to the engine's reload, UI thread; the states handed, 0 none of
   them known, -1 refused (why says). done is asked each frame with the caller's own two words (start them at 0): 1 when
   the reload ended (or the record is gone). The link's own request uses the same id list buffer. */
int hlib_scenes_reload_begin(const char *const *names, int count, char *why, int cap);
/* The sound banks the same way (names without folder or extension): begin 1 begun, 0 refused (why says); poll each
   frame with the begin's time: 1 when every bank ended, *bad the banks that did not load again (why: the first). */
/* The mod loader's log as a caller of the library reads it (the warm switch's check): the size now, and later the errors
   written since (spdlog's error and critical lines; first gets the first one's text); -1 when the log cannot be read */
unsigned long long hlib_loader_log_mark(void);
int hlib_loader_errors_since(unsigned long long mark, char *first, int cap);
int hlib_banks_reload_begin(const char *const *names, int count, char *why, int cap);
int hlib_banks_reload_poll(unsigned long long started, unsigned long long now, int *bad, char *why, int cap);
int hlib_scenes_reload_done(int *seen_busy, unsigned long long *zero_at, unsigned long long now);
/* The live widget values (mod_livevalues.c, request ui.values; docs/guides/live-link.md section 17): the targets the walk
   needs, whether this build's widget classes are the ones it reads, and the answer's data for the named UI states
   (names of 64 characters at most) and the open file (its GUID, NULL: the scene's own widgets). The scenes answered,
   -1 when it is not in place; *unknown: names that are no UI state, *open: named states whose open scene was walked. */
const int *hlib_live_link_values_targets(int *n);
int hlib_live_link_values_ready(void);
#define HLIB_VALUES_BUSY (-2) /* a scene's lock is taken: nothing answered this time */
int hlib_live_link_values_now(void *ui, char (*states)[64], int n, const uint8_t *file, char *data, size_t cap,
                              int *unknown, int *open);
/* Following the open scenes (mod_livevalues.c, the ui.scene event; docs/guides/live-link.md section 18): the UI states that
   are open and have a scene, each with its name, its parent's and its depth; how many, -1 when they could not be
   read this time (the client keeps what it was told) */
int hlib_live_link_scenes_now(void *ui, LsOpen *out, int cap);

#endif
