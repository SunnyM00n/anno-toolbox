/* Paths and short texts, pure (util.h): UTF-16 runs of the engine, the last path part, FNV hashes and the cut of a
   long log text into pieces. Start at hlib_tail. */
#include "util.h"
#include <string.h>

int hlib_u16_to_ascii(const uint16_t *p, size_t n, char *out, int cap) {
    int i = 0;
    for (; i < cap - 1 && (size_t)i < n && p[i]; i++) out[i] = (char)(p[i] < 128 ? p[i] : '?');
    out[i] = 0;
    return i;
}

static uint16_t low(uint16_t c) {
    if (c == '\\') c = '/';
    if (c >= 'A' && c <= 'Z') c += 32;
    return c;
}

int hlib_u16_path_eq(const uint16_t *p, size_t n, const uint16_t *cstr) {
    size_t k = 0;
    for (; k < n && cstr[k]; k++)
        if (low(p[k]) != low(cstr[k])) return 0;
    return k == n && !cstr[k];
}

const char *hlib_tail(const char *p) {
    const char *t = p;
    for (; *p; p++)
        if (*p == '/' || *p == '\\') t = p + 1;
    return t;
}

uint32_t hlib_fnv1a_u32(uint32_t seed, uint32_t value) {
    uint32_t h = HLIB_FNV_OFFSET ^ seed;
    for (int i = 0; i < 4; i++) h = hlib_fnv1a_word(h, (value >> (i * 8)) & 0xff);
    return h;
}

uint32_t hlib_fnv1a_text(const char *s) {
    return hlib_fnv1a_bytes(HLIB_FNV_OFFSET, s, s ? strlen(s) : 0);
}

int hlib_text_piece(const char *text, int max) {
    int n = 0, cut = 0;
    while (text[n] && n < max) {
        if (text[n] == ' ') cut = n + 1;
        n++;
    }
    return !text[n] || !cut ? n : cut;
}

int hlib_u16_path_has(const uint16_t *s, size_t n, const char *dir) {
    const size_t m = strlen(dir);
    for (size_t at = 0; s && at + m <= n; at++) {
        size_t k = 0;
        for (; k < m; k++) {
            uint16_t c = s[at + k];
            if (c == '\\') c = '/';
            if (c >= 'A' && c <= 'Z') c = (uint16_t)(c + ('a' - 'A'));
            if (c != (uint16_t)dir[k]) break;
        }
        if (k == m) return 1;
    }
    return 0;
}
