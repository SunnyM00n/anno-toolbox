/* The live link's pure part (livelink_logic.h): the message set, the answers, the gate, the log, the banks and the
   scene reload; the wire format is livelink_wire_logic.c, the Lua livelink_lua_logic.c. Start at ll_request_parse. */
#include "utf8.h"
#include "livelink_logic.h"
#include "util.h"

#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* the message set */

enum { A_INT, A_NAME, A_STR, A_MODE, A_NUMBERS, A_NAMES, A_FIELDS, A_TOPICS, A_PATHS, A_VALUES, A_BOOL };
typedef struct {
    const char *key;
    int kind, required;
} ArgSpec;
typedef struct {
    const char *name;
    const ArgSpec *args;
    int n;
} ReqSpec;

static const ArgSpec A_HELLO[] = {{"protocol", A_INT, 1}, {"client", A_STR, 1}, {"nonce", A_NAME, 1}, {"proof", A_STR, 1}};
static const ArgSpec A_FILES[] = {{"mod", A_NAME, 0}, {"paths", A_PATHS, 1}};
static const ArgSpec A_ASSETS[] = {{"mode", A_MODE, 0}};
static const ArgSpec A_SCENES[] = {{"mod", A_NAME, 0}, {"states", A_NAMES, 0}, {"paths", A_PATHS, 0}};
static const ArgSpec A_BANKS[] = {{"mod", A_NAME, 0}, {"banks", A_NAMES, 1}};
static const ArgSpec A_SELECT[] = {{"object", A_INT, 0}, {"guid", A_INT, 0}};
static const ArgSpec A_JUMP[] = {{"object", A_INT, 0}, {"session", A_NAME, 0}, {"position", A_NUMBERS, 0}};
static const ArgSpec A_READ[] = {{"guid", A_INT, 0}, {"object", A_INT, 0}, {"fields", A_FIELDS, 1}};
static const ArgSpec A_VALUES_ARG[] = {{"states", A_NAMES, 1}, {"file", A_NAME, 0}};
static const ArgSpec A_DBG_RUN[] = {{"command", A_NAME, 1}, {"values", A_VALUES, 0}};
static const ArgSpec A_DBG_CHEAT[] = {{"name", A_NAME, 1}};
static const ArgSpec A_MOD_SET[] = {{"module", A_NAME, 1}, {"on", A_BOOL, 1}};
static const ArgSpec A_TOPICS_ARG[] = {{"topics", A_TOPICS, 1}};
#define N(a) ((int)(sizeof(a) / sizeof((a)[0])))
static const ReqSpec REQS[] = {
    {"hello", A_HELLO, N(A_HELLO)},
    {"files.changed", A_FILES, N(A_FILES)},
    {"reload.assets", A_ASSETS, N(A_ASSETS)},
    {"reload.texts", NULL, 0},
    {"reload.scenes", A_SCENES, N(A_SCENES)},
    {"reload.ambient", NULL, 0},
    {"reload.models", A_FILES, N(A_FILES)},
    {"reload.effects", A_FILES, N(A_FILES)},
    {"reload.banks", A_BANKS, N(A_BANKS)},
    {"reload.session", NULL, 0},
    {"select", A_SELECT, N(A_SELECT)},
    {"jump", A_JUMP, N(A_JUMP)},
    {"read", A_READ, N(A_READ)},
    {"ui.values", A_VALUES_ARG, N(A_VALUES_ARG)},
    {"debug.list", NULL, 0},
    {"debug.run", A_DBG_RUN, N(A_DBG_RUN)},
    {"debug.cheat", A_DBG_CHEAT, N(A_DBG_CHEAT)},
    {"modules.list", NULL, 0},
    {"modules.set", A_MOD_SET, N(A_MOD_SET)},
    {"subscribe", A_TOPICS_ARG, N(A_TOPICS_ARG)},
    {"unsubscribe", A_TOPICS_ARG, N(A_TOPICS_ARG)},
    {"ping", NULL, 0},
    {"bye", NULL, 0},
};

static int name_ok(const char *s, int fields) {
    size_t n = strlen(s);
    if (!n || n > (fields ? LL_FIELD_LEN - 1 : LL_NAME_LEN - 1)) return 0;
    for (; *s; s++) {
        char c = *s;
        if (!((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '_' || c == '.' || c == '-' ||
              (fields && c == '/')))
            return 0;
    }
    return 1;
}

/* the families a module added (ll_extra_add): written once at the module's start, before the count that makes them
   seen, and read by the pipe thread */
typedef struct {
    char kind[LL_NAME_LEN];
    char names[LL_EXTRA_NAMES][24];
    int n;
} LLExtra;
static LLExtra s_extra[LL_EXTRA_FAMILIES];
static volatile int s_nextra;
static const ArgSpec A_EXTRA[] = {{"values", A_VALUES, 0}};
static const ReqSpec EXTRA_SPEC = {"", A_EXTRA, 1};

static int extra_family(const char *type) { /* the family of a name, -1 none */
    for (int f = 0; f < s_nextra; f++)
        for (int i = 0; i < s_extra[f].n; i++)
            if (!strcmp(s_extra[f].names[i], type)) return f;
    return -1;
}

static int known_request(const char *type) {
    for (size_t i = 0; i < sizeof REQS / sizeof REQS[0]; i++)
        if (!strcmp(REQS[i].name, type)) return 1;
    return extra_family(type) >= 0;
}

/* a kind the link itself serves (every bit below the families'): a family of that name would read as it in the welcome */
static int builtin_kind(const char *name) {
    for (int bit = 1; bit > 0 && bit < LL_KIND_EXTRA; bit <<= 1)
        if (!strcmp(ll_kind_name(bit), name)) return 1;
    return 0;
}

int ll_extra_add(const char *kind_name, const char *const *names, int n) {
    LLExtra *x = &s_extra[s_nextra];
    if (s_nextra >= LL_EXTRA_FAMILIES || !kind_name || !name_ok(kind_name, 0) || builtin_kind(kind_name) || !names || n < 1 ||
        n > LL_EXTRA_NAMES)
        return 0;
    for (int i = 0; i < n; i++)
        if (!names[i] || strlen(names[i]) >= sizeof x->names[0] || !name_ok(names[i], 0) || known_request(names[i])) return 0;
    for (int f = 0; f < s_nextra; f++)
        if (!strcmp(s_extra[f].kind, kind_name)) return 0;
    snprintf(x->kind, sizeof x->kind, "%s", kind_name);
    for (int i = 0; i < n; i++) snprintf(x->names[i], sizeof x->names[i], "%s", names[i]);
    x->n = n;
    s_nextra++;
    return LL_KIND_EXTRA << (s_nextra - 1);
}

void ll_extra_reset(void) { s_nextra = 0; }

int ll_path_ok(const char *path) {
    size_t n = strlen(path);
    const char *part = path;
    if (!n || n >= LL_PATH_LEN || path[0] == '/' || !strncmp(path, "./", 2)) return 0;
    for (const char *c = path;; c++) {
        if (*c == '/' || !*c) {
            if (c == part) return 0; /* an empty part ("a//b", a trailing "/") */
            if (c - part == 2 && part[0] == '.' && part[1] == '.') return 0;
            part = c + 1;
            if (!*c) break;
        } else if (!((*c >= 'a' && *c <= 'z') || (*c >= 'A' && *c <= 'Z') || (*c >= '0' && *c <= '9') || *c == '_' ||
                     *c == '.' || *c == '-')) {
            return 0;
        }
    }
    return 1;
}

static int to_int(const char *s, const LLTok *t, int64_t *out) {
    int64_t v = 0;
    if (t->type != LLJ_NUM || t->end == t->start) return 0;
    for (int i = t->start; i < t->end; i++) {
        if (s[i] < '0' || s[i] > '9') return 0;
        v = v * 10 + (s[i] - '0');
        if (v >= ((int64_t)1 << 53)) return 0;
    }
    *out = v;
    return 1;
}

static void copy(char *dst, size_t cap, const char *src) { snprintf(dst, cap, "%s", src); }

typedef struct {
    const char *json;
    const LLTok *tok;
    LLRequest *r;
} Ctx;

static int skip(const LLTok *tok, int i) { /* the index after the token at i and everything below it */
    int n = tok[i].size, k = i + 1;
    if (tok[i].type == LLJ_OBJ) {
        for (int j = 0; j < n; j++) k = skip(tok, k + 1);
    } else if (tok[i].type == LLJ_ARR) {
        for (int j = 0; j < n; j++) k = skip(tok, k);
    }
    return k;
}

static int list(const Ctx *c, int at, int kind, char (*dst)[LL_NAME_LEN], int *count, int most);

static int store(const Ctx *c, const ArgSpec *a, int at) {
    const LLTok *t = &c->tok[at];
    LLRequest *r = c->r;
    char buf[LL_PATH_LEN + 8];
    int64_t v;
    switch (a->kind) {
    case A_INT:
        if (!to_int(c->json, t, &v)) return 0;
        if (!strcmp(a->key, "object")) r->object = v, r->has_object = 1;
        else if (!strcmp(a->key, "guid")) r->guid = v, r->has_guid = 1;
        else r->protocol = (int)v, r->has_protocol = 1;
        return 1;
    case A_BOOL:
        if (t->type != LLJ_BOOL) return 0;
        r->on = c->json[t->start] == 't', r->has_on = 1;
        return 1;
    case A_NAME:
    case A_MODE:
    case A_STR:
        if (a->kind == A_STR && t->type == LLJ_OBJ) return 1; /* "client": the suite's name and version, not used */
        if (!ll_json_string(c->json, t, buf, sizeof buf)) return 0;
        if (a->kind == A_MODE) return (!strcmp(buf, "full") || !strcmp(buf, "rebuild")) && (copy(r->mode, sizeof r->mode, buf), r->has_mode = 1);
        if (a->kind == A_STR && strcmp(a->key, "proof")) return 1; /* "client" as a plain string: not used either */
        if (a->kind == A_STR) return strlen(buf) < sizeof r->proof && (copy(r->proof, sizeof r->proof, buf), 1);
        if (!name_ok(buf, 0)) return 0;
        if (!strcmp(a->key, "mod")) copy(r->mod, sizeof r->mod, buf), r->has_mod = 1;
        else if (!strcmp(a->key, "session")) copy(r->session, sizeof r->session, buf), r->has_session = 1;
        else if (!strcmp(a->key, "command")) copy(r->command, sizeof r->command, buf), r->has_command = 1;
        else if (!strcmp(a->key, "name")) copy(r->cheat, sizeof r->cheat, buf), r->has_cheat = 1;
        else if (!strcmp(a->key, "module")) copy(r->module, sizeof r->module, buf), r->has_module = 1;
        else if (!strcmp(a->key, "file")) copy(r->file, sizeof r->file, buf), r->has_file = 1;
        else copy(r->nonce, sizeof r->nonce, buf);
        return 1;
    case A_NUMBERS:
        if (t->type != LLJ_ARR || t->size < 1 || t->size > 3) return 0;
        for (int i = 0; i < t->size; i++) {
            const LLTok *e = &c->tok[at + 1 + i];
            char num[40];
            if (e->type != LLJ_NUM || e->end - e->start >= (int)sizeof num) return 0;
            memcpy(num, c->json + e->start, (size_t)(e->end - e->start)), num[e->end - e->start] = 0;
            r->pos[i] = hlib_atof(num);
        }
        r->npos = t->size;
        return 1;
    case A_VALUES:
        if (t->type != LLJ_OBJ || t->size < 1 || t->size > LL_VALUES_MAX) return 0;
        for (int i = 0; i < t->size; i++) { /* scalars only: each entry is two tokens */
            const LLTok *k = &c->tok[at + 1 + 2 * i], *e = k + 1;
            char num[40];
            if (k->type != LLJ_STR || !ll_json_string(c->json, k, r->vname[i], LL_NAME_LEN) || !name_ok(r->vname[i], 0)) return 0;
            if (e->type == LLJ_BOOL) {
                r->vbool[i] = 1, r->vval[i] = c->json[e->start] == 't' ? 1.0 : 0.0;
            } else if (e->type == LLJ_NUM && e->end - e->start < (int)sizeof num) {
                memcpy(num, c->json + e->start, (size_t)(e->end - e->start)), num[e->end - e->start] = 0;
                r->vbool[i] = 0, r->vval[i] = hlib_atof(num);
            } else {
                return 0;
            }
        }
        r->nvalues = t->size;
        return 1;
    case A_PATHS:
        if (t->type != LLJ_ARR || t->size < 1 || t->size > LL_PATHS_MAX) return 0;
        for (int i = 0; i < t->size; i++) {
            if (!ll_json_string(c->json, &c->tok[at + 1 + i], r->paths[i], LL_PATH_LEN) || !ll_path_ok(r->paths[i])) return 0;
        }
        r->npaths = t->size;
        return 1;
    case A_FIELDS:
        if (t->type != LLJ_ARR || t->size < 1 || t->size > LL_FIELDS_MAX) return 0;
        for (int i = 0; i < t->size; i++)
            if (!ll_json_string(c->json, &c->tok[at + 1 + i], r->fields[i], LL_FIELD_LEN) || !name_ok(r->fields[i], 1)) return 0;
        r->nfields = t->size;
        return 1;
    default: /* A_NAMES, A_TOPICS */
        return list(c, at, a->kind, r->names, &r->nnames, LL_NAMES_MAX);
    }
}

static int list(const Ctx *c, int at, int kind, char (*dst)[LL_NAME_LEN], int *count, int most) {
    const LLTok *t = &c->tok[at];
    if (t->type != LLJ_ARR || t->size < 1 || t->size > most) return 0;
    for (int i = 0; i < t->size; i++) {
        if (!ll_json_string(c->json, &c->tok[at + 1 + i], dst[i], LL_NAME_LEN)) return 0;
        if (kind == A_TOPICS ? !ll_topic_bit(dst[i]) : !name_ok(dst[i], 0)) return 0;
    }
    *count = t->size;
    return 1;
}

static int key_is(const char *json, const LLTok *t, const char *name) {
    size_t n = strlen(name);
    return t->type == LLJ_STR && (size_t)(t->end - t->start) == n && !strncmp(json + t->start, name, n);
}

static void note(char *err, int cap, const char *fmt, const char *a, const char *b) {
    if (err && cap > 0) snprintf(err, (size_t)cap, fmt, a, b);
}

int ll_request_parse(const char *json, size_t len, LLRequest *out, char *err, int cap) {
    static LLTok tok[LL_TOKENS_MAX];
    Ctx c = {json, tok, out};
    const ReqSpec *spec = NULL;
    int n = ll_json_parse(json, len, tok, LL_TOKENS_MAX), args = -1;
    memset(out, 0, sizeof *out);
    if (n < 1 || tok[0].type != LLJ_OBJ) return note(err, cap, "%s%s", "not a request", ""), 0;
    for (int i = 1, k = 0; k < tok[0].size; k++) { /* the top level: id, type, args */
        const LLTok *key = &tok[i], *val = &tok[i + 1];
        int64_t v;
        if (key_is(json, key, "id") && to_int(json, val, &v)) out->id = (uint32_t)v;
        else if (key_is(json, key, "type")) {
            if (!ll_json_string(json, val, out->type, sizeof out->type)) out->type[0] = '?', out->type[1] = 0;
        } else if (key_is(json, key, "args")) args = i + 1;
        i = skip(tok, i + 1);
    }
    for (size_t i = 0; i < sizeof REQS / sizeof REQS[0]; i++)
        if (!strcmp(REQS[i].name, out->type)) spec = &REQS[i];
    if (!spec && extra_family(out->type) >= 0) spec = &EXTRA_SPEC; /* a module's request: its values at most */
    if (!spec) return note(err, cap, "unknown request '%s'%s", out->type, ""), -1;
    if (args >= 0 && tok[args].type != LLJ_OBJ) return note(err, cap, "%s: %s", out->type, "args is not an object"), 0;
    for (int i = args >= 0 ? args + 1 : 0, k = 0; args >= 0 && k < tok[args].size; k++) {
        int known = -1;
        for (int a = 0; a < spec->n; a++)
            if (key_is(json, &tok[i], spec->args[a].key)) known = a;
        if (known < 0) return note(err, cap, "%s: unexpected argument %s", out->type, "in the request"), 0;
        if (!store(&c, &spec->args[known], i + 1)) return note(err, cap, "%s: %s is not valid", out->type, spec->args[known].key), 0;
        i = skip(tok, i + 1);
    }
    for (int a = 0; a < spec->n; a++) {
        int have = 0;
        for (int i = args >= 0 ? args + 1 : 0, k = 0; args >= 0 && k < tok[args].size; k++, i = skip(tok, i + 1))
            have |= key_is(json, &tok[i], spec->args[a].key);
        if (spec->args[a].required && !have) return note(err, cap, "%s: %s is missing", out->type, spec->args[a].key), 0;
    }
    return 1;
}

int ll_request_is(const LLRequest *r, const char *type) { return !strcmp(r->type, type); }

/* what a changed file needs */

static int ends(const char *s, const char *suffix) {
    size_t n = strlen(s), m = strlen(suffix);
    return n >= m && !strcmp(s + n - m, suffix);
}

const char *ll_needs_of(const char *path) {
    char low[LL_PATH_LEN];
    size_t n = strlen(path) < sizeof low - 1 ? strlen(path) : sizeof low - 1;
    const char *name;
    for (size_t i = 0; i < n; i++) low[i] = path[i] >= 'A' && path[i] <= 'Z' ? (char)(path[i] + 32) : path[i];
    low[n] = 0;
    name = strrchr(low, '/') ? strrchr(low, '/') + 1 : low;
    if (ends(low, ".rdm") || ends(low, ".cfg")) return "models";
    if (ends(low, ".fx") || ends(low, ".fxh")) return "effects";
    if (ends(low, ".dds")) return "textures";
    if (ends(low, ".bnk") || ends(low, ".wem")) return "banks";
    if (ends(low, ".a7m") || ends(low, ".a7t") || ends(low, ".a7minfo") || ends(low, ".a7me")) return "session";
    if (!strncmp(low, "data/ui/", 8) || ends(low, ".phx") || ends(low, ".phxl")) return "scenes";
    if (ends(low, ".xml")) {
        if (strstr(low, "/ambient/") || !strncmp(low, "ambient/", 8)) return "ambient";
        return !strncmp(name, "texts", 5) ? "texts" : "assets";
    }
    return "restart";
}

/* text builders */

typedef struct {
    char *p;
    size_t cap, n;
    int bad;
} Buf;

static void put(Buf *b, const char *s) {
    size_t k = strlen(s);
    if (b->bad || b->n + k + 1 > b->cap) b->bad = 1;
    else memcpy(b->p + b->n, s, k + 1), b->n += k;
}

static void put_str(Buf *b, const char *s) { /* a quoted, escaped string */
    char tmp[3100]; /* a read value's 511 bytes, six each when every one is broken */
    int k = ll_json_escape(s ? s : "", tmp, sizeof tmp);
    if (k < 0) b->bad = 1;
    else put(b, "\""), put(b, tmp), put(b, "\"");
}

static int done(const Buf *b) { return b->bad ? -1 : (int)b->n; }

int ll_needs_json(const LLRequest *r, char *out, size_t cap) {
    Buf b = {out, cap, 0, 0};
    put(&b, "{\"needs\":{");
    for (int i = 0; i < r->npaths; i++) {
        if (i) put(&b, ",");
        put_str(&b, r->paths[i]), put(&b, ":"), put_str(&b, ll_needs_of(r->paths[i]));
    }
    put(&b, "}}");
    return done(&b);
}

int ll_answer_json(char *out, size_t cap, uint32_t id, const char *status, const char *message, const char *data) {
    Buf b = {out, cap, 0, 0};
    char num[16];
    snprintf(num, sizeof num, "%u", id);
    put(&b, "{\"id\":"), put(&b, num), put(&b, ",\"status\":"), put_str(&b, status);
    put(&b, ",\"message\":"), put_str(&b, message), put(&b, ",\"data\":"), put(&b, data && *data ? data : "{}"), put(&b, "}");
    return done(&b);
}

int ll_event_json(char *out, size_t cap, const char *event, const char *data) {
    Buf b = {out, cap, 0, 0};
    put(&b, "{\"event\":"), put_str(&b, event), put(&b, ",\"data\":"), put(&b, data && *data ? data : "{}"), put(&b, "}");
    return done(&b);
}

int ll_greeting_json(char *out, size_t cap, const char *challenge) {
    Buf b = {out, cap, 0, 0};
    put(&b, "{\"challenge\":"), put_str(&b, challenge), put(&b, ",\"protocol\":1}");
    return done(&b);
}

int ll_session_json(char *out, size_t cap, const char *pipe, const char *token, const char *game, const char *build,
                    const char *library, unsigned pid) {
    Buf b = {out, cap, 0, 0};
    char num[16];
    snprintf(num, sizeof num, "%u", pid);
    put(&b, "{\"pipe\":"), put_str(&b, pipe), put(&b, ",\"token\":"), put_str(&b, token), put(&b, ",\"protocol\":1,\"game\":");
    put_str(&b, game), put(&b, ",\"build\":"), put_str(&b, build), put(&b, ",\"library\":"), put_str(&b, library);
    put(&b, ",\"pid\":"), put(&b, num), put(&b, "}");
    return done(&b);
}

int ll_welcome_json(char *out, size_t cap, const LLWelcome *w) {
    int kinds_bits = w->kinds_bits, nmods = w->nmods;
    Buf b = {out, cap, 0, 0};
    int first = 1;
    put(&b, "{\"game\":"), put_str(&b, w->game), put(&b, ",\"build\":"), put_str(&b, w->build);
    put(&b, ",\"library\":"), put_str(&b, w->library), put(&b, ",\"protocol\":1,\"kinds\":[");
    for (int bit = 1; bit <= LL_KIND_BANKS * 2; bit <<= 1) {
        if (!(kinds_bits & bit) || bit > LL_KIND_SESSION) continue;
        if (!first) put(&b, ",");
        put_str(&b, ll_kind_name(bit)), first = 0;
    }
    if (kinds_bits & LL_KIND_DEBUG) put(&b, first ? "" : ","), put_str(&b, "debug"), first = 0;
    if (kinds_bits & LL_KIND_VALUES) put(&b, first ? "" : ","), put_str(&b, "values"), first = 0;
    if (kinds_bits & LL_KIND_FOLLOW) put(&b, first ? "" : ","), put_str(&b, "follow"), first = 0;
    for (int f = 0; f < s_nextra; f++) /* the families modules added */
        if (kinds_bits & (LL_KIND_EXTRA << f)) put(&b, first ? "" : ","), put_str(&b, s_extra[f].kind), first = 0;
    put(&b, "],\"mods\":[");
    for (int i = 0; i < nmods; i++) {
        if (i) put(&b, ",");
        put(&b, "{\"id\":"), put_str(&b, w->mod_ids[i]), put(&b, ",\"folder\":"), put_str(&b, w->mod_folders[i]), put(&b, "}");
    }
    put(&b, "],\"proof\":"), put_str(&b, w->proof), put(&b, "}");
    return done(&b);
}

int ll_selection_json(char *out, size_t cap, int64_t object, int64_t guid, const char *session) {
    Buf b = {out, cap, 0, 0};
    char num[64];
    put(&b, "{\"objects\":[");
    if (object >= 0) {
        snprintf(num, sizeof num, "{\"id\":%lld,\"guid\":%lld,\"session\":", (long long)object, (long long)guid);
        put(&b, num), put_str(&b, session), put(&b, "}");
    }
    put(&b, "]}");
    return done(&b);
}

int ll_values_json(char *out, size_t cap, char fields[][LL_FIELD_LEN], int n, const char *text) {
    Buf b = {out, cap, 0, 0};
    const char *at = text;
    put(&b, "{\"values\":{");
    for (int i = 0; i < n; i++) {
        const char *end = strchr(at, '\n');
        char line[512];
        size_t k = end ? (size_t)(end - at) : strlen(at);
        if (k >= sizeof line) k = hlib_utf8_cut(at, sizeof line - 1);
        memcpy(line, at, k), line[k] = 0;
        if (k && line[k - 1] == '\r') line[k - 1] = 0;
        if (i) put(&b, ",");
        put_str(&b, fields[i]), put(&b, ":"), put_str(&b, line);
        at = end ? end + 1 : at + strlen(at);
    }
    put(&b, "}}");
    return done(&b);
}

int ll_pass_json(char *out, size_t cap, const LLPass *p) {
    Buf b = {out, cap, 0, 0};
    char num[160];
    snprintf(num, sizeof num, "{\"seconds\":%.1f,\"warnings\":%d,\"errors\":%d,\"noMatchingNode\":%d,\"missingFile\":%d,\"problem\":",
             p->seconds, p->warnings, p->errors, p->no_matching_node, p->missing_file);
    put(&b, num), put_str(&b, p->first_problem), put(&b, "}");
    return done(&b);
}

static const char *file_word(int code) {
    return code == LL_FILE_DONE ? "reloaded" : code == LL_FILE_HANDED ? "handed" : code == LL_FILE_NOT_LOADED ? "skipped" : "refused";
}

int ll_files_json(char *out, size_t cap, const LLFileResult *f, int n) {
    Buf b = {out, cap, 0, 0};
    char num[40];
    put(&b, "{\"files\":[");
    for (int i = 0; i < n; i++) {
        if (i) put(&b, ",");
        put(&b, "{\"path\":"), put_str(&b, f[i].path), put(&b, ",\"status\":"), put_str(&b, file_word(f[i].code));
        snprintf(num, sizeof num, ",\"ms\":%.1f,\"message\":", f[i].ms);
        put(&b, num), put_str(&b, f[i].why), put(&b, "}");
    }
    put(&b, "]}");
    return done(&b);
}

const char *ll_files_status(const LLFileResult *f, int n, const char **message) {
    int ran = 0, skipped = 0;
    *message = "";
    for (int i = 0; i < n; i++) {
        ran += f[i].code == LL_FILE_DONE || f[i].code == LL_FILE_HANDED;
        skipped += f[i].code == LL_FILE_NOT_LOADED;
        if (!**message && f[i].why[0] && f[i].code != LL_FILE_DONE) *message = f[i].why;
    }
    if (ran) return "done";
    return n && skipped == n ? "skipped" : "refused";
}

/* topics, rate, gate */

int ll_topic_bit(const char *name) {
    if (!strcmp(name, "selection")) return LL_TOPIC_SELECTION;
    if (!strcmp(name, "reload")) return LL_TOPIC_RELOAD;
    if (!strcmp(name, "session")) return LL_TOPIC_SESSION;
    if (!strcmp(name, "log")) return LL_TOPIC_LOG;
    if (!strcmp(name, "ui.scene")) return LL_TOPIC_SCENE;
    return 0;
}

const char *ll_topic_name(int bit) {
    return bit == LL_TOPIC_SELECTION ? "selection" : bit == LL_TOPIC_RELOAD ? "reload"
           : bit == LL_TOPIC_SESSION ? "session" : bit == LL_TOPIC_LOG ? "log" : bit == LL_TOPIC_SCENE ? "ui.scene" : "?";
}

void ll_rate_init(LLRate *r, uint64_t now_ms) { r->tokens = LL_RATE_BURST, r->last_ms = now_ms; }

int ll_rate_take(LLRate *r, uint64_t now_ms) {
    if (now_ms > r->last_ms) {
        r->tokens += (double)(now_ms - r->last_ms) * LL_RATE_PER_S / 1000.0;
        if (r->tokens > LL_RATE_BURST) r->tokens = LL_RATE_BURST;
    }
    r->last_ms = now_ms;
    if (r->tokens < 1.0) return 0;
    r->tokens -= 1.0;
    return 1;
}

int ll_kind_of_request(const char *type) {
    static const struct {
        const char *name;
        int kind;
    } t[] = {{"reload.assets", LL_KIND_ASSETS}, {"reload.texts", LL_KIND_TEXTS}, {"reload.scenes", LL_KIND_SCENES},
             {"reload.ambient", LL_KIND_AMBIENT}, {"reload.models", LL_KIND_MODELS}, {"reload.effects", LL_KIND_EFFECTS},
             {"reload.banks", LL_KIND_BANKS}, {"reload.session", LL_KIND_SESSION}, {"select", LL_KIND_SELECT},
             {"jump", LL_KIND_JUMP}, {"read", LL_KIND_READ},
             {"ui.values", LL_KIND_VALUES}, {"debug.list", LL_KIND_DEBUG}, {"debug.run", LL_KIND_DEBUG}, {"debug.cheat", LL_KIND_DEBUG},
             {"modules.list", LL_KIND_DEBUG}, {"modules.set", LL_KIND_DEBUG}};
    for (size_t i = 0; i < sizeof t / sizeof t[0]; i++)
        if (!strcmp(t[i].name, type)) return t[i].kind;
    int f = extra_family(type);
    return f >= 0 ? LL_KIND_EXTRA << f : 0;
}

const char *ll_kind_name(int bit) {
    for (int f = 0; f < s_nextra; f++)
        if (bit == LL_KIND_EXTRA << f) return s_extra[f].kind;
    switch (bit) {
    case LL_KIND_ASSETS: return "assets";
    case LL_KIND_TEXTS: return "texts";
    case LL_KIND_SCENES: return "scenes";
    case LL_KIND_AMBIENT: return "ambient";
    case LL_KIND_MODELS: return "models";
    case LL_KIND_EFFECTS: return "effects";
    case LL_KIND_BANKS: return "banks";
    case LL_KIND_SESSION: return "session";
    case LL_KIND_SELECT: return "select";
    case LL_KIND_JUMP: return "jump";
    case LL_KIND_READ: return "read";
    case LL_KIND_DEBUG: return "debug";
    case LL_KIND_VALUES: return "values";
    case LL_KIND_FOLLOW: return "follow";
    default: return "?";
    }
}

int ll_gate(const LLRequest *r, int multiplayer, int kinds_bits, const char **why) {
    int k = ll_kind_of_request(r->type);
    *why = "";
    if (!k) return 0; /* hello, ping, bye, subscribe, files.changed: answered by the link itself */
    if (multiplayer) {
        *why = "not in a multiplayer game: a change on one computer would split the game";
        return 1;
    }
    if (!(kinds_bits & k)) {
        *why = "this game build cannot serve that request";
        return 2;
    }
    return 0;
}

int ll_scene_can_start(int countdown, int busy) { return countdown <= 0 && !busy; }

int ll_scene_done(int countdown, int busy, int *seen_busy, uint64_t since_zero_ms) {
    if (countdown > 0) return 0;
    if (busy) {
        *seen_busy = 1;
        return 0;
    }
    return *seen_busy || since_zero_ms >= LL_SCENE_QUIET_MS;
}

int ll_scene_ids(const uint32_t *ids, int n, int32_t *out, int cap, int *unknown) {
    int count = 0;
    *unknown = 0;
    for (int i = 0; i < n; i++) {
        int seen = 0;
        if (ids[i] == 0xffffffffu) {
            (*unknown)++;
            continue;
        }
        for (int j = 0; j < count; j++) seen |= out[j] == (int32_t)ids[i];
        if (!seen && count < cap) out[count++] = (int32_t)ids[i];
    }
    return count;
}

int ll_scene_message(char *out, int cap, char names[][LL_NAME_LEN], const int *known, int n) {
    int at = 0, first = 1;
    at = snprintf(out, (size_t)cap, "reloaded the scenes of ");
    for (int pass = 1; pass >= 0; pass--) {
        first = 1;
        for (int i = 0; i < n && at < cap; i++) {
            if ((known[i] != 0) != pass) continue;
            if (!pass && first) at += snprintf(out + at, (size_t)(cap - at), "; not a state of the game: ");
            else if (!first) at += snprintf(out + at, (size_t)(cap - at), ", ");
            if (at < cap) at += snprintf(out + at, (size_t)(cap - at), "%s", names[i]);
            first = 0;
        }
    }
    return at >= 0 && at < cap;
}

int ll_names_json(char *out, size_t cap, const char *key, char (*names)[160], int n) {
    Buf b = {out, cap, 0, 0};
    put(&b, "{\""), put(&b, key), put(&b, "\":[");
    for (int i = 0; i < n; i++) {
        if (i) put(&b, ",");
        put_str(&b, names[i]);
    }
    put(&b, "]}");
    return done(&b);
}

int ll_waited_out(uint64_t started_ms, uint64_t now_ms, uint64_t limit_ms) { return now_ms > started_ms && now_ms - started_ms >= limit_ms; }

static const char *bank_word(int code) {
    switch (code) {
    case LL_BANK_DONE: return "reloaded";
    case LL_BANK_UNLOAD_FAILED: return "not unloaded";
    case LL_BANK_LOAD_FAILED: return "not loaded again";
    case LL_BANK_PROTECTED: return "refused";
    case LL_BANK_TIMEOUT: return "no answer";
    default: return "?";
    }
}

int ll_banks_json(char *out, size_t cap, const LLBankResult *r, int n) {
    Buf b = {out, cap, 0, 0};
    char num[80];
    put(&b, "{\"banks\":[");
    for (int i = 0; i < n; i++) {
        if (i) put(&b, ",");
        put(&b, "{\"name\":"), put_str(&b, r[i].name);
        snprintf(num, sizeof num, ",\"id\":%u,\"result\":%d,\"prepared\":%s,\"status\":", (unsigned)r[i].id, r[i].ak,
                 r[i].prepared ? "true" : "false");
        put(&b, num), put_str(&b, bank_word(r[i].code)), put(&b, "}");
    }
    put(&b, "]}");
    return done(&b);
}

const char *ll_banks_status(const LLBankResult *r, int n, const char **message) {
    int ran = 0, timeout = 0;
    *message = "";
    for (int i = 0; i < n; i++) {
        ran += r[i].code == LL_BANK_DONE;
        timeout += r[i].code == LL_BANK_TIMEOUT;
        if (!**message && r[i].code != LL_BANK_DONE) {
            static char first[LL_NAME_LEN + 96];
            if (r[i].code == LL_BANK_PROTECTED) snprintf(first, sizeof first, "%s: the Init bank carries every bus and is never reloaded", r[i].name);
            else snprintf(first, sizeof first, "%s: %s (the sound engine's result %d)", r[i].name, bank_word(r[i].code), r[i].ak);
            *message = first;
        }
    }
    if (ran) return "done";
    return timeout ? "skipped" : "refused";
}

int ll_save_watch(LLSaveWatch *w, int newer, int64_t size, uint64_t now_ms) {
    if (!newer || size <= 0) {
        w->size = -1;
        return 0;
    }
    if (size != w->size) {
        w->size = size, w->since_ms = now_ms;
        return 0;
    }
    return now_ms >= w->since_ms && now_ms - w->since_ms >= LL_SAVE_STABLE_MS;
}
