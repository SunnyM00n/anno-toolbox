/* The growing table and the save blocks' byte writer and reader, pure (util.h). Start at hlib_buf_put and hlib_rd_get. */
#include "util.h"
#include <stdlib.h>
#include <string.h>

int hlib_grow(void **p, int *cap, int need, size_t size) {
    if (need <= *cap) return 1;
    int c = *cap ? *cap * 2 : 32;
    while (c < need) c *= 2;
    void *q = realloc(*p, size * (size_t)c);
    if (!q) return 0;
    *p = q;
    *cap = c;
    return 1;
}

void hlib_buf_put(HlibBuf *b, const void *d, size_t n) {
    if (b->bad) return;
    if (b->n + n > b->cap) {
        size_t c = b->cap ? b->cap * 2 : 256;
        while (c < b->n + n) c *= 2;
        uint8_t *q = (uint8_t *)realloc(b->p, c);
        if (!q) {
            b->bad = 1;
            return;
        }
        b->p = q;
        b->cap = c;
    }
    memcpy(b->p + b->n, d, n);
    b->n += n;
}

uint8_t *hlib_buf_done(HlibBuf *b, size_t *len) {
    if (b->bad) {
        free(b->p);
        return NULL;
    }
    *len = b->n;
    return b->p;
}

const uint8_t *hlib_rd_take(HlibRd *r, size_t n) {
    if (r->bad || n > r->n - r->at) {
        r->bad = 1;
        return NULL;
    }
    r->at += n;
    return r->p + r->at - n;
}

void hlib_rd_get(HlibRd *r, void *d, size_t n) {
    const uint8_t *s = hlib_rd_take(r, n);
    if (s) memcpy(d, s, n);
    else memset(d, 0, n);
}

uint32_t hlib_rd_u32(HlibRd *r) {
    uint32_t v;
    hlib_rd_get(r, &v, 4);
    return v;
}

void hlib_buf_rec(HlibBuf *b, uint16_t tag, const void *payload, uint16_t len) {
    hlib_buf_put(b, &tag, 2);
    hlib_buf_put(b, &len, 2);
    hlib_buf_put(b, payload, len);
}

int hlib_rec_next(const uint8_t *b, size_t len, size_t *at, uint16_t *tag, uint16_t *n, const uint8_t **q) {
    if (*at >= len) return 0;
    if (*at + 4 > len) return -1;
    memcpy(tag, b + *at, 2);
    memcpy(n, b + *at + 2, 2);
    *at += 4;
    if (*n > len - *at) return -1;
    *q = b + *at;
    *at += *n;
    return 1;
}

int hlib_rd_head(HlibRd *r, uint32_t magic, uint32_t version, uint32_t *count) {
    uint32_t m = hlib_rd_u32(r), v = version ? hlib_rd_u32(r) : 0, n = count ? hlib_rd_u32(r) : 0;
    if (r->bad || m != magic || v != version) return 0;
    if (count) *count = n;
    return 1;
}
