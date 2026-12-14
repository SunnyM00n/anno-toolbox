/* The enum shim's table (shim.h): the lookups over what a game registers; no game's names are in here. */
#include "util.h"
#include <string.h>

static HlibFactionRow g_faction[HLIB_SHIM_MAX_FACTIONS];
static int g_nfaction;
static const char *g_session_key[HLIB_SESSION_KINDS];
static uint32_t g_session_region[HLIB_SESSION_KINDS];

void hlib_shim_register_factions(const HlibFactionRow *rows, int n) {
    g_nfaction = n < 0 ? 0 : n > HLIB_SHIM_MAX_FACTIONS ? HLIB_SHIM_MAX_FACTIONS : n;
    for (int f = 0; f < g_nfaction; f++) g_faction[f] = rows[f];
}

void hlib_shim_register_session_kind(int kind, const char *key, uint32_t game_region) {
    if (kind < 0 || kind >= HLIB_SESSION_KINDS) return;
    g_session_key[kind] = key;
    g_session_region[kind] = game_region;
}

int hlib_faction_count(void) { return g_nfaction; }

const char *hlib_faction_key(int f) { return f >= 0 && f < g_nfaction ? g_faction[f].key : NULL; }

const char *hlib_faction_label(int f) { return f >= 0 && f < g_nfaction ? g_faction[f].key : "?"; }

const char *hlib_faction_tag(int f) { return f >= 0 && f < g_nfaction ? g_faction[f].tag : NULL; }

static int word_is(const char *s, size_t n, const char *w) { return s && n == strlen(w) && !memcmp(s, w, n); }

int hlib_faction_by_key(const char *s, size_t n) {
    for (int f = 0; f < g_nfaction; f++)
        if (word_is(s, n, g_faction[f].key)) return f;
    return -1;
}

int hlib_faction_by_tag_exact(const char *s, size_t n) {
    for (int f = 0; f < g_nfaction; f++)
        if (word_is(s, n, g_faction[f].tag)) return f;
    return -1;
}

int hlib_faction_by_tag(const char *s, size_t n) {
    for (int f = 0; s && f < g_nfaction; f++) {
        size_t k = strlen(g_faction[f].tag);
        if (n >= k && !memcmp(s, g_faction[f].tag, k)) return f;
    }
    return -1;
}

uint8_t hlib_faction_mask(const char *s, const char *end) {
    uint8_t m = 0;
    while (s < end) {
        while (s < end && *s == ' ') s++;
        const char *w = s;
        while (s < end && *s != ' ') s++;
        int f = hlib_faction_by_key(w, (size_t)(s - w));
        if (f >= 0) m |= (uint8_t)(1 << f);
    }
    return m;
}

const char *hlib_faction_of_level(const char *level) {
    for (int f = 0; level && f < g_nfaction; f++) {
        size_t k = strlen(g_faction[f].key);
        const char *rest = level + k;
        if (strncmp(level, g_faction[f].key, k)) continue;
        while (*rest >= '0' && *rest <= '9') rest++;
        if (!*rest) return g_faction[f].key;
    }
    return NULL;
}

const char *hlib_session_kind_key(int kind) { return kind >= 0 && kind < HLIB_SESSION_KINDS ? g_session_key[kind] : NULL; }

uint32_t hlib_session_region_asset(int kind, int use_game_region, uint32_t own_region) {
    if (kind < 0 || kind >= HLIB_SESSION_KINDS || !g_session_key[kind]) return 0;
    return use_game_region ? g_session_region[kind] : own_region;
}

int hlib_session_is_region(uint32_t asset, uint32_t own_region) {
    if (!asset) return 0;
    if (asset == own_region) return 1;
    for (int k = 0; k < HLIB_SESSION_KINDS; k++)
        if (g_session_key[k] && asset == g_session_region[k]) return 1;
    return 0;
}

int hlib_shim_check(const char *json, size_t len) {
    const char *e = json + len, *block = hlib_json_value(json, e, "enum_shim"), *be, *fac, *keys, *ke, *v, *p;
    int n = 0, same = 1;
    if (!block || *block != '{') return -1;
    be = hlib_json_end(block, e);
    fac = hlib_json_value(block, be, "factions");
    if (!fac || *fac != '{') return -1;
    keys = hlib_json_arr(fac, hlib_json_end(fac, be), "keys", &ke);
    for (p = keys; p && (p = hlib_json_elem(p, ke, &v)) != NULL; n++) {
        const char *k = hlib_faction_key(n);
        size_t kn = k ? strlen(k) : 0;
        if (*v != '"' || !k || v + 1 + kn >= ke || memcmp(v + 1, k, kn) || v[1 + kn] != '"') same = 0;
    }
    return same && n == g_nfaction ? 1 : 0;
}
