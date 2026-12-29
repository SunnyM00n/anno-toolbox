/* The live link's one-frame requests (mod_livelink.c; livelink_module.h): the
   selection, read, the debug commands and the helper library's modules. Each answers before it returns. */
#include "hlib.h"
#include "debug_logic.h"
#include "livelink.h"
#include "livelink_logic.h"
#include "livelink_module.h"
#include "livereload.h"
#include "livevalues_logic.h"
#include "luacmd.h"
#include "modules_logic.h"
#include "stability_logic.h"
#include "targets.h"
#include "util.h"
#include <sddl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* a command that did not give a value: the script's own error is "error" with its message, else the runner did not take it */
void lnk_answer_run_failed(const char *unavailable) {
    static char msg[300];
    const char *e = hlib_lua_error();
    int poisoned = hlib_lua_poisoned();
    if (!e) {
        lnk_answer("unavailable", unavailable, NULL);
        return;
    }
    snprintf(msg, sizeof msg, poisoned ? "%s" : "the script raised an error: %s", e); /* a poisoned runner: its own reason */
    lnk_answer(ll_run_failed_status(poisoned, 1), msg, NULL);
}

void llq_run_simple(const char *cmd, const char *ok_message) {
    if (hlib_lua_run(cmd, NULL, 0)) lnk_answer("ok", ok_message, NULL);
    else lnk_answer_run_failed("the game's command runner did not take the command (see the log)");
}

/* The live widget values (ui.values; docs/guides/live-link.md section 17): the named states' open scenes only, in them the
   widgets of the one file the editor has open only, and of those only what they show. */
void llq_start_values(const LLRequest *r) {
    static char data[LV_DATA_MAX];
    uint8_t file[16];
    int unknown = 0, open = 0, got;
    if (r->has_file && !lv_guid_parse(r->file, file)) {
        lnk_answer("refused", "name the open file by its GUID", NULL);
        return;
    }
    got = hlib_live_link_values_now(lnk_ui, (char(*)[64])r->names, r->nnames, r->has_file ? file : NULL, data, sizeof data,
                                    &unknown, &open);
    if (got == HLIB_VALUES_BUSY) lnk_answer("busy", "the game is working on that screen: ask again", NULL);
    else if (got < 0) lnk_answer("unavailable", "the live widget values are not in place in this game build", NULL);
    else if (got > 0) lnk_answer("ok", strstr(data, "\"cut\":true}") ? "cut at the answer's size" : "", data);
    else if (unknown == r->nnames) lnk_answer("skipped", "none of the names is a UI state of the game", NULL);
    else if (!open) lnk_answer("skipped", "none of the named states has its scene open", NULL);
    else lnk_answer("skipped", "the file is not placed in the open scenes", NULL);
}

/* select by asset GUID: the first object of the asset's group in the current session (the group's shape is unverified) */
void llq_select_guid(int64_t guid) {
    static char text[LNK_TEXT_MAX], cmd[512];
    if (!ll_guid_names_object(guid)) {
        lnk_answer("refused", "that guid names no game object (a product such as the money asset): select takes the asset of a building, ship or unit", NULL);
    } else if (!ll_lua_select_guid(cmd, sizeof cmd, guid)) {
        lnk_answer("refused", "give an asset guid", NULL);
    } else if (!hlib_lua_run(cmd, text, sizeof text)) {
        lnk_answer_run_failed("the game's command runner did not take the command (see the log)");
    } else if (!text[0]) {
        lnk_answer("skipped", "no object of that asset was found in the current session (or the game gave no text back)", NULL);
    } else {
        lnk_answer("ok", "selected the asset's first object", NULL);
    }
}

void llq_start_read(const LLRequest *r) {
    static char cmd[4096], text[LNK_TEXT_MAX], json[LNK_JSON_MAX];
    int ok = r->has_object ? ll_lua_read_object(cmd, sizeof cmd, r->object, (char(*)[LL_FIELD_LEN])r->fields, r->nfields)
             : r->has_guid ? ll_lua_read_asset(cmd, sizeof cmd, r->guid, (char(*)[LL_FIELD_LEN])r->fields, r->nfields) : 0;
    if (!ok) {
        lnk_answer("refused", "give an asset guid or an object id, and value paths made of names (an object: its fixed list)", NULL);
        return;
    }
    if (!hlib_lua_run(cmd, text, sizeof text) || !text[0]) {
        lnk_answer_run_failed("the game returned no text for the read (the command runner gives no value in this build, or the name is wrong)");
        return;
    }
    ll_values_json(json, sizeof json, (char(*)[LL_FIELD_LEN])r->fields, r->nfields, text);
    lnk_answer("ok", "", json);
}

/* The debug commands (debug.list, debug.run, debug.cheat; switch live_link_commands, a second opt-in): an id of the
   table of debug_logic.c becomes its fixed Lua template with the typed value put in and run by the game's runner. The
   script's own error (a method this build does not bind) answers "error" with its message; "unavailable" is a runner that
   did not take the command or is shut off after a fault. Nothing a client sends is Lua. */
static int s_run_raised; /* the last debug_run ended in the script's own error */
static const char *debug_run(const char *cmd, char *text, int cap) {
    static char raised[300];
    const char *e;
    s_run_raised = 0;
    if (!hlib_lua_run(cmd, text, cap)) {
        if (!(e = hlib_lua_error())) return "the game's command runner did not take the command (see the log)";
        snprintf(raised, sizeof raised, hlib_lua_poisoned() ? "%s" : "the script raised an error: %s", e);
        s_run_raised = !hlib_lua_poisoned();
        return raised;
    }
    if (text[0] == '1') return NULL;
    return text[0] == '0' ? "the game does not bind that command (it is not in this build)"
                          : "the game gave no text back: the command may not have run";
}

void llq_start_debug_list(void) {
    static char cmd[16384], probe[8192], cheats[4096], json[LNK_JSON_MAX];
    if (!dbg_list_lua(cmd, sizeof cmd) || !hlib_lua_run(cmd, probe, sizeof probe) || !probe[0]) {
        lnk_answer("unavailable", "the game gave no text for the probe of its debug commands (see the log)", NULL);
        return;
    }
    cheats[0] = 0;
    if (dbg_cheats_lua(cmd, sizeof cmd)) hlib_lua_run(cmd, cheats, sizeof cheats);
    if (dbg_list_json(json, sizeof json, probe, cheats) < 0) lnk_answer("error", "the list does not fit one answer", NULL);
    else lnk_answer("ok", "", json);
}

void llq_start_debug_run(const LLRequest *r) {
    static char cmd[1024], call[256], text[256], json[256];
    const DbgCommand *c = dbg_find(r->command);
    const char *why = "";
    int state = -1;
    if (!c) {
        lnk_answer("refused", "not a debug command of the table", NULL);
        return;
    }
    if (!dbg_call(c, (const char(*)[DBG_NAME_LEN])r->vname, r->vval, r->vbool, r->nvalues, call, sizeof call, &why)) {
        lnk_answer("refused", why, NULL);
        return;
    }
    hlib_logf("live link: debug command %s: %s", c->id, call);
    if (!dbg_run_lua(call, cmd, sizeof cmd)) {
        lnk_answer("error", "the command does not fit", NULL);
        return;
    }
    why = debug_run(cmd, text, sizeof text);
    if (why) {
        lnk_answer(s_run_raised ? "error" : "unavailable", why, NULL);
        return;
    }
    if (dbg_state_lua(c, cmd, sizeof cmd) && hlib_lua_run(cmd, text, sizeof text)) state = dbg_state_parse(text);
    dbg_state_json(json, sizeof json, state);
    lnk_answer("done", "", json);
}

void llq_start_debug_cheat(const LLRequest *r) {
    static char cmd[1024], cheats[4096], text[256];
    const char *why;
    cheats[0] = 0;
    if (!dbg_cheat_name_ok(r->cheat) || !dbg_cheats_lua(cmd, sizeof cmd) || !hlib_lua_run(cmd, cheats, sizeof cheats) ||
        !dbg_cheat_listed(cheats, r->cheat)) {
        lnk_answer("refused", "not a cheat the game lists (ask debug.list first)", NULL);
        return;
    }
    hlib_logf("live link: debug cheat %s", r->cheat);
    if (!dbg_cheat_lua(cmd, sizeof cmd, r->cheat)) {
        lnk_answer("error", "the command does not fit", NULL);
        return;
    }
    why = debug_run(cmd, text, sizeof text);
    if (why) lnk_answer(s_run_raised ? "error" : "unavailable", why, NULL);
    else lnk_answer("done", "", NULL);
}

/* The helper library's modules (modules.list, modules.set; the debug commands' switch): each with its class and
   whether it runs, and the run-time switch of an event-only module (the framework's rules). The pipe thread asks the
   framework directly: the switch runs the module's bring-up and its own toggle on that thread, under the framework's
   guard. */
void llq_start_modules_list(void) {
    static HlibModuleState m[128];
    static char json[LNK_JSON_MAX];
    int n = 0;
    for (int i = 0; i < hlib_module_count() && n < (int)(sizeof m / sizeof m[0]); i++) n += hlib_module_state(i, &m[n]);
    if (ml_list_json(json, sizeof json, m, n) < 0) lnk_answer("error", "the list does not fit one answer", NULL);
    else lnk_answer("ok", "", json);
}

void llq_start_modules_set(const LLRequest *r) {
    char json[160];
    const char *why = NULL;
    if (!hlib_module_set(r->module, r->on, &why)) {
        lnk_answer("refused", why ? why : "not switched", NULL);
        return;
    }
    ml_set_json(json, sizeof json, r->module, r->on);
    lnk_answer("done", "", json);
}

/* The families of requests the library's modules serve (hlib_live_link_serve; docs/guides/live-link.md section 19): added at a
   module's start, before the count that makes them seen; the UI frame hands a request of one to its module. */
static const HlibLinkRequests *s_family[LL_EXTRA_FAMILIES];
static int s_family_bit[LL_EXTRA_FAMILIES], s_held = -1;
static volatile LONG s_nfamily;

int hlib_live_link_serve(const HlibLinkRequests *family) {
    int bit;
    if (!family || !family->start || s_nfamily >= LL_EXTRA_FAMILIES || !(bit = ll_extra_add(family->kind, family->names, family->n))) {
        hlib_logf("live link: the requests of %s were not added (the table is full or a name is taken)", family && family->kind ? family->kind : "?");
        return 0;
    }
    s_family[s_nfamily] = family, s_family_bit[s_nfamily] = bit;
    InterlockedIncrement(&s_nfamily);
    hlib_logf("live link: %d request(s) of the kind %s are served (%s first)", family->n, family->kind, family->names[0]);
    return 1;
}

static int family_of(const LLRequest *r) {
    int bit = ll_kind_of_request(r->type);
    for (int f = 0; f < s_nfamily; f++)
        if (s_family_bit[f] == bit) return f;
    return -1;
}

int llq_ext_kinds(void) {
    int bits = 0;
    for (int f = 0; f < s_nfamily; f++) bits |= s_family_bit[f];
    return bits;
}

int llq_ext_quiet(const LLRequest *r) {
    int f = family_of(r);
    for (int i = 0; f >= 0 && i < s_family[f]->n; i++)
        if (!strcmp(s_family[f]->names[i], r->type)) return (s_family[f]->quiet_mask >> i) & 1;
    return 0;
}

int llq_ext_start(const LLRequest *r, ULONGLONG now) {
    int f = family_of(r);
    if (f < 0) return 0;
    s_held = f;
    s_family[f]->start(r, now);
    if (lnk_fl.type[0] && lnk_fl.kind != FL_EXT) /* neither answered nor held: the link would stay busy until the client goes */
        lnk_answer("unavailable", "the module neither answered nor held the request", NULL);
    return 1;
}

void llq_ext_progress(ULONGLONG now) {
    if (s_held < 0 || !s_family[s_held]->progress) lnk_answer("error", "the request was held with nothing to carry it on", NULL);
    else if (ll_waited_out(lnk_fl.started, now, LLX_HOLD_MAX_MS)) lnk_answer("error", "the module did not answer in time", NULL);
    else s_family[s_held]->progress(now);
}

void hlib_live_link_answer(const char *status, const char *message, const char *data) {
    if (lnk_fl.type[0]) lnk_answer(status, message ? message : "", data); /* only while a request is in flight */
}

void hlib_live_link_hold(void) {
    if (lnk_fl.type[0]) lnk_fl.kind = FL_EXT;
}
