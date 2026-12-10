/* util.h's readers of text: the XML and JSON scanners of the mods' files, the marker lookups and the scan of our
   assets' names. Pure. */
#include "util.h"
#include <stdlib.h>
#include <string.h>

/* text scanning */
const char *hlib_find(const char *p, const char *end, const char *s) {
    size_t n = strlen(s);
    for (; p && p + n <= end; p++)
        if (*p == *s && memcmp(p, s, n) == 0) return p;
    return NULL;
}

int hlib_xml_span(const char *p, const char *end, const char *tag, const char **b, const char **e) {
    char open[64], close[64];
    size_t n = strlen(tag);
    if (n > 60) return 0;
    open[0] = '<';
    memcpy(open + 1, tag, n);
    open[n + 1] = '>';
    open[n + 2] = 0;
    close[0] = '<';
    close[1] = '/';
    memcpy(close + 2, tag, n);
    close[n + 2] = '>';
    close[n + 3] = 0;
    const char *o = hlib_find(p, end, open);
    const char *c = o ? hlib_find(o + n + 2, end, close) : NULL;
    if (!c) return 0;
    *b = o + n + 2;
    *e = c;
    return 1;
}

int hlib_xml_nested(const char *p, const char *e, const char *tag, const char **b, const char **ie, const char **after) {
    char open[64], close[64];
    size_t n = strlen(tag);
    if (n > 56) return 0;
    hlib_format(open, sizeof(open), "<%s>", tag);
    hlib_format(close, sizeof(close), "</%s>", tag);
    const char *o = hlib_find(p, e, open);
    if (!o) return 0;
    const char *q = o + n + 2;
    int depth = 1;
    while (depth > 0) {
        const char *c = hlib_find(q, e, close), *d = hlib_find(q, c ? c : e, open);
        if (!c) return 0;
        if (d) {
            depth++;
            q = d + n + 2;
        } else {
            depth--;
            if (depth == 0) {
                *b = o + n + 2;
                *ie = c;
                if (after) *after = c + n + 3;
                return 1;
            }
            q = c + n + 3;
        }
    }
    return 0;
}

long long hlib_xml_int(const char *b, const char *e) {
    long long v = 0;
    int neg = 0;
    while (b < e && (*b == ' ' || *b == '\n' || *b == '\r' || *b == '\t')) b++;
    if (b < e && *b == '-') neg = 1, b++;
    while (b < e && *b >= '0' && *b <= '9') v = v * 10 + (*b++ - '0');
    return neg ? -v : v;
}

long long hlib_xml_num(const char *p, const char *e, const char *tag, long long dflt) {
    const char *b, *te;
    return hlib_xml_span(p, e, tag, &b, &te) ? hlib_xml_int(b, te) : dflt;
}

int hlib_xml_item(const char **p, const char *e, const char **b, const char **ie) {
    if (!*p || !hlib_xml_span(*p, e, "Item", b, ie)) return 0;
    *p = *ie + 7;
    return 1;
}

/* one element of [p, end) at its top level (not inside another one there), by its name of n characters */
static int xml_child(const char *p, const char *end, const char *tag, size_t n, const char **b, const char **e) {
    int depth = 0;
    const char *open = NULL;
    for (const char *q = p; q && q < end;) {
        const char *lt = memchr(q, '<', (size_t)(end - q)), *gt = lt ? memchr(lt, '>', (size_t)(end - lt)) : NULL;
        if (!gt) return 0;
        if (end - lt >= 4 && !memcmp(lt, "<!--", 4)) { /* a comment may hold a '>' */
            q = hlib_find(lt + 4, end, "-->");
            q = q ? q + 3 : NULL;
            continue;
        }
        if (lt[1] == '/') {
            if (--depth < 0) return 0;
            if (open && !depth) {
                *b = open, *e = lt;
                return 1;
            }
        } else if (lt[1] != '?' && lt[1] != '!' && gt[-1] != '/') { /* not a declaration, not an empty element */
            const char *name = lt + 1;
            if (!depth && (size_t)(gt - name) >= n && !memcmp(name, tag, n) && (name[n] == '>' || name[n] == ' '))
                open = gt + 1;
            depth++;
        }
        q = gt + 1;
    }
    return 0;
}

int hlib_xml_path(const char *p, const char *end, const char *path, const char **b, const char **e) {
    const char *at = p, *stop = end;
    for (const char *seg = path; seg && *seg;) {
        const char *slash = strchr(seg, '/');
        size_t n = slash ? (size_t)(slash - seg) : strlen(seg);
        if (!n || !xml_child(at, stop, seg, n, &at, &stop)) return 0;
        seg = slash ? slash + 1 : NULL;
    }
    if (at == p && stop == end) return 0; /* an empty path names no element */
    *b = at, *e = stop;
    return 1;
}

uint32_t hlib_guid_before(const char *start, const char *p, int window) {
    for (const char *q = p; q >= start && p - q < window; q--)
        if (q[0] == 'G' && memcmp(q, "GUID=\"", 6) == 0) return (uint32_t)strtoul(q + 6, NULL, 10);
    return 0;
}

const void *hlib_by_guid(const void *sorted, int n, size_t stride, uint32_t guid) {
    const unsigned char *b = (const unsigned char *)sorted;
    int lo = 0, hi = n - 1;
    while (lo <= hi) {
        int mid = (lo + hi) / 2;
        uint32_t g;
        memcpy(&g, b + (size_t)mid * stride, 4);
        if (g == guid) return b + (size_t)mid * stride;
        if (g < guid)
            lo = mid + 1;
        else
            hi = mid - 1;
    }
    return NULL;
}

static const char *skip_space(const char *p, const char *end);

const char *hlib_json_value(const char *p, const char *e, const char *key) {
    char k[64];
    int n = hlib_format(k, sizeof(k), "\"%s\"", key);
    const char *q = n > 0 && n < (int)sizeof(k) - 1 ? hlib_find(p, e, k) : NULL;
    if (!q) return NULL;
    q = skip_space(q + n, e);
    return q < e && *q == ':' ? skip_space(q + 1, e) : NULL;
}

int hlib_json_has(const char *text, const char *key) {
    char k[64];
    int n = hlib_format(k, sizeof(k), "\"%s\"", key);
    return n > 0 && n < (int)sizeof(k) - 1 && strstr(text, k) != NULL;
}

const char *hlib_json_end(const char *p, const char *e) {
    int depth = 0;
    for (; p < e; p++) {
        if (*p == '"') {
            for (p++; p < e && *p != '"'; p++)
                if (*p == '\\') p++;
            if (!depth) return p < e ? p + 1 : e;
        } else if (*p == '{' || *p == '[') {
            depth++;
        } else if (*p == '}' || *p == ']') {
            if (--depth <= 0) return depth < 0 ? p : p + 1;
        } else if (!depth && (*p == ',' || *p == '\n')) {
            return p;
        }
    }
    return e;
}

const char *hlib_json_next(const char *p, const char *e, char *key, int cap, const char **value) {
    while (p < e && (*p == '{' || *p == ',' || *p == ' ' || *p == '\n' || *p == '\r' || *p == '\t')) p++;
    if (p >= e || *p != '"') return NULL;
    int n = 0;
    for (p++; p < e && *p != '"'; p++)
        if (n < cap - 1) key[n++] = *p;
    key[n] = 0;
    p = skip_space(p + 1, e);
    if (p >= e || *p != ':') return NULL;
    *value = skip_space(p + 1, e);
    return hlib_json_end(*value, e);
}

long long hlib_json_int(const char *p, const char *e) {
    long long v = 0;
    int neg = p && p < e && *p == '-';
    if (neg) p++;
    while (p && p < e && *p >= '0' && *p <= '9') v = v * 10 + (*p++ - '0');
    return neg ? -v : v;
}

const char *hlib_json_ws(const char *p, const char *e) {
    while (p < e && (*p == ' ' || *p == '\n' || *p == '\r' || *p == '\t')) p++;
    return p;
}

const char *hlib_json_elem(const char *p, const char *e, const char **v) {
    p = hlib_json_ws(p, e);
    if (p < e && (*p == '[' || *p == ',')) p = hlib_json_ws(p + 1, e);
    if (p >= e || *p == ']') return NULL;
    *v = p;
    return hlib_json_end(p, e);
}

long long hlib_json_num(const char *obj, const char *e, const char *key, long long dflt) {
    const char *v = hlib_json_value(obj, e, key);
    return v && (*v == '-' || (*v >= '0' && *v <= '9')) ? hlib_json_int(v, e) : dflt;
}

void hlib_json_str(const char *obj, const char *e, const char *key, char *out, int cap) {
    const char *v = hlib_json_value(obj, e, key);
    int n = 0;
    out[0] = 0;
    if (!v || v >= e || *v != '"') return;
    for (v++; v < e && *v != '"'; v++)
        if (n < cap - 1) out[n++] = *v;
    out[n] = 0;
}

const char *hlib_json_arr(const char *obj, const char *e, const char *key, const char **end) {
    const char *v = hlib_json_value(obj, e, key);
    if (!v || *v != '[') return NULL;
    *end = hlib_json_end(v, e);
    return v;
}

int hlib_json_ints(const char *v, const char *e, int *out, int max) {
    const char *x, *p = v;
    int n = 0;
    while (v && *v == '[' && (p = hlib_json_elem(p, e, &x)) != NULL && n < max) out[n++] = (int)hlib_json_int(x, e);
    return n;
}

static const char *skip_space(const char *p, const char *end) {
    while (p < end && (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n')) p++;
    return p;
}

static int starts_at(const char *p, const char *end, const char *lit) {
    for (; *lit; lit++, p++)
        if (p >= end || *p != *lit) return 0;
    return 1;
}

static uint32_t digits_at(const char *p, const char *end, const char **after) {
    uint64_t v = 0;
    const char *q = p;
    while (q < end && *q >= '0' && *q <= '9' && v < 4294967296ULL) v = v * 10 + (uint64_t)(*q++ - '0');
    *after = q;
    return q == p || v > 4294967295ULL ? 0 : (uint32_t)v;
}

uint32_t hlib_name_source(const char *name, const char *prefix) {
    const char *end = name + 64, *after;
    if (!starts_at(name, end, prefix)) return 0;
    uint32_t v = digits_at(name + strlen(prefix), end, &after);
    return v && after < end && *after == '_' ? v : 0;
}

int hlib_scan_sources(const char *text, size_t len, const char *prefix, HlibSourcePair *out, int max) {
    const char *end = text + len, *p = text, *after;
    int n = 0;
    while (n < max && (p = (const char *)memchr(p, '<', (size_t)(end - p))) != NULL) {
        if (!starts_at(p, end, "<GUID>")) {
            p++;
            continue;
        }
        uint32_t ours = digits_at(p + 6, end, &after);
        p = after;
        if (!ours || !starts_at(p, end, "</GUID>")) continue;
        p = skip_space(p + 7, end);
        if (!starts_at(p, end, "<Name>")) continue;
        uint32_t source = hlib_name_source(p + 6, prefix);
        if (source) {
            out[n].ours = ours;
            out[n].source = source;
            n++;
        }
    }
    return n;
}
