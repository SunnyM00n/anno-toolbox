/* util.h's readers of the mod loader's text files: the profiles (read and rewritten) and the loader log's list.
   Pure. */
#include "util.h"
#include <stdlib.h>
#include <string.h>

/* mod profiles (profile.txt and profiles/<name>.txt): one entry per line, '#' in front disables */

typedef struct {
    const char *p;
    int n; /* line length without the line break */
} Line;

/* the next line of text from *at, 0 at the end */
static int next_line(const char **at, Line *l) {
    const char *s = *at;
    if (!*s) return 0;
    int n = 0;
    while (s[n] && s[n] != '\n') n++;
    l->p = s;
    l->n = n && s[n - 1] == '\r' ? n - 1 : n;
    *at = s[n] ? s + n + 1 : s + n;
    return 1;
}

static void trim(Line *l) {
    while (l->n && (*l->p == ' ' || *l->p == '\t')) l->p++, l->n--;
    while (l->n && (l->p[l->n - 1] == ' ' || l->p[l->n - 1] == '\t')) l->n--;
}

/* 1 when the line starts with word followed by a blank or the end; rest gets the remainder, trimmed */
static int starts_word(Line l, const char *word, Line *rest) {
    int k = 0;
    for (; word[k]; k++)
        if (k >= l.n || l.p[k] != word[k]) return 0;
    if (k < l.n && l.p[k] != ' ' && l.p[k] != '\t') return 0;
    rest->p = l.p + k;
    rest->n = l.n - k;
    trim(rest);
    return 1;
}

static int copy_out(Line v, char *out, int cap) {
    if (cap < 1) return -1;
    int k = 0;
    for (; k < v.n && k < cap - 1; k++) out[k] = v.p[k];
    out[k] = 0;
    return k;
}

static int line_is(Line l, const char *s) {
    int k = 0;
    for (; s[k]; k++)
        if (k >= l.n || l.p[k] != s[k]) return 0;
    return k == l.n;
}

#define PREVIOUS_TAG "## helper-library previous profile:"

int hlib_profile_active(const char *text, char *out, int cap) {
    Line l, v;
    if (cap > 0) out[0] = 0;
    for (const char *at = text; next_line(&at, &l);) {
        trim(&l);
        if (starts_word(l, "ActiveProfile", &v)) return copy_out(v, out, cap);
    }
    return 0;
}

int hlib_profile_previous(const char *text, char *out, int cap) {
    Line l, v;
    if (cap > 0) out[0] = 0;
    for (const char *at = text; next_line(&at, &l);) {
        trim(&l);
        if (starts_word(l, PREVIOUS_TAG, &v)) return copy_out(v, out, cap);
    }
    return -1;
}

int hlib_profile_enables(const char *list, const char *mod_id, int present) {
    Line l, v;
    int listed = 0, enabled = 0, new_mods = 0;
    for (const char *at = list; next_line(&at, &l);) {
        trim(&l);
        if (l.n >= 2 && l.p[0] == '#' && l.p[1] == '#') continue; /* a comment */
        int off = l.n && l.p[0] == '#';
        if (off) {
            l.p++, l.n--;
            trim(&l);
        }
        if (starts_word(l, "EnableNewMods", &v)) {
            new_mods = !off;
        } else if (line_is(l, mod_id)) {
            listed = 1;
            enabled = !off;
        }
    }
    return listed ? enabled : new_mods && present;
}

typedef struct {
    char *p;
    int n, cap, over;
} Buf;

static void put_n(Buf *b, const char *s, int n) {
    for (int i = 0; i < n; i++) {
        if (b->n + 1 >= b->cap) {
            b->over = 1;
            return;
        }
        b->p[b->n++] = s[i];
    }
    b->p[b->n] = 0;
}
static void put_s(Buf *b, const char *s) {
    int n = 0;
    while (s[n]) n++;
    put_n(b, s, n);
}

int hlib_profile_rewrite(const char *text, const char *name, const char *previous, char *out, int cap) {
    Buf b = {out, 0, cap, 0};
    Line l, v;
    const char *eol = "\n";
    for (const char *s = text; *s; s++)
        if (s[0] == '\r' && s[1] == '\n') {
            eol = "\r\n";
            break;
        }
    if (cap < 1) return -1;
    out[0] = 0;
    for (const char *at = text; next_line(&at, &l);) {
        Line t = l;
        trim(&t);
        if (starts_word(t, "ActiveProfile", &v) || starts_word(t, PREVIOUS_TAG, &v)) continue;
        put_n(&b, l.p, l.n);
        put_s(&b, eol);
    }
    if (previous && previous[0]) {
        put_s(&b, PREVIOUS_TAG " ");
        put_s(&b, previous);
        put_s(&b, eol);
    }
    put_s(&b, "ActiveProfile "); /* the last line, without a line break, as the game ships the file */
    put_s(&b, name ? name : "");
    return b.over ? -1 : b.n;
}

/* the mod loader's list (util.h) */

static int line_has(Line l, const char *s) {
    int k = 0;
    while (s[k]) k++;
    for (int i = 0; i + k <= l.n; i++)
        if (0 == memcmp(l.p + i, s, (size_t)k)) return 1;
    return 0;
}

int hlib_loader_log_enables(const char *log, const char *mod_id, int *count) {
    char tag[80];
    Line l;
    int found = 0, complete = 0;
    if (count) *count = -1;
    if (hlib_format(tag, sizeof(tag), "(%s@", mod_id) >= (int)sizeof(tag) - 1) return -1;
    for (const char *at = log; next_line(&at, &l);) {
        if (line_has(l, "Enabled mod: ") && line_has(l, tag)) found = 1;
        for (int i = 0; i + 14 <= l.n; i++)
            if (0 == memcmp(l.p + i, "Enabled mods: ", 14)) {
                complete = 1;
                if (count) *count = atoi(l.p + i + 14);
                break;
            }
    }
    return complete ? found : -1;
}
