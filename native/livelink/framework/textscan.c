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

int hlib_pools_scan(HlibPools *ps, const char *xml, size_t len) {
    static const char head[] = "<Template>AssetPool</Template>";
    const char *end = xml + len, *p = xml;
    int added = 0;
    while ((p = hlib_find(p, end, head)) != NULL) {
        const char *ae = hlib_asset_end(p, end), *gb, *ge, *lb, *le, *q;
        p += sizeof(head) - 1;
        if (!hlib_xml_span(p, ae, "GUID", &gb, &ge) || !hlib_xml_span(p, ae, "AssetList", &lb, &le)) continue;
        uint32_t guid = (uint32_t)hlib_json_int(gb, ge);
        if (!guid || hlib_pool_find(ps, guid)) continue;
        int n = 0;
        for (q = lb; (q = hlib_find(q, le, "<Asset>")) != NULL; q += 7) n++;
        if (ps->n == ps->cap) {
            int cap = ps->cap ? ps->cap * 2 : 64;
            HlibPool *grown = (HlibPool *)realloc(ps->pool, sizeof(HlibPool) * (size_t)cap);
            if (!grown) return added;
            ps->pool = grown, ps->cap = cap;
        }
        HlibPool *pl = &ps->pool[ps->n];
        pl->guid = guid;
        pl->n = 0;
        pl->member = (uint32_t *)malloc(sizeof(uint32_t) * (size_t)(n ? n : 1));
        if (!pl->member) return added;
        for (q = lb; (q = hlib_find(q, le, "<Asset>")) != NULL; q += 7) {
            uint32_t m = (uint32_t)hlib_json_int(q + 7, le);
            if (m) pl->member[pl->n++] = m;
        }
        ps->n++, added++;
    }
    return added;
}

const HlibPool *hlib_pool_find(const HlibPools *ps, uint32_t guid) {
    for (int i = 0; guid && i < ps->n; i++)
        if (ps->pool[i].guid == guid) return &ps->pool[i];
    return NULL;
}

static void expand_into(const HlibPools *ps, uint32_t guid, int depth, uint32_t *out, int max, int *n, uint32_t *seen, int max_seen,
                        int *nseen) {
    const HlibPool *pl = hlib_pool_find(ps, guid);
    if (!pl) {
        if (*n < max) out[(*n)++] = guid;
        return;
    }
    if (seen && *nseen < max_seen) seen[(*nseen)++] = guid;
    for (int i = 0; i < pl->n; i++) {
        if (depth >= 1 && hlib_pool_find(ps, pl->member[i])) { /* deeper than one level: a name, not opened */
            if (seen && *nseen < max_seen) seen[(*nseen)++] = pl->member[i];
            continue;
        }
        expand_into(ps, pl->member[i], depth + 1, out, max, n, seen, max_seen, nseen);
    }
}

int hlib_pool_expand(const HlibPools *ps, uint32_t guid, uint32_t *out, int max, uint32_t *pools_seen, int max_seen, int *nseen) {
    int n = 0, ns = 0;
    expand_into(ps, guid, 0, out, max, &n, pools_seen, max_seen, nseen ? nseen : &ns);
    return n;
}

void hlib_pools_free(HlibPools *ps) {
    for (int i = 0; i < ps->n; i++) free(ps->pool[i].member);
    free(ps->pool);
    memset(ps, 0, sizeof(*ps));
}

static int span_add(HlibListSpans *s, const char *b, const char *e) {
    if (s->n == s->cap) {
        int cap = s->cap ? s->cap * 2 : 64;
        const char **nb = (const char **)realloc((void *)s->b, sizeof(char *) * (size_t)cap);
        if (!nb) return 0;
        s->b = nb;
        const char **ne = (const char **)realloc((void *)s->e, sizeof(char *) * (size_t)cap);
        if (!ne) return 0;
        s->e = ne, s->cap = cap;
    }
    s->b[s->n] = b, s->e[s->n] = e, s->n++;
    return 1;
}

int hlib_list_spans_scan(HlibListSpans *s, const char *xml, size_t len) {
    static const char open[] = "<AssetList>", close[] = "</AssetList>";
    const char *end = xml + len, *p = xml, *from = NULL;
    memset(s, 0, sizeof(*s));
    while ((p = (const char *)memchr(p, '<', (size_t)(end - p))) != NULL) {
        if (end - p >= 12 && !memcmp(p, close, 12)) {
            if (from && !span_add(s, from, p + 12)) return hlib_list_spans_free(s), -1;
            from = NULL;
            p += 12;
        } else if (end - p >= 11 && !memcmp(p, open, 11)) {
            if (!from) from = p + 11; /* an opening tag inside a list changes nothing */
            p += 11;
        } else {
            p++;
        }
    }
    if (from && !span_add(s, from, end)) return hlib_list_spans_free(s), -1;
    return s->n;
}

int hlib_list_spans_in(const HlibListSpans *s, const char *p) {
    int lo = 0, hi = s->n - 1;
    while (lo <= hi) {
        int mid = (lo + hi) / 2;
        if (p < s->b[mid])
            hi = mid - 1;
        else if (p >= s->e[mid])
            lo = mid + 1;
        else
            return 1;
    }
    return 0;
}

void hlib_list_spans_free(HlibListSpans *s) {
    free((void *)s->b);
    free((void *)s->e);
    memset(s, 0, sizeof(*s));
}

const char *hlib_asset_end(const char *p, const char *end) {
    static const char next[] = "<Asset><Template>";
    const char *stop = hlib_find(p + 1, end, next), *op = hlib_find(p + 1, end, "</ModOp>");
    return stop && (!op || stop < op) ? stop : op ? op : end;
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

int hlib_xml_double(const char *p, const char *end, const char *tag, double *out) {
    const char *b, *e;
    char buf[48];
    if (!hlib_xml_span(p, end, tag, &b, &e) || e - b > 40) return 0;
    memcpy(buf, b, (size_t)(e - b));
    buf[e - b] = 0;
    const char *stop;
    double v = hlib_strtod(buf, &stop);
    if (stop == buf) return 0;
    *out = v;
    return 1;
}

int hlib_xml_text(const char *p, const char *end, const char *tag, char *out, int cap) {
    const char *b, *e;
    if (!hlib_xml_span(p, end, tag, &b, &e) || e - b >= cap) return 0;
    memcpy(out, b, (size_t)(e - b));
    out[e - b] = 0;
    return 1;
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

uint32_t hlib_asset_guid(const char *start, const char *p, int window) {
    for (const char *q = p; q >= start && p - q < window; q--) {
        if (q[0] != '<') continue;
        if (memcmp(q, "</Asset>", 8) == 0) return 0; /* the block is past an asset's end: in none */
        if (memcmp(q, "<Asset", 6) != 0 || (q[6] != '>' && q[6] != ' ' && q[6] != '\t' && q[6] != '\r' && q[6] != '\n')) continue;
        const char *g = hlib_find(q, p, "<GUID>");
        return g ? (uint32_t)strtoul(g + 6, NULL, 10) : 0;
    }
    return 0;
}

uint32_t hlib_block_guid(const char *start, const char *p) {
    uint32_t guid = hlib_asset_guid(start, p, HLIB_ASSET_WINDOW);
    return guid ? guid : hlib_guid_before(start, p, 400); /* the ModOp fallback: removed at the B2 switch */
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
    if (p >= e || *p == ']' || *p == '}') return NULL; /* a stray close of the object ends the walk: it never moves on */
    *v = p;
    return hlib_json_end(p, e);
}

long long hlib_json_num(const char *obj, const char *e, const char *key, long long dflt) {
    const char *v = hlib_json_value(obj, e, key);
    if (v && e - v >= 4 && !strncmp(v, "true", 4)) return 1; /* a JSON boolean is a number here, not the default */
    if (v && e - v >= 5 && !strncmp(v, "false", 5)) return 0;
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

int hlib_json_name(const char *obj, const char *e, const char *key, char *out, int cap) {
    const char *v = hlib_json_value(obj, e, key), *q;
    out[0] = 0;
    if (!v || v >= e || *v != '"') return 0;
    for (q = v + 1; q < e && *q != '"'; q++) {
    }
    if (q >= e) return 0; /* the text stopped before the closing quote: a cut name would be another name */
    size_t n = (size_t)(q - (v + 1));
    if (!n || n >= (size_t)cap) return 0;
    for (const char *c = v + 1; c < q; c++)
        if (!((*c >= 'a' && *c <= 'z') || (*c >= 'A' && *c <= 'Z') || (*c >= '0' && *c <= '9') || *c == '_')) return 0;
    memcpy(out, v + 1, n);
    out[n] = 0;
    return 1;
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

/* the name ends at end (the caller's own bound: a buffer's end, never a guessed length) */
static uint32_t name_source_to(const char *name, const char *end, const char *prefix) {
    const char *after;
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
        uint32_t source = name_source_to(p + 6, end, prefix);
        if (source) {
            out[n].ours = ours;
            out[n].source = source;
            n++;
        }
    }
    return n;
}
