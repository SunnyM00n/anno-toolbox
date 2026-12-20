/* The start lines: a listener on the UI frame (the existing observer, no hook of its own) asks the state controller
   which UI states are active, as the branch screen and the hub do, and logs each state's first entry, the first
   frame its scene is ready and its first leave, once each per start, and the frame the title is reached. It fills
   crm_progress for the stall watch on the writer's thread. Under a lock of its own: a fault ends the start lines,
   never the crash filters, the stall watch or the frame count. */
#include "crashreport.h"
#include "crashreport_module.h"
#include "hlib.h"
#include "targets.h"

#include <string.h>

enum { SAID_ENTERED = 1, SAID_SCENE = 2, SAID_LEFT = 4 };

static HlibLock g_lock;
static const CrUiStates *s_ui;
static uint32_t s_before[CR_UI_WORDS];
static unsigned char s_said[CR_UI_STATES];
static long long s_entered_frame[CR_UI_STATES];
static uint64_t s_entered_ms[CR_UI_STATES];

void cr_ui_states(const CrUiStates *ui) { s_ui = ui; }

static double loaded_s(void) { return hlib_load_ms() / 1000.0; }

/* the state's own name, copied once; the stall watch reads it only after its flag */
static const char *name_of(void *ctrl, int id) {
    if (!crm_progress.named[id]) {
        const char *own = s_ui->name(s_ui->state(ctrl, id));
        lstrcpynA(crm_progress.names[id], own ? own : "?", CRM_STATE_NAME);
        MemoryBarrier();
        InterlockedExchange(&crm_progress.named[id], 1);
    }
    return crm_progress.names[id];
}

static void entered(void *ctrl, int id, long long frame, uint64_t ms) {
    s_entered_frame[id] = frame, s_entered_ms[id] = ms;
    const char *name = name_of(ctrl, id);
    InterlockedExchange64(&crm_progress.last_ms, (LONG64)ms);
    InterlockedExchange(&crm_progress.last_id, id);
    if (!(s_said[id] & SAID_ENTERED)) {
        s_said[id] |= SAID_ENTERED;
        hlib_logf("ui state: %s entered (id %d, frame %lld, %.1f s after the library loaded)", name, id, frame, loaded_s());
    }
    if (id == T_UI_STATE_MAINTITLE && !crm_progress.title_reached) {
        InterlockedExchange(&crm_progress.title_reached, 1);
        hlib_logf("ui state: the title is reached, %.1f s after the library loaded (frame %lld)", loaded_s(), frame);
    }
}

static void left(void *ctrl, int id, long long frame, uint64_t ms) {
    if (s_said[id] & SAID_LEFT) return;
    s_said[id] |= SAID_LEFT;
    hlib_logf("ui state: %s left after %lld frame(s) (%.1f s)", name_of(ctrl, id), frame - s_entered_frame[id],
              (double)(ms - s_entered_ms[id]) / 1000.0);
}

/* the first frame an active state's scene is built: the wait the game log calls "Waiting for SceneLoading" */
static void scene_lines(void *ctrl, const uint32_t *now, long long frame, uint64_t ms) {
    for (int id = 0; id < CR_UI_STATES; id++) {
        if (!((now[id / 32] >> (id % 32)) & 1u) || (s_said[id] & SAID_SCENE)) continue;
        if (!s_ui->scene_ready(s_ui->state(ctrl, id))) continue;
        s_said[id] |= SAID_SCENE;
        hlib_logf("ui state: %s: its scene is ready after %lld frame(s) (%.1f s)", name_of(ctrl, id),
                  frame - s_entered_frame[id], (double)(ms - s_entered_ms[id]) / 1000.0);
    }
}

typedef struct {
    void *ctrl;
    long long frame;
} Frame;

static void frame_work(void *p) {
    void *ctrl = ((const Frame *)p)->ctrl;
    long long frame = ((const Frame *)p)->frame;
    uint32_t now[CR_UI_WORDS] = {0};
    CrStateChange changes[CR_UI_STATES];
    int limit = T_UI_ID_LIMIT < CR_UI_STATES ? T_UI_ID_LIMIT : CR_UI_STATES;
    uint64_t ms = GetTickCount64();
    if (frame == 1) hlib_logf("ui state: the first UI frame, %.1f s after the library loaded", loaded_s());
    for (int id = 0; id < limit; id++)
        if (s_ui->active(s_ui->state(ctrl, id))) now[id / 32] |= 1u << (id % 32);
    int n = cr_states_diff(s_before, now, changes, CR_UI_STATES);
    for (int i = 0; i < n; i++) {
        if (changes[i].entered) entered(ctrl, changes[i].id, frame, ms);
        else left(ctrl, changes[i].id, frame, ms);
    }
    scene_lines(ctrl, now, frame, ms);
    memcpy(s_before, now, sizeof(s_before));
    for (int w = 0; w < CR_UI_WORDS; w++) InterlockedExchange(&crm_progress.active[w], (LONG)now[w]);
}

/* counted before the lock: a fault in the start lines must not freeze the hang report's frame count (2026-11-29) */
static void frame_listener(void *ui) {
    Frame f = {ui, InterlockedIncrement64(&crm_progress.frames)};
    if (ui && !g_lock.dead) hlib_locked(&g_lock, "crash report frame", frame_work, &f);
    if (g_lock.dead && crm_progress.on) InterlockedExchange(&crm_progress.on, 0); /* no "still starting" after a fault */
}

void crm_progress_install(void) {
    if (!s_ui || !hlib_target_ok(T_UI_GET_STATE)) {
        hlib_log("crash report: the UI states cannot be asked on this build, no start lines");
        return;
    }
    hlib_lock_init(&g_lock, "crash report start lines"); /* its fault ends these lines, never the filters or the watch */
    if (!hlib_on_ui_frame("crash report", frame_listener)) {
        hlib_log("crash report: the UI's frame is not observed, no start lines");
        return;
    }
    InterlockedExchange(&crm_progress.on, 1);
}
