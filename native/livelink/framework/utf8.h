/* UTF-8 for what leaves the library: the live link's client reads every frame strictly, and the texts come from files
   and from the engine in whatever encoding they have. Pure. Start at hlib_utf8_len. */
#ifndef HLIB_UTF8_H
#define HLIB_UTF8_H

#include <stddef.h>

/* How many bytes the well-formed sequence at s[i] takes (k bytes in all), 0 for an ASCII byte and for a stray,
   overlong, surrogate or cut one. */
static __inline size_t hlib_utf8_len(const unsigned char *s, size_t i, size_t k) {
    unsigned char c = s[i];
    size_t n = c >= 0xC2 && c <= 0xDF ? 2 : c >= 0xE0 && c <= 0xEF ? 3 : c >= 0xF0 && c <= 0xF4 ? 4 : 0;
    if (!n || i + n > k) return 0;
    for (size_t j = 1; j < n; j++)
        if ((s[i + j] & 0xC0) != 0x80) return 0;
    if ((c == 0xE0 && s[i + 1] < 0xA0) || (c == 0xED && s[i + 1] >= 0xA0)) return 0;
    if ((c == 0xF0 && s[i + 1] < 0x90) || (c == 0xF4 && s[i + 1] >= 0x90)) return 0;
    return n;
}

/* How many of the first n bytes of a text to keep so that the cut does not fall inside a sequence. */
static __inline size_t hlib_utf8_cut(const char *s, size_t n) {
    size_t i = n;
    while (i && n - i < 3 && ((unsigned char)s[i - 1] & 0xC0) == 0x80) i--;
    if (!i) return n;
    unsigned char lead = (unsigned char)s[i - 1];
    size_t need = lead >= 0xF0 ? 4 : lead >= 0xE0 ? 3 : lead >= 0xC0 ? 2 : 1;
    return need > n - i + 1 ? i - 1 : n;
}

/* 1 when all n bytes read as UTF-8 */
static __inline int hlib_utf8_valid(const char *s, size_t n) {
    for (size_t i = 0; i < n;) {
        size_t k = (unsigned char)s[i] < 0x80 ? 1 : hlib_utf8_len((const unsigned char *)s, i, n);
        if (!k) return 0;
        i += k;
    }
    return 1;
}

#endif
