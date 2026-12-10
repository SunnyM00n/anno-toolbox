/* The live link's wire format, pure (livelink_logic.h): SHA-256 and the handshake's keyed hash, the frames and the
   small JSON reader. */
#include "utf8.h"
#include "livelink_logic.h"
#include "util.h"

#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* SHA-256 */

static const uint32_t K[64] = {
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5, 0xd807aa98,
    0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174, 0xe49b69c1, 0xefbe4786,
    0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da, 0x983e5152, 0xa831c66d, 0xb00327c8,
    0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967, 0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13,
    0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85, 0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819,
    0xd6990624, 0xf40e3585, 0x106aa070, 0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a,
    0x5b9cca4f, 0x682e6ff3, 0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7,
    0xc67178f2};

#define ROR(x, n) (((x) >> (n)) | ((x) << (32 - (n))))

static void sha_block(LLSha *s, const uint8_t *p) {
    uint32_t w[64], a, b, c, d, e, f, g, h;
    for (int i = 0; i < 16; i++)
        w[i] = (uint32_t)p[i * 4] << 24 | (uint32_t)p[i * 4 + 1] << 16 | (uint32_t)p[i * 4 + 2] << 8 | p[i * 4 + 3];
    for (int i = 16; i < 64; i++) {
        uint32_t s0 = ROR(w[i - 15], 7) ^ ROR(w[i - 15], 18) ^ (w[i - 15] >> 3);
        uint32_t s1 = ROR(w[i - 2], 17) ^ ROR(w[i - 2], 19) ^ (w[i - 2] >> 10);
        w[i] = w[i - 16] + s0 + w[i - 7] + s1;
    }
    a = s->h[0], b = s->h[1], c = s->h[2], d = s->h[3], e = s->h[4], f = s->h[5], g = s->h[6], h = s->h[7];
    for (int i = 0; i < 64; i++) {
        uint32_t t1 = h + (ROR(e, 6) ^ ROR(e, 11) ^ ROR(e, 25)) + ((e & f) ^ (~e & g)) + K[i] + w[i];
        uint32_t t2 = (ROR(a, 2) ^ ROR(a, 13) ^ ROR(a, 22)) + ((a & b) ^ (a & c) ^ (b & c));
        h = g, g = f, f = e, e = d + t1, d = c, c = b, b = a, a = t1 + t2;
    }
    s->h[0] += a, s->h[1] += b, s->h[2] += c, s->h[3] += d, s->h[4] += e, s->h[5] += f, s->h[6] += g, s->h[7] += h;
}

void ll_sha_init(LLSha *s) {
    static const uint32_t init[8] = {0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
                                     0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19};
    memcpy(s->h, init, sizeof init);
    s->n = 0;
    s->fill = 0;
}

void ll_sha_update(LLSha *s, const void *data, size_t n) {
    const uint8_t *p = (const uint8_t *)data;
    s->n += n;
    while (n) {
        size_t take = 64 - s->fill < n ? 64 - s->fill : n;
        memcpy(s->buf + s->fill, p, take);
        s->fill += take, p += take, n -= take;
        if (s->fill == 64) sha_block(s, s->buf), s->fill = 0;
    }
}

void ll_sha_final(LLSha *s, uint8_t out[32]) {
    uint64_t bits = s->n * 8;
    uint8_t pad = 0x80, zero = 0, len[8];
    ll_sha_update(s, &pad, 1);
    while (s->fill != 56) ll_sha_update(s, &zero, 1);
    for (int i = 0; i < 8; i++) len[i] = (uint8_t)(bits >> (56 - 8 * i));
    ll_sha_update(s, len, 8);
    for (int i = 0; i < 8; i++)
        out[i * 4] = (uint8_t)(s->h[i] >> 24), out[i * 4 + 1] = (uint8_t)(s->h[i] >> 16),
        out[i * 4 + 2] = (uint8_t)(s->h[i] >> 8), out[i * 4 + 3] = (uint8_t)s->h[i];
}

void ll_hmac_sha256(const void *key, size_t klen, const void *msg, size_t mlen, uint8_t out[32]) {
    uint8_t k[64] = {0}, ipad[64], opad[64], inner[32];
    LLSha s;
    if (klen > 64) ll_sha_init(&s), ll_sha_update(&s, key, klen), ll_sha_final(&s, k);
    else memcpy(k, key, klen);
    for (int i = 0; i < 64; i++) ipad[i] = k[i] ^ 0x36, opad[i] = k[i] ^ 0x5c;
    ll_sha_init(&s), ll_sha_update(&s, ipad, 64), ll_sha_update(&s, msg, mlen), ll_sha_final(&s, inner);
    ll_sha_init(&s), ll_sha_update(&s, opad, 64), ll_sha_update(&s, inner, 32), ll_sha_final(&s, out);
}

void ll_hex(const uint8_t *in, size_t n, char *out) {
    static const char d[] = "0123456789abcdef";
    for (size_t i = 0; i < n; i++) out[i * 2] = d[in[i] >> 4], out[i * 2 + 1] = d[in[i] & 15];
    out[n * 2] = 0;
}

void ll_proof(const char *token, const char *purpose, const char *value, char out[65]) {
    char msg[256];
    uint8_t mac[32];
    int n = snprintf(msg, sizeof msg, "%s:%s", purpose, value);
    if (n < 0 || n >= (int)sizeof msg) n = (int)sizeof msg - 1;
    ll_hmac_sha256(token, strlen(token), msg, (size_t)n, mac);
    ll_hex(mac, 32, out);
}

int ll_proof_ok(const char *token, const char *purpose, const char *value, const char *given) {
    char want[65];
    unsigned diff = 0;
    ll_proof(token, purpose, value, want);
    if (!given || strlen(given) != 64) return 0;
    for (int i = 0; i < 64; i++) {
        char c = given[i];
        if (c >= 'A' && c <= 'F') c = (char)(c - 'A' + 'a');
        diff |= (unsigned)(c ^ want[i]);
    }
    return diff == 0;
}

/* frames */

void ll_inbuf_init(LLInbuf *b) { b->data = NULL, b->n = b->cap = 0; }
void ll_inbuf_free(LLInbuf *b) {
    free(b->data);
    ll_inbuf_init(b);
}

int ll_inbuf_feed(LLInbuf *b, const void *data, size_t n) {
    if (b->n + n > b->cap) {
        size_t cap = b->cap ? b->cap : 4096;
        uint8_t *grown;
        while (cap < b->n + n) cap *= 2;
        if (cap > (size_t)LL_REQ_MAX * 2 + 8192) return 0; /* a peer that sends no end to a frame */
        grown = (uint8_t *)realloc(b->data, cap);
        if (!grown) return 0;
        b->data = grown, b->cap = cap;
    }
    memcpy(b->data + b->n, data, n);
    b->n += n;
    return 1;
}

int ll_inbuf_next(LLInbuf *b, char *out, size_t cap, size_t *len) {
    uint32_t size;
    if (b->n < 4) return 0;
    size = (uint32_t)b->data[0] | (uint32_t)b->data[1] << 8 | (uint32_t)b->data[2] << 16 | (uint32_t)b->data[3] << 24;
    if (size > LL_REQ_MAX || size + 1 > cap) return -1;
    if (b->n < 4 + (size_t)size) return 0;
    memcpy(out, b->data + 4, size);
    out[size] = 0;
    *len = size;
    memmove(b->data, b->data + 4 + size, b->n - 4 - size);
    b->n -= 4 + size;
    return 1;
}

size_t ll_frame_wrap(const char *json, size_t len, uint8_t *out, size_t cap) {
    if (len > LL_MAX_FRAME || cap < len + 4) return 0;
    out[0] = (uint8_t)len, out[1] = (uint8_t)(len >> 8), out[2] = (uint8_t)(len >> 16), out[3] = (uint8_t)(len >> 24);
    memcpy(out + 4, json, len);
    return len + 4;
}

/* JSON */

typedef struct {
    const char *s;
    size_t len, pos;
    LLTok *tok;
    int max, n, depth;
} JP;

static void ws(JP *p) {
    while (p->pos < p->len && (p->s[p->pos] == ' ' || p->s[p->pos] == '\t' || p->s[p->pos] == '\r' || p->s[p->pos] == '\n'))
        p->pos++;
}

static int add(JP *p, int type, size_t start) {
    if (p->n >= p->max) return -1;
    p->tok[p->n].type = type, p->tok[p->n].start = (int)start, p->tok[p->n].end = (int)start, p->tok[p->n].size = 0;
    return p->n++;
}

/* strchr alone also finds the set's own end: a NUL byte */
static int one_of(char c, const char *set) { return c && strchr(set, c); }

static int jstring(JP *p) {
    size_t start = p->pos + 1;
    p->pos++;
    while (p->pos < p->len) {
        unsigned char c = (unsigned char)p->s[p->pos];
        if (c == '"') {
            int t = add(p, LLJ_STR, start);
            if (t < 0) return -1;
            p->tok[t].end = (int)p->pos;
            p->pos++;
            return t;
        }
        if (c < 0x20) return -1;
        if (c == '\\') {
            p->pos++;
            if (p->pos >= p->len) return -1;
            if (p->s[p->pos] == 'u') {
                if (p->pos + 4 >= p->len) return -1;
                for (int i = 1; i <= 4; i++)
                    if (!one_of(p->s[p->pos + (size_t)i], "0123456789abcdefABCDEF")) return -1;
                p->pos += 4;
            }
        }
        p->pos++;
    }
    return -1;
}

static int jvalue(JP *p);

static int jcontainer(JP *p, int type, char close) {
    int t = add(p, type, p->pos);
    if (t < 0 || p->depth >= 8) return -1;
    p->depth++;
    p->pos++;
    ws(p);
    if (p->pos < p->len && p->s[p->pos] == close) {
        p->pos++;
    } else {
        for (;;) {
            ws(p);
            if (type == LLJ_OBJ) {
                int k;
                if (p->pos >= p->len || p->s[p->pos] != '"' || (k = jstring(p)) < 0) return -1;
                ws(p);
                if (p->pos >= p->len || p->s[p->pos] != ':') return -1;
                p->pos++, p->tok[k].size = 1;
            }
            if (jvalue(p) < 0) return -1;
            p->tok[t].size++;
            ws(p);
            if (p->pos >= p->len) return -1;
            if (p->s[p->pos] == ',') {
                p->pos++;
                continue;
            }
            if (p->s[p->pos] != close) return -1;
            p->pos++;
            break;
        }
    }
    p->tok[t].end = (int)p->pos;
    p->depth--;
    return t;
}

static int jvalue(JP *p) {
    char c;
    size_t start;
    int t;
    ws(p);
    if (p->pos >= p->len) return -1;
    c = p->s[p->pos], start = p->pos;
    if (c == '{') return jcontainer(p, LLJ_OBJ, '}');
    if (c == '[') return jcontainer(p, LLJ_ARR, ']');
    if (c == '"') return jstring(p);
    if (p->len - start >= 4 && !strncmp(p->s + start, "true", 4)) {
        t = add(p, LLJ_BOOL, start), p->pos += 4;
    } else if (p->len - start >= 5 && !strncmp(p->s + start, "false", 5)) {
        t = add(p, LLJ_BOOL, start), p->pos += 5;
    } else if (p->len - start >= 4 && !strncmp(p->s + start, "null", 4)) {
        t = add(p, LLJ_NULL, start), p->pos += 4;
    } else if (c == '-' || (c >= '0' && c <= '9')) {
        t = add(p, LLJ_NUM, start);
        while (p->pos < p->len && one_of(p->s[p->pos], "+-0123456789.eE")) p->pos++;
    } else {
        return -1;
    }
    if (t >= 0) p->tok[t].end = (int)p->pos;
    return t;
}

int ll_json_parse(const char *s, size_t len, LLTok *tok, int max) {
    JP p = {s, len, 0, tok, max, 0, 0};
    if (jvalue(&p) < 0) return -1;
    ws(&p);
    return p.pos == len ? p.n : -1;
}

static int hexval(char c) {
    c = (char)(c | 0x20);
    return c >= 'a' ? c - 'a' + 10 : c - '0';
}

int ll_json_string(const char *s, const LLTok *t, char *out, int cap) {
    int n = 0;
    if (t->type != LLJ_STR) return 0;
    for (int i = t->start; i < t->end; i++) {
        unsigned char c = (unsigned char)s[i];
        char v = (char)c;
        if (c >= 0x80 || c < 0x20) return 0;
        if (c == '\\') {
            c = (unsigned char)s[++i];
            if (c == 'u') {
                unsigned code = 0;
                for (int k = 1; k <= 4; k++) code = code * 16 + (unsigned)hexval(s[i + k]);
                i += 4;
                if (code == 0 || code >= 0x80) return 0;
                v = (char)code;
            } else if (c == 'n') v = '\n';
            else if (c == 't') v = '\t';
            else if (c == 'r') v = '\r';
            else if (c == 'b') v = '\b';
            else if (c == 'f') v = '\f';
            else if (c == '"' || c == '\\' || c == '/') v = (char)c;
            else return 0;
        }
        if (n + 1 >= cap) return 0;
        out[n++] = v;
    }
    out[n] = 0;
    return 1;
}

int ll_json_escape(const char *in, char *out, size_t cap) {
    size_t n = 0, len = strlen(in);
    for (size_t i = 0; i < len; i++) {
        unsigned char c = (unsigned char)in[i];
        char tmp[8];
        const char *add_s = tmp;
        size_t wide = c >= 0x80 ? hlib_utf8_len((const unsigned char *)in, i, len) : 0;
        if (wide) memcpy(tmp, in + i, wide), tmp[wide] = 0, i += wide - 1;
        else if (c >= 0x80) add_s = "\\ufffd"; /* a broken sequence: the client reads frames strictly */
        else if (c == '"') add_s = "\\\"";
        else if (c == '\\') add_s = "\\\\";
        else if (c == '\n') add_s = "\\n";
        else if (c == '\r') add_s = "\\r";
        else if (c == '\t') add_s = "\\t";
        else if (c < 0x20) snprintf(tmp, sizeof tmp, "\\u%04x", c);
        else tmp[0] = (char)c, tmp[1] = 0;
        size_t k = strlen(add_s);
        if (n + k + 1 > cap) return -1;
        memcpy(out + n, add_s, k);
        n += k;
    }
    if (n + 1 > cap) return -1;
    out[n] = 0;
    return (int)n;
}
