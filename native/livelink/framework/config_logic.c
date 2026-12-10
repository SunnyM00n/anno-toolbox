/* The settings overlay's pure parts: the keys it may set, the line that answers a key, its read from the branch
   record (config_logic.h). */
#include "config_logic.h"
#include <string.h>

int cfo_safe_mode(int ini, int sampled, int shift_now) { return ini || (sampled < 0 ? shift_now != 0 : sampled != 0); }

int cfo_key_allowed(const char *key) { return !hlib_same_word(key, "safe_mode") && !hlib_same_word(key, "lifecycle"); }

static int find(const HlibIniPair *t, int n, const char *key) {
    for (int i = 0; key && i < n; i++)
        if (hlib_same_word(t[i].key, key)) return i;
    return -1;
}

int cfo_pick(const HlibIniPair *ini, int nini, const HlibIniPair *overlay, int noverlay, const char *key,
             const char *old_key, int *from) {
    int i;
    *from = CFO_FROM_INI;
    if ((i = find(ini, nini, key)) >= 0 || (i = find(ini, nini, old_key)) >= 0) return i;
    *from = CFO_FROM_OVERLAY;
    if ((i = find(overlay, noverlay, key)) >= 0 || (i = find(overlay, noverlay, old_key)) >= 0) return i;
    return -1;
}

/* the plain value at [v, e) as ini text: a string's characters, a number's, true 1, false 0; 0 when it is none */
static int value_text(const char *v, const char *e, char *out, int cap) {
    int n = 0;
    while (e > v && (e[-1] == ' ' || e[-1] == '\n' || e[-1] == '\r' || e[-1] == '\t' || e[-1] == '}')) e--;
    if (v >= e) return 0;
    if (*v == '"') {
        for (v++; v < e && *v != '"'; v++) {
            if (*v == '\\' || n >= cap - 1) return 0;
            out[n++] = *v;
        }
        out[n] = 0;
        return v < e;
    }
    if ((e - v == 4 && 0 == memcmp(v, "true", 4)) || (e - v == 5 && 0 == memcmp(v, "false", 5)))
        return hlib_format(out, cap, "%d", *v == 't') > 0;
    for (const char *p = v; p < e; p++)
        if (!((*p >= '0' && *p <= '9') || *p == '-' || *p == '.')) return 0;
    if (e - v >= cap) return 0;
    memcpy(out, v, (size_t)(e - v));
    out[e - v] = 0;
    return 1;
}

int cfo_overlay_parse(const char *obj, const char *end, HlibIniPair *out, int max, CfoCounts *c) {
    char key[64], value[96];
    const char *v, *p = obj ? hlib_json_ws(obj, end) : NULL;
    int n = 0;
    memset(c, 0, sizeof(*c));
    if (!p || p >= end || *p != '{') return 0;
    while ((p = hlib_json_next(p, end, key, sizeof(key), &v)) != NULL) {
        size_t length = strlen(key);
        if (!length || length >= sizeof(out->key) || !value_text(v, p, value, (int)sizeof(out->value))) {
            c->bad++;
            continue;
        }
        if (!cfo_key_allowed(key)) {
            if (!c->refused++) hlib_format(c->first_refused, sizeof(c->first_refused), "%s", key);
            continue;
        }
        int i = find(out, n, key);
        if (i < 0) {
            if (n >= max) {
                c->cut++;
                continue;
            }
            i = n++;
        }
        memset(&out[i], 0, sizeof(out[i]));
        hlib_format(out[i].key, sizeof(out[i].key), "%s", key);
        hlib_format(out[i].value, sizeof(out[i].value), "%s", value);
    }
    c->taken = n;
    return n;
}
