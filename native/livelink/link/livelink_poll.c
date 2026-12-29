/* The live link's pollers on the UI frame (mod_livelink.c calls lnk_poll once a frame after the request's step): the
   selection, the edit key, the loader's log and the open scenes, each told to a client that follows them as an event.
   They only read; the request in flight (lnk_fl) is never touched. The topics and the intervals are the module's own
   (livelink_module.h). */
#include "hlib.h"
#include "livelink.h"
#include "livelink_logic.h"
#include "livelink_module.h"
#include "livereload.h"
#include "luacmd.h"
#include "targets.h"
#include "util.h"
#include <stdio.h>
#include <string.h>

#define GAME_NAME G_ID

static char s_sel_last[96];

/* the selection as the game holds it: "id,guid,session", or "" */
static int current_selection(char *text, int cap) {
    char cmd[512];
    return ll_lua_selection(cmd, sizeof cmd) && hlib_lua_run(cmd, text, cap);
}

static void poll_selection(ULONGLONG now) {
    static ULONGLONG next;
    char text[96], json[256], session[40];
    int64_t object, guid;
    if (!(lnk_topics & LL_TOPIC_SELECTION) || now < next || lnk_fl.kind) return;
    next = now + (ULONGLONG)lnk_sel_ms;
    if (!current_selection(text, sizeof text) || !strcmp(text, s_sel_last)) return;
    snprintf(s_sel_last, sizeof s_sel_last, "%s", text);
    if (ll_selection_parse(text, &object, &guid, session, sizeof session)) ll_selection_json(json, sizeof json, object, guid, session);
    else ll_selection_json(json, sizeof json, -1, 0, "");
    lnk_post_event("selection", json);
}

/* the selected object as an edit request for the suite (Ctrl+Shift+key, or the script table's EditSelected) */
static void send_edit_request(void) {
    char text[96], data[200], session[40];
    int64_t object, guid;
    if (hlib_human_count() > 1) hlib_log("live link: edit this object: not in a multiplayer game");
    else if (!current_selection(text, sizeof text) || !ll_selection_parse(text, &object, &guid, session, sizeof session))
        hlib_log("live link: edit this object: nothing is selected (or the game gave no text)");
    else {
        snprintf(data, sizeof data, "{\"game\":\"" GAME_NAME "\",\"object\":%lld,\"guid\":%lld,\"session\":\"%s\"}", (long long)object,
                 (long long)guid, session);
        hlib_logf("live link: edit this object: object %lld, guid %lld", (long long)object, (long long)guid);
        lnk_post_event("edit.request", data);
    }
}

static void edit_key(void) {
    static int was;
    DWORD pid = 0;
    int down;
    if (InterlockedExchange(&lnk_edit_asked, 0)) send_edit_request(); /* the companion mod's key binding asked */
    if (!lnk_edit_key) return;
    GetWindowThreadProcessId(GetForegroundWindow(), &pid);
    down = pid == GetCurrentProcessId() && (GetAsyncKeyState(VK_CONTROL) & 0x8000) && (GetAsyncKeyState(VK_SHIFT) & 0x8000) &&
           (GetAsyncKeyState(lnk_edit_key) & 0x8000);
    if (down && !was) send_edit_request();
    was = down;
}

/* the loader's log: a pass the player started by hand, and the new lines for a client that follows them */
static void poll_log(ULONGLONG now) {
    static ULONGLONG next;
    static char buf[256 * 1024], json[LNK_JSON_MAX];
    uint64_t size;
    size_t n;
    if (!(lnk_topics & (LL_TOPIC_RELOAD | LL_TOPIC_LOG)) || now < next || lnk_fl.kind == FL_PASS || lnk_fl.kind == FL_CONFIRM) return;
    next = now + (ULONGLONG)lnk_log_ms;
    n = llr_log_from(lnk_log_off, buf, sizeof buf, &size);
    lnk_log_off = (size < lnk_log_off ? 0 : lnk_log_off) + n;
    if (!n && size - lnk_log_off >= sizeof buf - 1) lnk_log_off += sizeof buf - 1; /* a line longer than a read: skipped, not waited on */
    if (!n) return;
    if (lnk_topics & LL_TOPIC_RELOAD) {
        LLPass p;
        ll_pass_scan(buf, n, &p);
        if (p.completed && ll_pass_json(json, sizeof json, &p) > 0) lnk_post_event("reload", json);
    }
    if ((lnk_topics & LL_TOPIC_LOG) && ll_log_json(json, sizeof json, buf, n, 20) > 0) lnk_post_event("log", json);
}

/* The open scenes for a client that follows them (topic ui.scene, docs/guides/live-link.md section 18): the UI states are
   looked at every lnk_scene_ms, and only the changes against what this client was told are sent. */
static void poll_scenes(ULONGLONG now) {
    static ULONGLONG next;
    static LsSeen seen;
    static LsOpen open[LS_MAX];
    static LsChange changes[LS_EVENTS];
    char data[512];
    int n, got, first, width, height;
    if (!(lnk_kinds & LL_KIND_FOLLOW) || !(lnk_topics & LL_TOPIC_SCENE) || now < next) return;
    next = now + (ULONGLONG)lnk_scene_ms;
    if ((first = InterlockedExchange(&lnk_scene_reset, 0)) != 0) ls_reset(&seen);
    if ((n = hlib_live_link_scenes_now(lnk_ui, open, LS_MAX)) < 0) return;
    if (first) hlib_logf("live link: follow: %d scene(s) open", n);
    if (!(got = ls_diff(&seen, open, n, changes, LS_EVENTS))) return;
    hlib_game_window(HLIB_WINDOW_TITLED, &width, &height); /* the size the scenes are laid out at; only on a change */
    for (int i = 0; i < got; i++)
        if (ls_event_json(data, sizeof data, &changes[i], width, height) > 0) lnk_post_event("ui.scene", data);
}

void lnk_poll(ULONGLONG now) {
    edit_key();
    poll_selection(now);
    poll_log(now);
    poll_scenes(now);
}
