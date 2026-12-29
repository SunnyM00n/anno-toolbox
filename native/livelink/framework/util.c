/* Pure helpers with no game or Windows dependency (util.h): the log formatter, the ini, small numbers, the
   participant kinds and the cost meter's line. The others: sessrec.c (per-session records), savebuf.c (save blocks),
   pathtext.c (paths, text, hashes). Start at hlib_ini_parse. */
#include "util.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "luastack.h"

/* here, not in luaapi.c: the frame's builder and its host tests link without the engine side (luastack.h) */
__declspec(thread) const void *ls_ui_frame;
__declspec(thread) const char *ls_ui_typed;
__declspec(thread) char *ls_ui_out;
__declspec(thread) int ls_ui_out_cap, ls_ui_out_len;

int hlib_vformat(char *out, int cap, const char *fmt, va_list ap) {
    if (!out || cap < 1) return 0;
    int n = vsnprintf(out, (size_t)cap, fmt, ap);
    if (n < 0) {
        out[0] = 0;
        return 0;
    }
    return n < cap ? n : cap - 1;
}

int hlib_int_of(double v) { return !(v == v) ? 0 : v >= 2147483647.0 ? 2147483647 : v <= -2147483648.0 ? (-2147483647 - 1) : (int)v; }

int64_t hlib_id_of(double v) { return !(v == v) ? 0 : v >= 9.2e18 ? INT64_C(9200000000000000000) : v <= -9.2e18 ? -INT64_C(9200000000000000000) : (int64_t)v; }

uint32_t hlib_u32_of(double v) { return !(v == v) || v <= 0 ? 0 : v >= 4294967295.0 ? 0xFFFFFFFFu : (uint32_t)v; }

int hlib_format(char *out, int cap, HLIB_FMT const char *fmt, ...) {
    va_list ap;
    va_start(ap, fmt);
    int n = hlib_vformat(out, cap, fmt, ap);
    va_end(ap);
    return n;
}

/* the ini */
static int blank(char c) { return c == ' ' || c == '\t'; }

static int lower(int c) { return c >= 'A' && c <= 'Z' ? c + 32 : c; }

int hlib_same_word(const char *a, const char *b) {
    for (; *a && *b; a++, b++)
        if (lower((unsigned char)*a) != lower((unsigned char)*b)) return 0;
    return !*a && !*b;
}

/* copy [b, e) trimmed into out; 0 when it does not fit */
static int copy_trimmed(const char *b, const char *e, char *out, int cap) {
    while (b < e && blank(*b)) b++;
    while (e > b && (blank(e[-1]) || e[-1] == '\r')) e--;
    if (e - b >= cap) return 0;
    memcpy(out, b, (size_t)(e - b));
    out[e - b] = 0;
    return 1;
}

int hlib_ini_parse(const char *text, HlibIniPair *out, int max, int *cut) {
    const char *p = text;
    int n = 0;
    if (cut) *cut = 0;
    if ((unsigned char)p[0] == 0xEF && (unsigned char)p[1] == 0xBB && (unsigned char)p[2] == 0xBF) p += 3;
    while (*p) {
        const char *e = p, *eq = NULL;
        while (*e && *e != '\n') {
            if (*e == '=' && !eq) eq = e;
            e++;
        }
        const char *s = p;
        while (s < e && blank(*s)) s++;
        if (eq && *s != '#' && *s != ';') {
            if (n >= max) {
                if (cut) *cut = 1;
            } else {
                memset(&out[n], 0, sizeof(out[n]));
                if (copy_trimmed(s, eq, out[n].key, sizeof(out[n].key)) && out[n].key[0] &&
                    copy_trimmed(eq + 1, e, out[n].value, sizeof(out[n].value)))
                    n++;
            }
        }
        p = *e ? e + 1 : e;
    }
    return n;
}

int hlib_ini_bool(const char *v) {
    static const char *const on[] = {"1", "on", "true", "yes"}, *const off[] = {"0", "off", "false", "no"};
    for (int i = 0; i < 4; i++) {
        if (hlib_same_word(v, on[i])) return 1;
        if (hlib_same_word(v, off[i])) return 0;
    }
    return -1;
}

int hlib_ini_int(const char *v, int *out) {
    const char *p = v;
    int neg = *p == '-';
    long long n = 0;
    if (neg || *p == '+') p++;
    if (*p >= '0' && *p <= '9') {
        for (; *p >= '0' && *p <= '9' && n < 0x80000000LL; p++) n = n * 10 + (*p - '0');
        if (*p || n >= 0x80000000LL) return 0;
        *out = (int)(neg ? -n : n);
        return 1;
    }
    int b = hlib_ini_bool(v);
    if (b < 0) return 0;
    *out = b;
    return 1;
}

int hlib_clamp(int v, int lo, int hi) { return v < lo ? lo : v > hi ? hi : v; }

int hlib_wait_step(int ready, int *tries, int max) {
    if (ready) return HLIB_WAIT_READY;
    return ++*tries < max ? HLIB_WAIT_AGAIN : HLIB_WAIT_GIVE_UP;
}

int hlib_cmp_u32(const void *a, const void *b) {
    uint32_t x = *(const uint32_t *)a, y = *(const uint32_t *)b;
    return x < y ? -1 : x > y;
}

int hlib_world_of(uint32_t guid, uint32_t first, uint32_t last) {
    if (!guid) return HLIB_WORLD_UNKNOWN;
    return (guid >= first && guid <= last) ? HLIB_WORLD_OURS : HLIB_WORLD_VANILLA;
}

int hlib_world_of2(uint32_t guid, uint32_t first, uint32_t last, uint32_t first2, uint32_t last2) {
    int w = hlib_world_of(guid, first, last);
    return w == HLIB_WORLD_VANILLA && guid >= first2 && guid <= last2 ? HLIB_WORLD_OURS : w;
}

int hlib_kind_is_ai(int kind) { return kind == HLIB_PK_SECOND || kind == HLIB_PK_THIRD; }

int hlib_human_tally(int list_broken, int humans, int unreadable) { return list_broken ? 2 : humans + unreadable; }

int hlib_reload_holds(int pending, int started, uint64_t since_ms, uint64_t now_ms, uint64_t max_ms) {
    if (!pending) return 0;
    return started || now_ms < since_ms || now_ms - since_ms < max_ms;
}

int hlib_rival_rank(const uint32_t *chain, int n, uint32_t easy, uint32_t medium, uint32_t hard) {
    for (int i = 0; i < n; i++) {
        if (chain[i] == easy) return 0;
        if (chain[i] == medium) return 1;
        if (chain[i] == hard) return 2;
    }
    return -1;
}

static int perf_cmp(const void *a, const void *b) {
    long long x = ((const HlibPerfRow *)a)->inside_us, y = ((const HlibPerfRow *)b)->inside_us;
    return x < y ? 1 : x > y ? -1 : 0;
}

int hlib_perf_line(HlibPerfRow *rows, int n, int top, long long min_us, int seconds, char *out, int cap) {
    int at = 0, shown = 0;
    if (cap < 1) return 0;
    out[0] = 0;
    qsort(rows, (size_t)n, sizeof(*rows), perf_cmp);
    for (int i = 0; i < n && shown < top; i++) {
        const HlibPerfRow *r = &rows[i];
        if (!r->calls || r->inside_us < min_us) continue;
        if (!shown) at += hlib_format(out + at, cap - at, "perf: last %d s:", seconds);
        at += hlib_format(out + at, cap - at, "%s %s %.1f ms in %lld call(s) (max %.2f ms, waited %.1f ms)", shown ? ";" : "",
                           r->name, r->inside_us / 1000.0, r->calls, r->max_us / 1000.0, r->wait_us / 1000.0);
        shown++;
    }
    return shown;
}
