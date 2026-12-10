/* The link and the reload as tools (hlib.h HlibTool): their own part of a start that brings up no module, the
   dormant one and the link helper's, each on its own targets; and the script table HelperLink. Start at
   hlib_tool_live_link. */
#include "hlib.h"
#include "livelink.h"
#include "livelink_module.h"
#include "livereload.h"
#include "luacmd.h"

static int s_link_up, s_reload_up;

/* the modders' link to the suite: any mod, so a dormant start has it too */
static int link_start_tool(const char *who, int link_start) {
    int n = 0, sn = 0, bn = 0, gn = 0, rn = 0, vn = 0;
    (void)link_start;
    if (!hlib_live_link_wanted()) return 0;
    if (!G_HAS_ENGINE) { /* a game with no engine side yet (game.h): the pipe and the handshake, nothing to resolve */
        hlib_logf("%s: live_link=1, the live link comes up for %s with no engine side (handshake and ping only)", who, G_ID);
        return s_link_up = hlib_live_link_install();
    }
    const int *ids = hlib_live_link_targets(&n), *sids = hlib_live_link_scene_targets(&sn);
    const int *bids = hlib_live_link_bank_targets(&bn);
    const int *gids = hlib_live_link_guard_targets(&gn), *rids = hlib_live_reload_targets(&rn);
    const int *vids = hlib_live_link_values_targets(&vn);
    int tn = 0;
    const int *tids = hlib_lua_text_targets(&tn);
    hlib_logf("%s: live_link=1, the live link comes up (its own targets, then the reload's)", who);
    if (!hlib_resolve_only(ids, n)) return 0;
    hlib_resolve_only(tids, tn); /* a command's text (the selection, read, the debug answers) only when these match */
    hlib_resolve_only(vids, vn); /* the live widget values (ui.values) only when these match */
    hlib_resolve_only(sids, sn); /* the scene reload only when these match */
    hlib_resolve_only(bids, bn); /* the bank reload only when these match */
    hlib_resolve_only(gids, gn); /* the guards: a session switch, a scheduled scenario action, the pause */
    hlib_resolve_only(rids, rn); /* models and effects only when these match too: the link reports what it can serve */
    return s_link_up = hlib_live_link_install();
}

/* the reload comes up beside the link in a dormant start (the link installs it); the link helper brings it up alone
   too, with live_reload=1 */
static int reload_start_tool(const char *who, int link_start) {
    int rn = 0, gn = 0;
    (void)who;
    if (!link_start || !G_HAS_ENGINE) return 0;
    if (!((s_link_up && hlib_config_int("live_link_models", 1)) || hlib_live_reload_wanted())) return 0;
    const int *rids = hlib_live_reload_targets(&rn), *gids = hlib_live_link_guard_targets(&gn);
    if (!s_link_up) hlib_resolve_only(gids, gn); /* the reload alone waits on the link's guards too */
    s_reload_up = hlib_resolve_only(rids, rn) && hlib_live_reload_install(); /* the link's own call made it already: its answer */
    return s_reload_up;
}

static void reload_report(void) {
    if (!s_link_up && !s_reload_up) hlib_log("link helper: live_link=0 and live_reload off: the game runs as without the library");
}

/* the live link's two calls: always bound, they answer "not connected" while the link is off */
static int link_connected(void *L) { return hlib_lua_pushbool(L, hlib_live_link_connected()); }
static int link_edit_selected(void *L) { return hlib_lua_pushbool(L, hlib_live_link_edit_selected()); }

static const HlibTool k_link = {"live_link", link_start_tool, 0, hlib_live_link_shutdown};
static const HlibTool k_reload = {"live_reload", reload_start_tool, reload_report, 0};

void hlib_tool_live_link(void) {
    hlib_register_tool(&k_link);
    hlib_script_bind("HelperLink", "Connected", link_connected);
    hlib_script_bind("HelperLink", "EditSelected", link_edit_selected);
}

void hlib_tool_live_reload(void) { hlib_register_tool(&k_reload); }
