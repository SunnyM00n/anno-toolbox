/* The live link's Lua, pure (livelink_logic.h): the commands as fixed templates, the value paths, the selection's
   text and the window title's mark. */
#include "livelink_logic.h"
#include "util.h"

#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* the Lua templates */

static int lua_put(char *cmd, int cap, const char *fmt, ...) {
    va_list ap;
    int n;
    va_start(ap, fmt);
    n = vsnprintf(cmd, (size_t)cap, fmt, ap);
    va_end(ap);
    return n >= 0 && n < cap;
}

int ll_lua_reload_assets(char *cmd, int cap, int rebuild_only) {
    return lua_put(cmd, cap, rebuild_only ? "CAssetDataManager:ExecuteFilter()" : "Mods:LoadMods()");
}
int ll_lua_reload_ambient(char *cmd, int cap) { return lua_put(cmd, cap, "CEnvironmentManager:ReloadAmbientSettings()"); }
int ll_lua_select(char *cmd, int cap, int64_t object) { return lua_put(cmd, cap, "Selection:SelectByID(%lld)", (long long)object); }
int ll_lua_jump_object(char *cmd, int cap, int64_t object) { return lua_put(cmd, cap, "Scripts:JumpToObject(%lld)", (long long)object); }

int ll_lua_jump_session(char *cmd, int cap, const char *session, const double *pos) {
    char *end;
    unsigned long long guid = strtoull(session, &end, 10);
    if (end == session || *end) return 0; /* a session is its GUID */
    if (!pos) return lua_put(cmd, cap, "Scripts:JumpToSession(%llu)", guid);
    for (int i = 0; i < 3; i++)
        if (!(pos[i] > -1e7 && pos[i] < 1e7)) return 0; /* a finite world coordinate (this also refuses NaN) */
    /* the game's own debug camera command, in the format its own code writes it */
    return lua_put(cmd, cap, "MetaObjects:CheatLookAtPosition(%llu, %.1f, %.1f, %.1f)", guid, pos[0], pos[1], pos[2]);
}

int ll_lua_select_guid(char *cmd, int cap, int64_t guid) {
    if (guid <= 0) return 0;
    /* the first object of the asset's group in the current session; the text is its id, "" when there is none */
    return lua_put(cmd, cap,
                   "(function() local ok, id = pcall(function() local g = Scripts:GetObjectGroupByGUID(%lld); "
                   "local o = g and g[1]; if o then Selection:SelectByID(o.ID); return tostring(o.ID) end return \"\" end); "
                   "return ok and id or \"\" end)()",
                   (long long)guid);
}

int ll_guid_names_object(int64_t guid) { return guid > 0 && !(guid >= 1010000 && guid <= 1019999); }

const char *ll_run_failed_status(int poisoned, int has_error) { return has_error && !poisoned ? "error" : "unavailable"; }

int ll_lua_save_session(char *cmd, int cap) { return lua_put(cmd, cap, "Game:Save(\"" LL_SESSION_SAVE "\", true)"); }
int ll_lua_load_session(char *cmd, int cap) { return lua_put(cmd, cap, "Game:Load(\"" LL_SESSION_SAVE "\", true, true)"); }

int ll_lua_selection(char *cmd, int cap) {
    return lua_put(cmd, cap,
                   "Selection.Object and (tostring(Selection.Object.ID) .. \",\" .. tostring(Selection.Object.GUID) .. \",\" .. "
                   "tostring(Selection.Object.SessionGuid)) or \"\"");
}

/* a value path "A/B" as the member chain ".A.B"; 0 when a part is not an identifier */
static int chain(const char *path, char *out, int cap) {
    int n = 0, start = 1;
    out[n++] = '.';
    for (const char *c = path;; c++) {
        int alpha = (*c >= 'a' && *c <= 'z') || (*c >= 'A' && *c <= 'Z') || *c == '_';
        if (*c == '/' || !*c) {
            if (start) return 0; /* an empty part */
            if (!*c) break;
            if (n + 2 > cap) return 0;
            out[n++] = '.', start = 1;
        } else {
            if (!alpha && (start || !(*c >= '0' && *c <= '9'))) return 0;
            if (n + 2 > cap) return 0;
            out[n++] = *c, start = 0;
        }
    }
    out[n] = 0;
    return 1;
}

static int lua_read(char *cmd, int cap, const char *base, char fields[][LL_FIELD_LEN], int n) {
    int used = 0;
    if (n < 1) return 0;
    for (int i = 0; i < n; i++) {
        char member[LL_FIELD_LEN + 2];
        int k;
        if (!chain(fields[i], member, sizeof member)) return 0;
        k = snprintf(cmd + used, (size_t)(cap - used), "%s(select(2, pcall(function() return tostring(%s%s) end)))",
                     i ? " .. \"\\n\" .. " : "", base, member);
        if (k < 0 || k >= cap - used) return 0;
        used += k;
    }
    return 1;
}

int ll_lua_read_asset(char *cmd, int cap, int64_t guid, char fields[][LL_FIELD_LEN], int n) {
    char base[48];
    snprintf(base, sizeof base, "AssetData(%lld)", (long long)guid);
    return lua_read(cmd, cap, base, fields, n);
}

int ll_lua_read_object(char *cmd, int cap, int64_t object, char fields[][LL_FIELD_LEN], int n) {
    static const char *const allowed[] = {"GUID", "ID", "SessionGuid", "Direction", "Visible", "IsBlueprint",
                                          "Health/CurrentHitPoints", "Position/x", "Position/y", "Position/z"};
    char base[64];
    for (int i = 0; i < n; i++) {
        int ok = 0;
        for (size_t a = 0; a < sizeof allowed / sizeof allowed[0]; a++) ok |= !strcmp(fields[i], allowed[a]);
        if (!ok) return 0; /* an object answers from a fixed list only */
    }
    snprintf(base, sizeof base, "Scripts:GetObjectByID(%lld)", (long long)object);
    return lua_read(cmd, cap, base, fields, n);
}

int ll_selection_parse(const char *text, int64_t *object, int64_t *guid, char *session, int cap) {
    char *end;
    long long a, b;
    if (!text || !*text) return 0;
    a = strtoll(text, &end, 10);
    if (end == text || *end != ',') return 0;
    b = strtoll(end + 1, &end, 10);
    if (*end != ',' || strlen(end + 1) >= (size_t)cap) return 0;
    *object = a, *guid = b;
    snprintf(session, (size_t)cap, "%s", end + 1);
    for (char *c = session; *c; c++)
        if (*c < '0' || *c > '9') return 0;
    return 1;
}

int ll_title_mark(const uint16_t *title, int len, uint16_t *out, int cap, int on) {
    static const char suffix[] = " [live link]";
    int sl = (int)sizeof suffix - 1, has = 0, now = len;
    if (len >= sl) {
        has = 1;
        for (int i = 0; i < sl; i++) has &= title[len - sl + i] == (uint16_t)(unsigned char)suffix[i];
    }
    if (on && !has) now = len + sl;
    else if (!on && has) now = len - sl;
    if (now + 1 > cap) return -1;
    memmove(out, title, (size_t)(now < len ? now : len) * sizeof(uint16_t));
    for (int i = len; i < now; i++) out[i] = (uint16_t)(unsigned char)suffix[i - len];
    out[now] = 0;
    return now;
}
