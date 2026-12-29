/* The live target check's counting, pure parts (layercount_logic.h). */
#include "layercount_logic.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int lcnt_stub(unsigned char *out, const void *counter, const void *target) {
    /* lock inc qword [rip+rel32] is 8 bytes: F0 48 FF 05 rel32; the rel32 counts from the end of the instruction */
    int64_t rel = (int64_t)((const unsigned char *)counter - (out + 8));
    if (rel < INT32_MIN || rel > INT32_MAX) return 0;
    int32_t rel32 = (int32_t)rel;
    memset(out, 0xCC, LCNT_STUB_BYTES);
    out[0] = 0xF0;
    out[1] = 0x48;
    out[2] = 0xFF;
    out[3] = 0x05;
    memcpy(out + 4, &rel32, sizeof(rel32));
    out[8] = 0xFF; /* jmp [rip+0] */
    out[9] = 0x25;
    out[10] = out[11] = out[12] = out[13] = 0;
    uintptr_t to = (uintptr_t)target;
    memcpy(out + 14, &to, sizeof(to));
    return 1;
}

int lcnt_judge_jump(const unsigned char *site, size_t n, const void *expected, uint64_t *landing) {
    static const unsigned char form[6] = {0xFF, 0x25, 0, 0, 0, 0};
    uint64_t to;
    if (landing) *landing = 0;
    if (!site || n < 14 || memcmp(site, form, sizeof(form)) != 0) return LCNT_CHANGED;
    memcpy(&to, site + 6, sizeof(to));
    if (to == (uint64_t)(uintptr_t)expected) return LCNT_OURS;
    if (landing) *landing = to;
    return LCNT_TAKEN;
}

const char *lcnt_state_name(int state) {
    static const char *const names[] = {"ours", "taken over", "changed", "not checked", "unreadable"};
    return state >= LCNT_OURS && state <= LCNT_UNREADABLE ? names[state] : "?";
}

/* a JSON string for s: a quote or backslash gets a backslash, a byte below 0x20 becomes \u00XX; writes at most cap bytes,
   returns the length it needs (the caller sizes the buffer with a first call of cap 0) */
static size_t put_text(char *out, size_t cap, const char *s) {
    static const char hex[] = "0123456789abcdef";
    size_t n = 0;
    if (n < cap) out[n] = '"';
    n++;
    for (; s && *s; s++) {
        unsigned char c = (unsigned char)*s;
        if (c == '"' || c == '\\') {
            if (n < cap) out[n] = '\\';
            n++;
            if (n < cap) out[n] = (char)c;
            n++;
        } else if (c < 0x20) {
            const char esc[6] = {'\\', 'u', '0', '0', hex[c >> 4], hex[c & 15]};
            for (int i = 0; i < 6; i++, n++)
                if (n < cap) out[n] = esc[i];
        } else {
            if (n < cap) out[n] = (char)c;
            n++;
        }
    }
    if (n < cap) out[n] = '"';
    return n + 1;
}
static void *(*s_realloc)(void *, size_t) = realloc;
void lcnt_set_realloc(void *(*fn)(void *, size_t)) { s_realloc = fn ? fn : realloc; }

typedef struct {
    char *text;
    size_t len, cap;
    int failed;
} Out;

static void add(Out *o, const char *s, size_t n) {
    if (o->failed) return;
    if (o->len + n + 1 > o->cap) {
        size_t cap = o->cap ? o->cap * 2 : 4096;
        while (cap < o->len + n + 1) cap *= 2;
        char *grown = (char *)s_realloc(o->text, cap);
        if (!grown) {
            o->failed = 1;
            return;
        }
        o->text = grown, o->cap = cap;
    }
    memcpy(o->text + o->len, s, n);
    o->len += n;
    o->text[o->len] = 0;
}

#define ADD(o, lit) add(o, lit, sizeof(lit) - 1)

static void add_string(Out *o, const char *s) {
    size_t need = put_text(NULL, 0, s);
    char *tmp = (char *)s_realloc(NULL, need + 1);
    if (!tmp) {
        o->failed = 1;
        return;
    }
    put_text(tmp, need, s);
    add(o, tmp, need);
    free(tmp);
}

static void add_num(Out *o, const char *key, unsigned long long v) {
    char buf[64];
    int n = snprintf(buf, sizeof(buf), "\"%s\":%llu", key, v);
    add(o, buf, (size_t)n);
}

static void add_counts(Out *o, const char *key, const uint64_t *values, const char *const *names, int n) {
    char buf[96];
    int first = 1;
    add_string(o, key);
    ADD(o, ":{");
    for (int i = 0; i < n; i++) {
        if (!values[i]) continue;
        if (!first) ADD(o, ",");
        first = 0;
        add_string(o, names[i]);
        ADD(o, ":");
        int len = snprintf(buf, sizeof(buf), "%llu", (unsigned long long)values[i]);
        add(o, buf, (size_t)len);
    }
    ADD(o, "}");
}

char *lcnt_report(const LcntHeader *h, const LcntRow *rows, int count, const LcntCounts *c, size_t *len) {
    Out o = {0};
    char buf[96];
    ADD(&o, "{\"schema\":1,\"mode\":\"live\",\"game\":");
    add_string(&o, h->game);
    ADD(&o, ",\"milestone\":");
    add_string(&o, h->milestone);
    ADD(&o, ",");
    add_num(&o, "pid", h->pid);
    ADD(&o, ",");
    add_num(&o, "ms", h->ms);
    ADD(&o, ",\"layers\":[");
    for (int i = 0; i < count; i++) {
        const LcntRow *r = &rows[i];
        if (i) ADD(&o, ",");
        ADD(&o, "\n{\"owner\":");
        add_string(&o, r->owner);
        ADD(&o, ",\"target\":");
        add_string(&o, r->target);
        ADD(&o, ",\"how\":");
        add_string(&o, r->how);
        ADD(&o, ",\"kind\":");
        add_string(&o, r->kind);
        ADD(&o, ",\"state\":");
        add_string(&o, lcnt_state_name(r->state));
        if (r->state == LCNT_TAKEN) {
            int n = snprintf(buf, sizeof(buf), ",\"landing\":\"0x%llX\"", (unsigned long long)r->landing);
            add(&o, buf, (size_t)n);
        }
        if (r->is_counted) {
            ADD(&o, ",");
            add_num(&o, "entered", r->entered);
            if (r->is_first) {
                ADD(&o, ",");
                add_num(&o, "forwarded", r->forwarded);
            }
        }
        ADD(&o, "}");
    }
        ADD(&o, "],");
    add_counts(&o, "hits", c->hits, c->hit_names, c->hit_count);
    ADD(&o, ",");
    add_counts(&o, "points", c->points, c->point_names, c->point_count);
    ADD(&o, "}\n");
    if (o.failed) {
        free(o.text);
        return NULL;
    }
    if (len) *len = o.len;
    return o.text;
}
